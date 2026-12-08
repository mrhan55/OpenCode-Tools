#!/usr/bin/env python3
r"""
OpenCode Tools by NETMEDIA
Unofficial helper CLI untuk mengelola Custom Provider (CPS) dan `AGENTS.md`
pada OpenCode.

Mendukung dua skema config OpenCode sekaligus (dideteksi otomatis):
  - V1 : ~/.config/opencode/opencode.json -> `provider`  + `options`
  - V2 : ~/.config/opencode/opencode.json -> `providers` + `settings`

Lintas platform (edisi Windows native):
  - Linux/macOS/Termux : ~/.config/opencode/opencode.json
  - Windows native     : %USERPROFILE%\.config\opencode\opencode.json
                         (atau %XDG_CONFIG_HOME%\opencode bila XDG_CONFIG_HOME diset)
                         sesuai yang dibaca OpenCode saat berjalan di Windows.

Python 3 stdlib saja. Tidak ada dependensi eksternal.
"""
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request

VERSION = "1.1.0"

IS_WIN = (os.name == "nt")


def _config_home():
    r"""Folder induk config OpenCode.

    Linux/macOS/Termux: XDG_CONFIG_HOME atau ~/.config
    Windows native    : %XDG_CONFIG_HOME% atau %USERPROFILE%\.config
                        (OpenCode memakai .config/opencode juga di Windows)
    """
    xdg = os.environ.get("XDG_CONFIG_HOME", "").strip()
    if xdg:
        return xdg
    if IS_WIN:
        base = os.environ.get("USERPROFILE") or os.path.expanduser("~")
        return os.path.join(base, ".config")
    return os.path.join(os.path.expanduser("~"), ".config")


HOME = os.path.expanduser("~")
CONFDIR = os.path.join(_config_home(), "opencode")
CFG = os.path.join(CONFDIR, "opencode.json")
SFILE = os.path.join(CONFDIR, ".sync_settings.json")
APATHS = os.path.join(CONFDIR, ".agents_paths.json")
LOGF = os.path.join(CONFDIR, "opencode-tools.log")

_VT_OK = True
if IS_WIN:
    # Console klasik Windows (conhost) butuh VT aktif; kalau tidak, ANSI tampil
    # sebagai teks sampah. Deteksi lalu matikan warna bila tidak didukung.
    try:
        import ctypes
        _k = ctypes.windll.kernel32
        _h = _k.GetStdHandle(-11)
        _m = ctypes.c_uint32()
        _VT_OK = bool(_k.GetConsoleMode(_h, ctypes.byref(_m))) and bool(
            _k.SetConsoleMode(_h, _m.value | 0x0004)
        )
    except Exception:
        _VT_OK = False
    if not _VT_OK:
        os.environ.setdefault("NO_COLOR", "1")

R, G, Y, B, C, W, D, X = (
    ("\033[91m", "\033[92m", "\033[93m", "\033[94m",
     "\033[96m", "\033[97m", "\033[90m", "\033[0m")
    if _VT_OK else ("", "", "", "", "", "", "", "")
)

BACK = ("0", "back", "b", "")
DEFAULT_TIMEOUT = 60
MIN_TIMEOUT = 5

AGENTS_TEMPLATE = """# AGENTS.md

## Aturan Umum
- Jawab ringkas, jelas, dan langsung ke inti.
- Jelaskan rencana sebelum mengubah banyak file.
- Jangan ubah kredensial atau hapus data penting tanpa konfirmasi.
- Utamakan verifikasi nyata (jalankan perintah) daripada klaim.
"""


# ---------------------------------------------------------------------------
# Output
# ---------------------------------------------------------------------------

def _strip_ansi(text):
    return re.sub(r"\033\[[0-9;]*m", "", text)


def out(msg=""):
    """Cetak ke stdout; buang ANSI bila output dialihkan ke pipe/file."""
    tty = sys.stdout.isatty() and not os.environ.get("NO_COLOR")
    print(msg if tty else _strip_ansi(str(msg)))


def _safe_write_json_atomic(path, data):
    """Tulis JSON lewat file sementara di folder yang sama, lalu replace.

    os.replace atomik di POSIX, tapi di Windows bisa gagal (WinError 5) bila
    file tujuan sedang dipegang antivirus/editor. Retry singkat, lalu fallback
    tulis langsung.
    """
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
        f.write("\n")
    for attempt in range(5):
        try:
            os.replace(tmp, path)
            return
        except PermissionError:
            time.sleep(0.2 * (attempt + 1))
        except OSError:
            time.sleep(0.2 * (attempt + 1))
    try:
        os.remove(tmp)
    except OSError:
        pass
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
        f.write("\n")


def is_back(raw):
    return str(raw).strip().lower() in BACK


# ---------------------------------------------------------------------------
# Pengaturan (timeout + mode per provider)
# ---------------------------------------------------------------------------

def load_settings():
    try:
        with open(SFILE, encoding="utf-8") as f:
            d = json.load(f)
        if isinstance(d, dict):
            d.setdefault("timeout", DEFAULT_TIMEOUT)
            if not isinstance(d.get("modes"), dict):
                d["modes"] = {}
            return d
    except Exception:
        pass
    return {"timeout": DEFAULT_TIMEOUT, "modes": {}}


def _atomic_write_json(path, data):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    _safe_write_json_atomic(path, data)


def save_settings(d):
    _atomic_write_json(SFILE, d)


def get_timeout():
    try:
        return max(MIN_TIMEOUT, int(load_settings().get("timeout", DEFAULT_TIMEOUT)))
    except (TypeError, ValueError):
        return DEFAULT_TIMEOUT


def set_timeout():
    cur = get_timeout()
    out(f"\n{C}--- Pengaturan Timeout Sync ---{X}")
    out(f"Timeout aktif saat ini : {Y}{cur} detik{X}")
    out("Rekomendasi            : 30 - 120 detik")
    raw = input("Masukkan timeout baru dalam detik [0/back kembali]: ")
    if is_back(raw):
        return
    try:
        val = int(raw.strip())
    except ValueError:
        val = 0
    if val < MIN_TIMEOUT:
        out(f"{R}[!] Masukkan angka bulat minimal {MIN_TIMEOUT} detik.{X}")
        return
    st = load_settings()
    st["timeout"] = val
    save_settings(st)
    out(f"{G}[OK] Timeout sync diubah menjadi {val} detik.{X}")


def get_pmode(pid):
    m = load_settings()["modes"].get(pid)
    if not isinstance(m, dict):
        return {"mode": "auto", "selected": []}
    return {"mode": m.get("mode", "auto"), "selected": list(m.get("selected") or [])}


def set_pmode(pid, mode, selected=None):
    st = load_settings()
    st["modes"][pid] = {"mode": mode, "selected": list(selected or [])}
    save_settings(st)


def del_pmode(pid):
    st = load_settings()
    if pid in st["modes"]:
        del st["modes"][pid]
        save_settings(st)


# ---------------------------------------------------------------------------
# Deteksi skema config (V1 vs V2)
# ---------------------------------------------------------------------------

def is_v2_cli():
    """True bila binary `opencode` versi 2.x terpasang."""
    exe = shutil.which("opencode")
    if not exe:
        return False
    try:
        argv = [exe, "--version"]
        if IS_WIN and exe.lower().endswith((".cmd", ".bat")):
            # File .cmd/.bat hanya bisa dieksekusi lewat cmd.exe
            argv = subprocess.list2cmdline(argv)
            sh = True
        else:
            sh = False
        res = subprocess.run(argv, capture_output=True, text=True, timeout=5,
                             shell=sh, encoding="utf-8", errors="replace")
        return (res.stdout or "").strip().startswith("2.")
    except Exception:
        return False


def schema_keys(cfg):
    """Kembalikan (kunci_provider, kunci_options, label_versi)."""
    if isinstance(cfg, dict):
        if "providers" in cfg and "provider" not in cfg:
            return "providers", "settings", "V2"
        if "provider" in cfg:
            return "provider", "options", "V1"
    return ("providers", "settings", "V2") if is_v2_cli() else ("provider", "options", "V1")


def load_cfg():
    if not os.path.exists(CFG):
        rk = "providers" if is_v2_cli() else "provider"
        return {"$schema": "https://opencode.ai/config.json", rk: {}}
    with open(CFG, encoding="utf-8") as f:
        d = json.load(f)
    if not isinstance(d, dict):
        raise ValueError("opencode.json tidak berisi objek JSON di level atas")
    d.setdefault("$schema", "https://opencode.ai/config.json")
    rk, _, _ = schema_keys(d)
    if not isinstance(d.get(rk), dict):
        d[rk] = {}
    return d


def save_cfg(cfg):
    if os.path.exists(CFG):
        shutil.copy2(CFG, CFG + ".bak")
    _atomic_write_json(CFG, cfg)


# ---------------------------------------------------------------------------
# Networking
# ---------------------------------------------------------------------------

def fetch_models(url, key):
    headers = {"User-Agent": f"opencode-tools/{VERSION}"}
    if key:
        headers["Authorization"] = f"Bearer {key}"
    req = urllib.request.Request(url.rstrip("/") + "/models", headers=headers)
    with urllib.request.urlopen(req, timeout=get_timeout()) as r:
        data = json.loads(r.read().decode())
    if isinstance(data, dict):
        rows = data.get("data") or data.get("models") or []
    elif isinstance(data, list):
        rows = data
    else:
        rows = []
    ids = []
    for m in rows:
        if isinstance(m, dict):
            mid = m.get("id") or m.get("name")
            if mid:
                ids.append(str(mid))
        elif isinstance(m, str):
            ids.append(m)
    return {mid: {"name": mid} for mid in dict.fromkeys(ids)}


def fetch_with_log(pid, url, key):
    try:
        models = fetch_models(url, key)
        if not models:
            out(f"{Y}[!] {pid}: endpoint merespons OK tapi daftar model kosong.{X}")
            return None
        return models
    except urllib.error.HTTPError as e:
        body = e.read().decode(errors="ignore")[:120].strip()
        msg = f"HTTP {e.code} ({e.reason}) - cek API key/URL | {body}"
    except urllib.error.URLError as e:
        msg = f"Jaringan/Timeout ({e.reason}) - cek IP, port, atau server"
    except TimeoutError:
        msg = f"Timeout > {get_timeout()} detik - server terlalu lama merespons"
    except json.JSONDecodeError:
        msg = "Respons bukan JSON valid - pastikan Base URL berakhiran /v1"
    except Exception as e:
        msg = f"{type(e).__name__}: {e}"
    out(f"{R}[ERR] {pid}: gagal sync -> {msg}{X}")
    try:
        os.makedirs(os.path.dirname(LOGF), exist_ok=True)
        with open(LOGF, "a", encoding="utf-8") as lf:
            lf.write(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {pid} ({url}): {msg}\n")
    except OSError:
        pass
    return None


def mask(k):
    if not k:
        return "-"
    if len(k) <= 8:
        return k[:2] + "***"
    return k[:4] + "***" + k[-4:]


# ---------------------------------------------------------------------------
# UI helpers
# ---------------------------------------------------------------------------

def list_p(cfg):
    rk, ok, _ = schema_keys(cfg)
    ps = cfg.get(rk) or {}
    if not ps:
        out("\nBelum ada provider.")
        return []
    out("\nDaftar Provider:")
    keys = list(ps.keys())
    for i, pid in enumerate(keys, 1):
        pv = ps.get(pid) or {}
        opt = pv.get(ok) or {}
        tag = "Custom" if get_pmode(pid).get("mode") == "custom" else "Auto"
        n = len(pv.get("models") or {})
        out(f" {i}. {pid} ({pv.get('name', pid)}) [{tag}] | "
            f"{opt.get('baseURL', '-')} | Key: {mask(opt.get('apiKey', ''))} | {n} model")
    return keys


def detail_p(cfg):
    rk, ok, ver = schema_keys(cfg)
    ps = cfg.get(rk) or {}
    if not ps:
        out("\nBelum ada provider.")
    else:
        out(f"\n{D}Skema config terdeteksi: {ver}{X}")
        for idx, (pid, pv) in enumerate(ps.items(), 1):
            pv = pv or {}
            opt = pv.get(ok) or {}
            ms = list((pv.get("models") or {}).keys())
            md = "Custom" if get_pmode(pid).get("mode") == "custom" else "Auto"
            out(f"\n{C}[{idx}] {pid} ({pv.get('name', pid)}) [{md}]{X} | "
                f"{opt.get('baseURL', '-')} | Key: {mask(opt.get('apiKey', ''))} | {len(ms)} model")
            if not ms:
                out("    (Belum ada model, silakan Sync dulu)")
            else:
                for i, m in enumerate(ms, 1):
                    out(f"    {i:>2}. {m}")
    input("\nTekan Enter untuk kembali ke menu utama...")


def pick_p(cfg, prompt="Pilih nomor [0/back kembali]: "):
    keys = list_p(cfg)
    if not keys:
        return None
    out(" 0. Kembali (atau ketik 'back')")
    raw = input(prompt)
    if is_back(raw):
        return None
    try:
        idx = int(raw.strip()) - 1
        if 0 <= idx < len(keys):
            return keys[idx]
    except ValueError:
        pass
    out(f"{R}[!] Pilihan tidak valid.{X}")
    return None


def parse_range(raw, ids, allow_all=True):
    """Parse '1,3,5-7' (atau 'all') menjadi daftar id. Kosong = tidak valid."""
    raw = (raw or "").strip().lower()
    if not raw:
        return []
    if allow_all and raw == "all":
        return list(ids)
    chosen = []
    try:
        for part in raw.split(","):
            part = part.strip()
            if not part:
                continue
            if "-" in part:
                a, b = [int(x) for x in part.split("-", 1)]
                if a > b:
                    a, b = b, a
                for k in range(a, b + 1):
                    if 1 <= k <= len(ids) and ids[k - 1] not in chosen:
                        chosen.append(ids[k - 1])
            else:
                k = int(part)
                if 1 <= k <= len(ids) and ids[k - 1] not in chosen:
                    chosen.append(ids[k - 1])
    except ValueError:
        out(f"{R}[!] Format pilihan tidak valid.{X}")
        return []
    return chosen


def select_models_ui(all_models, prev_sel=None):
    ids = list(all_models.keys())
    prev = set(prev_sel or [])
    out(f"\n{C}--- Pilih Model ({len(ids)} tersedia) ---{X}")
    for i, mid in enumerate(ids, 1):
        mark = "*" if mid in prev else " "
        out(f"  [{i:>3}] {mark} {mid}")
    out("Ketik nomor dipisah koma/rentang (contoh: 1,3,5-7), 'all', atau '0/back' batal:")
    raw = input("Pilihan model: ")
    if is_back(raw):
        return None
    chosen = parse_range(raw, ids)
    if not chosen:
        out(f"{R}[!] Tidak ada model yang dipilih.{X}")
        return None
    return chosen


# ---------------------------------------------------------------------------
# Sinkronisasi
# ---------------------------------------------------------------------------

def sync_pid(cfg, pid, force_prompt=True):
    rk, ok, _ = schema_keys(cfg)
    p = (cfg.get(rk) or {}).get(pid) or {}
    opt = p.setdefault(ok, {})
    url, key = opt.get("baseURL", ""), opt.get("apiKey", "")
    if not url:
        out(f"{Y}[!] {pid}: baseURL kosong, dilewati.{X}")
        return False

    pm = get_pmode(pid)
    mode = pm.get("mode", "auto")
    action = "all"
    if force_prompt and mode == "custom":
        prev = pm.get("selected", [])
        out(f"\n{Y}[*] Provider '{pid}' memakai Custom Model Selection ({len(prev)} model terpilih).{X}")
        out("  [1] Use last customed model (sinkronkan hanya model pilihan terakhir)")
        out("  [2] Sync all (masukkan semua model & ubah ke Auto Sync)")
        out("  [3] Pilih ulang custom model")
        out("  [0] Lewati provider ini")
        ch = input("Pilih [0-3]: ").strip().lower()
        if ch in BACK:
            return False
        if ch == "1":
            action = "last"
        elif ch == "2":
            action = "all_auto"
        elif ch == "3":
            action = "pick"
        else:
            out(f"{R}[!] Pilihan tidak valid, dilewati.{X}")
            return False

    models = fetch_with_log(pid, url, key)
    if not models:
        return False

    if action == "last":
        prev = pm.get("selected", [])
        kept = {m: models[m] for m in prev if m in models}
        if not kept:
            out(f"{Y}[!] Tidak ada model pilihan terakhir yang tersisa di server. Pilih ulang:{X}")
            chosen = select_models_ui(models, prev)
            if not chosen:
                return False
            p["models"] = {m: models[m] for m in chosen}
            set_pmode(pid, "custom", chosen)
        else:
            p["models"] = kept
            set_pmode(pid, "custom", list(kept.keys()))
        out(f"{G}[OK] {pid}: {len(p['models'])}/{len(models)} custom model disinkronkan.{X}")
        return True

    if action == "pick":
        chosen = select_models_ui(models, pm.get("selected", []))
        if not chosen:
            return False
        p["models"] = {m: models[m] for m in chosen}
        set_pmode(pid, "custom", chosen)
        out(f"{G}[OK] {pid}: {len(chosen)}/{len(models)} custom model disimpan.{X}")
        return True

    p["models"] = models
    if action == "all_auto":
        set_pmode(pid, "auto", [])
    out(f"{G}[OK] {pid}: {len(models)} model disinkronkan.{X}")
    return True


def sync_all(cfg):
    """Sync semua provider dan ringkas hasilnya."""
    rk, _, _ = schema_keys(cfg)
    names = list((cfg.get(rk) or {}).keys())
    if not names:
        out("\nBelum ada provider.")
        return False
    ok_list, fail_list = [], []
    for pid in names:
        if sync_pid(cfg, pid):
            ok_list.append(pid)
        else:
            fail_list.append(pid)
    if ok_list:
        save_cfg(cfg)
        out(f"\n{G}[OK] {len(ok_list)} dari {len(names)} provider tersinkron.{X}")
    else:
        out(f"\n{Y}[!] Tidak ada provider yang berhasil disinkron.{X}")
    if fail_list:
        out(f"{Y}[!] Dilewati/gagal: {', '.join(fail_list)}{X}")
    return bool(ok_list)


# ---------------------------------------------------------------------------
# CRUD provider
# ---------------------------------------------------------------------------

def add_p(cfg):
    rk, ok, _ = schema_keys(cfg)
    ps = cfg.setdefault(rk, {})
    pid = name = url = key = ""
    mode_choice = "1"
    step = 0
    while step < 5:
        if step == 0:
            v = input("ID provider (contoh: 9router | 0/back menu): ").strip()
            if is_back(v) or not v:
                return
            if v in ps:
                out(f"{R}ID '{v}' sudah ada.{X}")
                continue
            if not re.match(r"^[A-Za-z0-9._-]+$", v):
                out(f"{R}[!] ID hanya boleh huruf, angka, titik, garis bawah, strip.{X}")
                continue
            pid = v
            step = 1
        elif step == 1:
            v = input(f"Nama tampilan [{pid}] ('back' ulang ID): ").strip()
            if is_back(v):
                step = 0
                continue
            name = v or pid
            step = 2
        elif step == 2:
            v = input("Base URL akhiri /v1 ('back' ulang Nama): ").strip().rstrip("/")
            if is_back(v):
                step = 1
                continue
            if not v:
                continue
            if not re.match(r"^https?://", v):
                out(f"{R}[!] URL harus diawali http:// atau https://{X}")
                continue
            url = v
            step = 3
        elif step == 3:
            v = input("API Key opsional ('back' ulang URL): ").strip()
            if is_back(v) and v:
                step = 2
                continue
            key = v
            step = 4
        elif step == 4:
            out("\nMode sinkronisasi model:")
            out("  [1] Auto Sync (semua model masuk otomatis)")
            out("  [2] Custom Selection Model (pilih model tertentu saja)")
            out("  [0] Kembali ubah API Key ('back')")
            v = input("Pilih mode [1-2 / back]: ").strip().lower()
            if v in BACK:
                step = 3
                continue
            if v in ("1", "2"):
                mode_choice = v
                step = 5
            else:
                out(f"{R}[!] Pilihan tidak valid.{X}")

    ps[pid] = {
        "npm": "@ai-sdk/openai-compatible",
        "name": name,
        ok: {"baseURL": url, "apiKey": key},
        "models": {},
    }
    if mode_choice == "1":
        set_pmode(pid, "auto", [])
        sync_pid(cfg, pid, force_prompt=False)
    else:
        models = fetch_with_log(pid, url, key)
        if models:
            chosen = select_models_ui(models)
            if chosen:
                ps[pid]["models"] = {m: models[m] for m in chosen}
                set_pmode(pid, "custom", chosen)
                out(f"{G}[OK] {pid}: {len(chosen)}/{len(models)} custom model disimpan.{X}")
            else:
                set_pmode(pid, "custom", [])
                out(f"{Y}[!] Provider disimpan tanpa model. Jalankan Sync nanti.{X}")
        else:
            set_pmode(pid, "custom", [])
    save_cfg(cfg)


def update_p(cfg):
    rk, ok, _ = schema_keys(cfg)
    while True:
        pid = pick_p(cfg)
        if not pid:
            return
        opt = (cfg.get(rk) or {}).get(pid, {}).setdefault(ok, {})
        nu = nk = ""
        step = 0
        while step < 2:
            if step == 0:
                cur = opt.get("baseURL", "")
                v = input(f"Base URL baru [{cur}] (Enter skip / 'back' pilih ulang): ").strip().rstrip("/")
                if is_back(v):
                    step = -1
                    break
                nu = v
                step = 1
            elif step == 1:
                cur = mask(opt.get("apiKey", ""))
                v = input(f"API Key baru [{cur}] (Enter skip / 'back' ulang URL): ").strip()
                if is_back(v):
                    step = 0
                    continue
                nk = v
                step = 2
        if step == -1:
            continue
        if nu:
            opt["baseURL"] = nu
        if nk:
            opt["apiKey"] = nk
        sync_pid(cfg, pid)
        save_cfg(cfg)
        return


def del_p(cfg):
    rk, _, _ = schema_keys(cfg)
    pid = pick_p(cfg)
    if pid and input(f"Hapus '{pid}'? ketik 'y' untuk lanjut: ").strip().lower() == "y":
        del cfg[rk][pid]
        del_pmode(pid)
        save_cfg(cfg)
        out(f"{G}[OK] '{pid}' dihapus.{X}")


def del_models(cfg):
    rk, _, _ = schema_keys(cfg)
    while True:
        pid = pick_p(cfg)
        if not pid:
            return
        ms = cfg[rk][pid].get("models") or {}
        if not ms:
            out(f"{Y}[!] Provider '{pid}' belum memiliki model.{X}")
            continue
        ids = list(ms.keys())
        out(f"\n{C}--- Hapus Model pada '{pid}' ({len(ids)} model) ---{X}")
        for i, mid in enumerate(ids, 1):
            out(f"  [{i:>3}] {mid}")
        out("Ketik nomor model yang ingin dihapus (contoh: 1,3,5-7), 'all', atau '0/back':")
        raw = input("Pilihan model: ")
        if is_back(raw):
            continue
        targets = parse_range(raw, ids)
        if not targets:
            out(f"{R}[!] Tidak ada model yang dipilih.{X}")
            continue
        if input(f"Hapus {len(targets)} model dari '{pid}'? (y/N): ").strip().lower() != "y":
            continue
        for mid in targets:
            ms.pop(mid, None)
        remaining = list(ms.keys())
        was_auto = get_pmode(pid).get("mode", "auto") == "auto"
        set_pmode(pid, "custom", remaining)
        save_cfg(cfg)
        out(f"{G}[OK] {len(targets)} model dihapus dari '{pid}'. Tersisa {len(remaining)} model.{X}")
        if was_auto:
            out(f"{Y}[*] Mode '{pid}' diubah ke Custom agar model yang dihapus "
                f"tidak langsung masuk lagi saat sync.{X}")
        return


# ---------------------------------------------------------------------------
# AGENTS.md
# ---------------------------------------------------------------------------

def save_apath(p):
    try:
        with open(APATHS, encoding="utf-8") as f:
            ps = json.load(f)
        if not isinstance(ps, list):
            ps = []
    except Exception:
        ps = []
    if p not in ps:
        ps.append(p)
    _atomic_write_json(APATHS, ps)


def _saved_apaths():
    try:
        with open(APATHS, encoding="utf-8") as f:
            ps = json.load(f)
        return ps if isinstance(ps, list) else []
    except Exception:
        return []


def find_agents():
    cands = [os.path.join(CONFDIR, "AGENTS.md")] + _saved_apaths()
    # Di Windows, "AGENTS.md di folder saat ini" adalah kasus umum; ikut dicari.
    cands.append(os.path.abspath("AGENTS.md"))
    cands += _saved_apaths()
    found = []
    for p in cands:
        ap = os.path.abspath(os.path.expanduser(str(p)))
        if os.path.exists(ap) and ap not in found:
            found.append(ap)
    return found


def pick_new_agents():
    g = os.path.join(CONFDIR, "AGENTS.md")
    l = os.path.abspath("AGENTS.md")
    out(f"\nPilih lokasi AGENTS.md:\n"
        f"  [1] Default Global  : {g}\n"
        f"  [2] Folder saat ini : {l}\n"
        f"  [3] Custom path\n"
        f"  [0] Kembali (atau ketik 'back')")
    c = input("Pilih [0-3]: ").strip().lower()
    if c in BACK:
        return None
    if c == "1":
        return g
    if c == "2":
        return l
    if c == "3":
        raw = input("Masukkan path folder atau file (atau 'back'): ").strip()
        if is_back(raw):
            return None
        cp = os.path.abspath(os.path.expanduser(raw))
        return cp if cp.lower().endswith(".md") else os.path.join(cp, "AGENTS.md")
    out(f"{R}[!] Pilihan tidak valid.{X}")
    return None


def agents_init():
    path = pick_new_agents()
    if not path:
        return
    if os.path.exists(path) and input(f"{path} sudah ada. Timpa? (y/N): ").strip().lower() != "y":
        return
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(AGENTS_TEMPLATE)
    except OSError as e:
        out(f"{R}[ERR] Gagal menulis {path}: {e}{X}")
        return
    save_apath(path)
    out(f"{G}[OK] AGENTS.md dipasang di: {path}{X}")


def open_with_notepad(path):
    """Editor bawaan Windows — tidak perlu memasang apa pun."""
    try:
        return subprocess.call(["notepad.exe", path]) == 0
    except Exception:
        out(f"{R}[ERR] Gagal membuka Notepad. Edit manual: {path}{X}")
        return False


def install_nano():
    if IS_WIN:
        return False
    termux = "com.termux" in os.environ.get("PREFIX", "")
    pre = "" if (termux or os.geteuid() == 0 or not shutil.which("sudo")) else "sudo "
    if termux and shutil.which("pkg"):
        cmd = "pkg install -y nano"
    elif sys.platform == "darwin" and shutil.which("brew"):
        cmd = "brew install nano"
    elif shutil.which("apt-get"):
        cmd = f"{pre}apt-get update && {pre}apt-get install -y nano"
    elif shutil.which("pacman"):
        cmd = f"{pre}pacman -Sy --noconfirm nano"
    elif shutil.which("dnf"):
        cmd = f"{pre}dnf install -y nano"
    elif shutil.which("apk"):
        cmd = f"{pre}apk add --no-cache nano"
    else:
        return False
    return subprocess.call(cmd, shell=True) == 0


def pick_editor():
    seq = (os.environ.get("EDITOR"), os.environ.get("VISUAL"))
    seq += ("notepad", "notepad.exe") if IS_WIN else ("nano", "vim", "vi")
    for e in seq:
        if e and shutil.which(e):
            return e
    return None


def agents_edit():
    found = find_agents()
    if not found:
        out(f"\n{R}Jalankan menu Pasang AGENTS.md terlebih dahulu!!!{X}")
        return
    if len(found) == 1:
        path = found[0]
    else:
        out("\nAGENTS.md ditemukan di:")
        for i, fpath in enumerate(found, 1):
            out(f"  [{i}] {fpath}")
        out("  [0] Kembali (atau ketik 'back')")
        raw = input("Pilih nomor [0/back kembali]: ")
        if is_back(raw):
            return
        try:
            idx = int(raw.strip()) - 1
            if not (0 <= idx < len(found)):
                raise ValueError
            path = found[idx]
        except ValueError:
            out(f"{R}[!] Pilihan tidak valid.{X}")
            return
    ed = pick_editor()
    if not ed:
        if IS_WIN:
            out(f"{D}    Membuka Notepad...{X}")
            if not open_with_notepad(path):
                out(f"{R}[ERR] Gagal membuka editor. Edit manual: {path}{X}")
            return
        out(f"{Y}[*] Editor belum ada, mencoba memasang nano...{X}")
        if install_nano() and shutil.which("nano"):
            ed = "nano"
        else:
            out(f"{R}[ERR] Gagal memasang editor. Edit manual: {path}{X}")
            return
    # Notepad di Windows tidak selalu punya entry di PATH untuk shell=False
    if IS_WIN and ed.lower() in ("notepad", "notepad.exe"):
        open_with_notepad(path)
        return
    subprocess.call([ed, path])


# ---------------------------------------------------------------------------
# Banner & main loop
# ---------------------------------------------------------------------------

def box(title, items, width=48):
    out(f"{B}╔{'═' * width}╗{X}")
    out(f"{B}║{X} {C}{title.ljust(width - 2)}{X} {B}║{X}")
    out(f"{B}╠{'═' * width}╣{X}")
    for it in items:
        vis = len(_strip_ansi(it))
        out(f"{B}║{X} {W}{it}{' ' * max(0, width - 2 - vis)}{X} {B}║{X}")
    out(f"{B}╚{'═' * width}╝{X}")


def banner(cfg):
    rk, _, ver = schema_keys(cfg)
    t = get_timeout()
    ps = cfg.get(rk) or {}
    n_prov = len(ps)
    n_mod = sum(len((v or {}).get("models") or {}) for v in ps.values())
    new_ver = new_version_available()
    sub = "OpenCode Tools — Unofficial Helper CLI".center(50)
    sep = "─" * 50
    out()
    out(f"{W} ▄▀▀▀▄ █▀▀▀▄ █▀▀▀▀ █▄  █ ▄▀▀▀▀ ▄▀▀▀▄ █▀▀▀▄ █▀▀▀▀{X}")
    out(f"{W} █   █ █▄▄▄▀ █▀▀▀  █ ▀▄█ █     █   █ █   █ █▀▀▀ {X}")
    out(f"{W} ▀▄▄▄▀ █     █▄▄▄▄ █   █ ▀▄▄▄▄ ▀▄▄▄▀ █▄▄▄▀ █▄▄▄▄{X}")
    out()
    out(f"{W} ▀▀▀▀▀ ▄▀▀▀▄ ▄▀▀▀▄ █     ▄▀▀▀▀{X}")
    out(f"{W}   █   █   █ █   █ █     ▀▀▀▄▄{X}")
    out(f"{W}   █   ▀▄▄▄▀ ▀▄▄▄▀ █▄▄▄▄ ▄▄▄▄▀       by NETMEDIA {X}")
    out(f"{B}{sep}{X}")
    out(f"{W}{sub}{X}")
    out(f"{B}{sep}{X}")
    out(f" {C}Host   :{X} {socket.gethostname()} (v{VERSION})")
    out(f" {C}Skema  :{X} OpenCode {ver}")
    out(f" {C}Config :{X} {CFG}")
    out(f" {C}Status : {X}{n_prov} Provider | {n_mod} Model")
    if new_ver:
        out(f" {Y}Update : versi {new_ver} tersedia! Pilih [U] untuk memperbarui{X}")
    out(f" {C}GitHub :{X} https://github.com/mrhan55")
    out(f"{B}{sep}{X}")
    box("CPS (Custom Provider Setting)", [
        f"[A] Atur Timeout Sync (Aktif: {Y}{t}s{W})",
        "[1] Sync Semua Provider",
        "[2] Sync Satu Provider",
        "[3] Tambah API / Provider Baru",
        "[4] Update URL / API Key (auto-sync)",
        "[5] Hapus API / Provider",
        "[6] Hapus Model",
        "[7] Lihat Daftar Provider & Model",
    ])
    box("AGENTS Setting", [
        "[8] Pasang AGENTS.md (Pengguna Baru)",
        "[9] Edit AGENTS.md (Auto-Cek/Install Nano)",
        "[U] Cek & pasang update",
        "[0] Keluar",
    ])


INSTALL_PS_URL = (
    os.environ.get("OPENCODE_TOOLS_INSTALL_PS_URL")
    or "https://raw.githubusercontent.com/mrhan55/OpenCode-Tools/main/install.ps1"
)

UPDATE_URL = (
    os.environ.get("OPENCODE_TOOLS_UPDATE_URL")
    or "https://raw.githubusercontent.com/mrhan55/OpenCode-Tools/main/opencode-tools.py"
)


# Cache hasil cek versi agar banner tidak menembak jaringan tiap render.
_UPDATE_CACHE = {"checked_at": 0.0, "latest": None}
UPDATE_CACHE_TTL = 6 * 3600  # detik


def _parse_version(text):
    """'1.0.0' -> (1, 0, 0); None bila tidak bisa diparse."""
    m = re.search(r"(\d+)\.(\d+)\.(\d+)", str(text or ""))
    return tuple(int(x) for x in m.groups()) if m else None


def fetch_latest_version(force=False):
    """Ambil nomor versi terbaru dari repo.

    Hasil di-cache selama UPDATE_CACHE_TTL agar banner tidak memanggil jaringan
    terus-menerus. Mengembalikan None bila gagal (offline/rate limit) — kegagalan
    jaringan tidak pernah dianggap error.
    """
    now = time.time()
    if not force and (now - _UPDATE_CACHE["checked_at"]) < UPDATE_CACHE_TTL:
        return _UPDATE_CACHE["latest"]
    latest = None
    try:
        req = urllib.request.Request(
            UPDATE_URL,
            headers={"User-Agent": f"opencode-tools/{VERSION}", "Cache-Control": "no-cache"},
        )
        with urllib.request.urlopen(req, timeout=min(get_timeout(), 15)) as r:
            head = r.read(8192).decode("utf-8", "replace")
        m = re.search(r'VERSION\s*=\s*["\']([^"\']+)["\']', head)
        if m:
            latest = m.group(1)
    except Exception:
        latest = None
    _UPDATE_CACHE["checked_at"] = now
    _UPDATE_CACHE["latest"] = latest
    return latest


def new_version_available(force=False):
    """Versi lebih baru yang tersedia, atau None bila sudah terbaru/tak diketahui."""
    latest = fetch_latest_version(force=force)
    if not latest:
        return None
    cur_v, new_v = _parse_version(VERSION), _parse_version(latest)
    if not (cur_v and new_v):
        return None
    return latest if new_v > cur_v else None


def check_update(verbose=True):
    """Bandingkan versi lokal dengan versi di repo.

    Mengembalikan versi baru (str) bila ada update, selain itu None.
    Gagal jaringan tidak pernah dianggap error — hanya dilewati.
    """
    latest = fetch_latest_version()
    if not latest:
        if verbose:
            out(f"{D}(cek update dilewati: tidak bisa menghubungi server){X}")
        return None
    cur_v, new_v = _parse_version(VERSION), _parse_version(latest)
    if cur_v and new_v and new_v > cur_v:
        if verbose:
            out(f"\n{Y}╭─ Versi baru tersedia: v{VERSION} → v{latest}{X}")
            out(f"{Y}│{X}  Perbarui dengan: opencode-tools --update")
            out(f"{Y}╰─{X}")
        return latest
    if verbose:
        out(f"{G}[OK] Sudah versi terbaru (v{VERSION}).{X}")
    return None


def update_menu():
    """Menu [U]: cek update, lalu tawarkan pasang atau tunda."""
    out(f"\n{C}--- Cek Pembaruan ---{X}")
    out(f"Versi terpasang : {W}v{VERSION}{X}")
    out(f"{D}Menghubungi server...{X}")
    latest = fetch_latest_version()

    if latest is None:
        out(f"{R}[ERR] Tidak bisa cek versi. Periksa koneksi internet.{X}")
        pause()
        return

    cur, new = _parse_version(VERSION), _parse_version(latest)
    if not (cur and new and new > cur):
        out(f"{G}[OK] Kamu sudah memakai versi terbaru (v{VERSION}).{X}")
        pause()
        return

    out(f"Versi tersedia  : {Y}v{latest}{X}")
    out("")
    out("  [1] Update sekarang")
    out("  [2] Nanti saja")
    raw = input("Pilih [1-2 / 0 kembali]: ").strip().lower()
    if raw in BACK or raw == "2":
        out(f"{D}Update ditunda. Kamu akan diingatkan lagi lain waktu.{X}")
        pause()
        return
    if raw != "1":
        out(f"{R}[!] Pilihan tidak valid, update dibatalkan.{X}")
        pause()
        return
    # self_update() menangani jeda Enter + restart ke versi baru sendiri.
    self_update()


def self_update():
    """Unduh versi terbaru dan ganti file yang sedang berjalan.

    Menulis ke file sementara di folder yang sama lalu os.replace (atomik).
    Umumnya butuh hak tulis ke lokasi script; bila gagal, beri perintah manual.
    """
    target = os.path.realpath(__file__)
    latest = fetch_latest_version()
    if not latest:
        out(f"{R}[ERR] Tidak bisa mengambil versi terbaru. Cek koneksi internet.{X}")
        return False
    cur = _parse_version(VERSION)
    new = _parse_version(latest)
    if cur and new and new <= cur:
        out(f"{G}[OK] Sudah versi terbaru (v{VERSION}). Tidak ada yang diubah.{X}")
        return True

    out(f"{C}[*] Mengunduh v{latest} ...{X}")
    try:
        req = urllib.request.Request(
            UPDATE_URL, headers={"User-Agent": f"opencode-tools/{VERSION}"}
        )
        with urllib.request.urlopen(req, timeout=get_timeout()) as r:
            body = r.read()
        if not body or b"VERSION" not in body:
            out(f"{R}[ERR] Unduhan tidak valid (file kosong/rusak). Dibatalkan.{X}")
            return False
        tmp = target + ".new"
        with open(tmp, "wb") as f:
            f.write(body)
        os.chmod(tmp, 0o755)
        shutil.copy2(target, target + ".bak")
        os.replace(tmp, target)
    except PermissionError:
        out(f"{R}[ERR] Tidak punya izin menulis ke {target}.{X}")
        if IS_WIN:
            out(f"{D}    Jalankan ulang installer Windows (PowerShell):{X}")
            out(f"{D}    irm {INSTALL_PS_URL} | iex{X}")
        else:
            out(f"{D}    Jalankan ulang installer (butuh sudo):{X}")
            out(f"{D}    curl -4fsSL https://raw.githubusercontent.com/mrhan55/OpenCode-Tools/main/install.sh | bash{X}")
        return False
    except Exception as e:
        out(f"{R}[ERR] Gagal update: {type(e).__name__}: {e}{X}")
        for junk in (target + ".new",):
            try:
                os.remove(junk)
            except OSError:
                pass
        return False

    out(f"{G}[OK] Berhasil diperbarui: v{VERSION} → v{latest}{X}")
    out(f"{D}    File lama disimpan: {target}.bak{X}")
    out(f"{D}    Tekan Enter untuk memuat ulang dengan versi {latest}.{X}")
    pause("\nTekan Enter untuk memuat ulang...")
    restart_self(target)
    return True


def restart_self(target=None):
    """Jalankan ulang proses ini agar kode baru (hasil update) benar-benar dipakai.

    Tanpa ini, program yang sedang berjalan tetap memakai kode lama di memori
    sehingga banner masih menampilkan versi lama dan fitur baru belum aktif.
    """
    exe = target or os.path.realpath(__file__)
    argv = [sys.executable, exe] + sys.argv[1:]
    try:
        os.execv(sys.executable, argv)
    except Exception as e:
        out(f"{Y}[!] Gagal memuat ulang otomatis ({e}).{X}")
        out(f"{D}    Tutup lalu jalankan lagi: {exe}{X}")
        return False


def clear_screen():
    """Bersihkan layar agar menu utama tidak menumpuk dengan output sebelumnya.

    Nonaktif bila NO_COLOR / OPENCODE_TOOLS_NO_CLEAR diset, atau saat output
    dialihkan ke pipe/file (bukan terminal interaktif).
    """
    if os.environ.get("OPENCODE_TOOLS_NO_CLEAR") or os.environ.get("NO_COLOR"):
        return
    if not sys.stdout.isatty():
        return
    try:
        sys.stdout.write("\033[H\033[2J\033[3J")
        sys.stdout.flush()
    except Exception:
        pass


def pause(prompt="\nTekan Enter untuk kembali ke menu utama..."):
    """Tahan layar supaya pengguna sempat membaca hasil (log sync, daftar, dsb)."""
    try:
        input(prompt)
    except (EOFError, KeyboardInterrupt):
        out()


def main():
    if not os.path.exists(CFG):
        out(f"{Y}[!] Config belum ada: {CFG}{X}")
        out(f"{D}    Provider pertama dibuat lewat menu [3].{X}")
    while True:
        try:
            cfg = load_cfg()
        except (ValueError, json.JSONDecodeError) as e:
            out(f"{R}[ERR] Config tidak bisa dibaca: {e}{X}")
            out(f"{D}    Periksa atau pulihkan dari {CFG}.bak{X}")
            return 1
        clear_screen()
        banner(cfg)
        try:
            c = input(f"{Y}Pilih menu [A, 0-9, U]: {X}").strip().lower()
        except EOFError:
            # stdin habis (mis. pipa/terminal ditutup) — keluar dengan rapi.
            out()
            return 0
        try:
            if c == "a":
                set_timeout()
            elif c == "u":
                update_menu()
            elif c == "1":
                sync_all(cfg)
                pause()  # biar log hasil sync sempat dibaca
            elif c == "2":
                p = pick_p(cfg)
                if p and sync_pid(cfg, p):
                    save_cfg(cfg)
                if p:
                    pause()  # tampilkan hasil sync satu provider
            elif c == "3":
                add_p(cfg)
            elif c == "4":
                update_p(cfg)
            elif c == "5":
                del_p(cfg)
            elif c == "6":
                del_models(cfg)
            elif c == "7":
                detail_p(cfg)
            elif c == "8":
                agents_init()
            elif c == "9":
                agents_edit()
            elif c == "0":
                return 0
            else:
                out(f"{R}[!] Menu tidak dikenal: {c}{X}")
                pause()
        except KeyboardInterrupt:
            out(f"\n{D}(dibatalkan){X}")
        except Exception as e:
            out(f"{R}[ERR] {type(e).__name__}: {e}{X}")


if __name__ == "__main__":
    argv = sys.argv[1:]
    if argv and argv[0] in ("-h", "--help"):
        out(__doc__)
        sys.exit(0)
    if argv and argv[0] in ("-V", "--version"):
        out(f"opencode-tools {VERSION}")
        sys.exit(0)
    if argv and argv[0] in ("-u", "--update", "update"):
        sys.exit(0 if self_update() else 1)
    if argv and argv[0] in ("-c", "--check-update", "check-update"):
        if check_update():
            sys.exit(1)
        sys.exit(0)
    sys.exit(main() or 0)
