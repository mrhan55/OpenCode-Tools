#!/usr/bin/env python3
import json, os, re, shutil, socket, subprocess, sys, time, urllib.request, urllib.error

CFG = os.path.expanduser("~/.config/opencode/opencode.json")
SFILE = os.path.expanduser("~/.config/opencode/.sync_settings.json")
APATHS = os.path.expanduser("~/.config/opencode/.agents_paths.json")
LOGF = os.path.expanduser("~/.config/opencode/opencode-tools.log")

R, G, Y, B, C, W, X = "\033[91m", "\033[92m", "\033[93m", "\033[94m", "\033[96m", "\033[97m", "\033[0m"

def get_timeout():
    try: return max(5, int(json.load(open(SFILE)).get("timeout", 60)))
    except Exception: return 60

def set_timeout():
    cur = get_timeout()
    print(f"\n{C}--- Pengaturan Timeout Sync ---{X}")
    print(f"Timeout aktif saat ini : {Y}{cur} detik{X}")
    print("Rekomendasi            : 30 - 120 detik")
    raw = input("Masukkan timeout baru dalam detik [0/back kembali]: ").strip().lower()
    if raw in ("0", "back", "b", ""): return
    try:
        val = int(raw)
        if val < 5: raise ValueError
        os.makedirs(os.path.dirname(SFILE), exist_ok=True)
        json.dump({"timeout": val}, open(SFILE, "w"))
        print(f"{G}[OK] Timeout sync diubah menjadi {val} detik.{X}")
    except ValueError:
        print(f"{R}[!] Masukkan angka bulat minimal 5 detik.{X}")

def is_v2_cli():
    try:
        out = subprocess.check_output(["opencode", "--version"], stderr=subprocess.DEVNULL, text=True, timeout=3).strip()
        return out.startswith("2.")
    except Exception:
        return False

def schema_keys(cfg):
    if "providers" in cfg and "provider" not in cfg:
        return "providers", "settings", "V2"
    if "provider" in cfg:
        return "provider", "options", "V1"
    return ("providers", "settings", "V2") if is_v2_cli() else ("provider", "options", "V1")

def load_cfg():
    if not os.path.exists(CFG):
        rk = "providers" if is_v2_cli() else "provider"
        return {"$schema": "https://opencode.ai/config.json", rk: {}}
    with open(CFG) as f: d = json.load(f)
    d.setdefault("$schema", "https://opencode.ai/config.json")
    rk, _, _ = schema_keys(d)
    d.setdefault(rk, {})
    return d

def save_cfg(cfg):
    os.makedirs(os.path.dirname(CFG), exist_ok=True)
    if os.path.exists(CFG):
        open(CFG + ".bak", "w").write(open(CFG).read())
    with open(CFG, "w") as f: json.dump(cfg, f, indent=2)

def fetch_models(url, key):
    headers = {"User-Agent": "opencode-tools/1.0"}
    if key: headers["Authorization"] = f"Bearer {key}"
    req = urllib.request.Request(url.rstrip("/") + "/models", headers=headers)
    with urllib.request.urlopen(req, timeout=get_timeout()) as r:
        data = json.loads(r.read().decode())
    ids = [m["id"] for m in data.get("data", []) if isinstance(m, dict) and m.get("id")]
    return {mid: {"name": mid} for mid in ids}

def mask(k):
    return k or "-"

def list_p(cfg):
    rk, ok, _ = schema_keys(cfg)
    ps = cfg[rk]
    if not ps:
        print("\nBelum ada provider.")
        return []
    print("\nDaftar Provider:")
    keys = list(ps.keys())
    for i, pid in enumerate(keys, 1):
        pv = ps[pid]
        opt = pv.get(ok, {})
        print(f" {i}. {pid} ({pv.get('name', pid)}) | {opt.get('baseURL', '-')} | Key: {mask(opt.get('apiKey', ''))} | {len(pv.get('models', {}))} model")
    return keys

def detail_p(cfg):
    rk, ok, _ = schema_keys(cfg)
    ps = cfg[rk]
    if not ps:
        print("\nBelum ada provider.")
    else:
        for idx, (pid, pv) in enumerate(ps.items(), 1):
            opt = pv.get(ok, {})
            ms = list(pv.get("models", {}).keys())
            print(f"\n{C}[{idx}] {pid} ({pv.get('name', pid)}){X} | {opt.get('baseURL', '-')} | Key: {mask(opt.get('apiKey', ''))} | {len(ms)} model")
            if not ms: print("    (Belum ada model, silakan Sync dulu)")
            else:
                for i, m in enumerate(ms, 1): print(f"    {i:>2}. {m}")
    input("\nTekan Enter untuk kembali ke menu utama...")

def pick_p(cfg, prompt="Pilih nomor [0/back kembali]: "):
    keys = list_p(cfg)
    if not keys: return None
    print(" 0. Kembali (atau ketik 'back')")
    raw = input(prompt).strip().lower()
    if raw in ("0", "back", "b", ""): return None
    try:
        idx = int(raw) - 1
        if 0 <= idx < len(keys): return keys[idx]
    except ValueError: pass
    print(f"{R}[!] Pilihan tidak valid.{X}")
    return None

def sync_pid(cfg, pid):
    rk, ok, _ = schema_keys(cfg)
    p = cfg[rk][pid]
    opt = p.get(ok, {})
    url, key = opt.get("baseURL", ""), opt.get("apiKey", "")
    if not url:
        print(f"{Y}[!] {pid}: baseURL kosong, dilewati.{X}")
        return False
    try:
        models = fetch_models(url, key)
        if not models:
            print(f"{Y}[!] {pid}: endpoint merespons OK tapi daftar model kosong.{X}")
            return False
        p["models"] = models
        print(f"{G}[OK] {pid}: {len(models)} model disinkronkan.{X}")
        return True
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
    print(f"{R}[ERR] {pid}: gagal sync -> {msg}{X}")
    os.makedirs(os.path.dirname(LOGF), exist_ok=True)
    with open(LOGF, "a") as lf:
        lf.write(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {pid} ({url}): {msg}\n")
    return False

def add_p(cfg):
    rk, ok, _ = schema_keys(cfg)
    pid = name = url = key = ""
    step = 0
    while step < 4:
        if step == 0:
            v = input("ID provider (contoh: 9router | 0/back menu): ").strip()
            if not v or v.lower() in ("0", "back", "b"): return
            if v in cfg[rk]:
                print("ID sudah ada.")
                continue
            pid = v; step = 1
        elif step == 1:
            v = input(f"Nama tampilan [{pid}] ('back' ulang ID): ").strip()
            if v.lower() in ("0", "back", "b"): step = 0; continue
            name = v or pid; step = 2
        elif step == 2:
            v = input("Base URL akhiri /v1 ('back' ulang Nama): ").strip().rstrip("/")
            if v.lower() in ("0", "back", "b"): step = 1; continue
            if not v: continue
            url = v; step = 3
        elif step == 3:
            v = input("API Key opsional ('back' ulang URL): ").strip()
            if v.lower() in ("0", "back", "b"): step = 2; continue
            key = v; step = 4
    cfg[rk][pid] = {"npm": "@ai-sdk/openai-compatible", "name": name, ok: {"baseURL": url, "apiKey": key}, "models": {}}
    sync_pid(cfg, pid)
    save_cfg(cfg)

def update_p(cfg):
    rk, ok, _ = schema_keys(cfg)
    while True:
        pid = pick_p(cfg)
        if not pid: return
        opt = cfg[rk][pid].setdefault(ok, {})
        nu = nk = ""
        step = 0
        while step < 2:
            if step == 0:
                v = input(f"Base URL baru [{opt.get('baseURL', '')}] (Enter skip / 'back' pilih ulang): ").strip().rstrip("/")
                if v.lower() in ("0", "back", "b"): step = -1; break
                nu = v; step = 1
            elif step == 1:
                v = input(f"API Key baru [{mask(opt.get('apiKey', ''))}] (Enter skip / 'back' ulang URL): ").strip()
                if v.lower() in ("0", "back", "b"): step = 0; continue
                nk = v; step = 2
        if step == -1: continue
        if nu: opt["baseURL"] = nu
        if nk: opt["apiKey"] = nk
        sync_pid(cfg, pid)
        save_cfg(cfg)
        return

def del_p(cfg):
    rk, _, _ = schema_keys(cfg)
    pid = pick_p(cfg)
    if pid and input(f"Hapus '{pid}'? (y/N): ").strip().lower() == "y":
        del cfg[rk][pid]
        save_cfg(cfg)
        print(f"{G}[OK] '{pid}' dihapus.{X}")

def save_apath(p):
    os.makedirs(os.path.dirname(APATHS), exist_ok=True)
    ps = json.load(open(APATHS)) if os.path.exists(APATHS) else []
    if p not in ps: ps.append(p)
    json.dump(ps, open(APATHS, "w"), indent=2)

def find_agents():
    cands = [os.path.expanduser("~/.config/opencode/AGENTS.md"), os.path.abspath("AGENTS.md")]
    if os.path.exists(APATHS): cands += json.load(open(APATHS))
    found = []
    for p in cands:
        ap = os.path.abspath(os.path.expanduser(p))
        if os.path.exists(ap) and ap not in found: found.append(ap)
    return found

def pick_new_agents():
    g = os.path.expanduser("~/.config/opencode/AGENTS.md")
    l = os.path.abspath("AGENTS.md")
    print(f"\nPilih lokasi AGENTS.md:\n  [1] Default Global  : {g}\n  [2] Folder saat ini : {l}\n  [3] Custom path\n  [0] Kembali (atau ketik 'back')")
    c = input("Pilih [0-3]: ").strip().lower()
    if c in ("0", "back", "b", ""): return None
    if c == "1": return g
    if c == "2": return l
    if c == "3":
        raw = input("Masukkan path folder atau file (atau 'back'): ").strip()
        if not raw or raw.lower() in ("0", "back", "b"): return None
        cp = os.path.abspath(os.path.expanduser(raw))
        return cp if cp.lower().endswith(".md") else os.path.join(cp, "AGENTS.md")
    print(f"{R}[!] Pilihan tidak valid.{X}")
    return None

def agents_init():
    path = pick_new_agents()
    if not path: return
    if os.path.exists(path) and input(f"{path} sudah ada. Timpa? (y/N): ").strip().lower() != "y":
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write("# AGENTS.md\n\n## Aturan Umum\n- Jawab ringkas, jelas, dan langsung ke inti.\n- Jelaskan rencana sebelum mengubah banyak file.\n- Jangan ubah kredensial atau hapus data penting tanpa konfirmasi.\n")
    save_apath(path)
    print(f"{G}[OK] AGENTS.md dipasang di: {path}{X}")

def install_nano():
    pre = "" if ("com.termux" in os.environ.get("PREFIX", "") or os.geteuid() == 0 or not shutil.which("sudo")) else "sudo "
    if "com.termux" in os.environ.get("PREFIX", "") and shutil.which("pkg"):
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

def agents_edit():
    found = find_agents()
    if not found:
        print(f"\n{R}jalankan menu Pasang AGENTS.md terlebih dahulu!!!{X}")
        for s in range(5, 0, -1):
            print(f"\rKembali ke menu utama dalam {s} detik... ", end="", flush=True)
            time.sleep(1)
        print()
        return
    if len(found) == 1:
        path = found[0]
    else:
        print("\nAGENTS.md ditemukan di:")
        for i, fpath in enumerate(found, 1): print(f"  [{i}] {fpath}")
        print("  [0] Kembali (atau ketik 'back')")
        raw = input("Pilih nomor [0/back kembali]: ").strip().lower()
        if raw in ("0", "back", "b", ""): return
        try:
            idx = int(raw) - 1
            if not (0 <= idx < len(found)): raise ValueError
            path = found[idx]
        except Exception:
            print(f"{R}[!] Pilihan tidak valid.{X}")
            return
    if not shutil.which("nano"):
        print(f"{Y}[*] nano belum terpasang, menginstal nano...{X}")
        if not install_nano():
            print(f"{R}[ERR] Gagal menginstal nano. Edit manual: {path}{X}")
            return
    subprocess.call(["nano", path])

def box(title, items):
    w = 48
    print(f"{B}╔{'═'*w}╗{X}")
    print(f"{B}║{X} {C}{title.ljust(w-2)}{X} {B}║{X}")
    print(f"{B}╠{'═'*w}╣{X}")
    for it in items:
        vis = len(re.sub(r"\033\[[0-9;]*m", "", it))
        print(f"{B}║{X} {W}{it}{' ' * max(0, w - 2 - vis)}{X} {B}║{X}")
    print(f"{B}╚{'═'*w}╝{X}")

def main():
    while True:
        cfg = load_cfg()
        rk, _, ver = schema_keys(cfg)
        t = get_timeout()
        n_prov = len(cfg[rk])
        n_mod = sum(len(v.get("models", {})) for v in cfg[rk].values())
        sub = "OpenCode Tools — Unofficial Helper CLI".center(50)
        sep = "─" * 50
        print()
        print(f"{W} ▄▀▀▀▄ █▀▀▀▄ █▀▀▀▀ █▄  █ ▄▀▀▀▀ ▄▀▀▀▄ █▀▀▀▄ █▀▀▀▀{X}")
        print(f"{W} █   █ █▄▄▄▀ █▀▀▀  █ ▀▄█ █     █   █ █   █ █▀▀▀ {X}")
        print(f"{W} ▀▄▄▄▀ █     █▄▄▄▄ █   █ ▀▄▄▄▄ ▀▄▄▄▀ █▄▄▄▀ █▄▄▄▄{X}")
        print()
        print(f"{W} ▀▀▀▀▀ ▄▀▀▀▄ ▄▀▀▀▄ █     ▄▀▀▀▀{X}")
        print(f"{W}   █   █   █ █   █ █     ▀▀▀▄▄{X}")
        print(f"{W}   █   ▀▄▄▄▀ ▀▄▄▄▀ █▄▄▄▄ ▄▄▄▄▀       by NETMEDIA {X}")
        print(f"{B}{sep}{X}")
        print(f"{W}{sub}{X}")
        print(f"{B}{sep}{X}")
        print(f" {C}Host   :{X} {socket.gethostname()} ({ver})")
        print(f" {C}Status : {X}{n_prov} Provider | {n_mod} Model")
        print(f" {C}GitHub :{X} https://github.com/mrhan55")
        print(f"{B}{sep}{X}")
        box("CPS (Custom Provider Setting)", [
            f"[A] Atur Timeout Sync (Aktif: {Y}{t}s{W})",
            "[1] Sync semua provider",
            "[2] Sync satu provider",
            "[3] Tambah API / provider baru",
            "[4] Update URL / API key (auto-sync)",
            "[5] Hapus API / provider",
            "[6] Lihat daftar provider & model",
        ])
        box("AGENTS Setting", [
            "[7] Pasang AGENTS.md (pengguna baru)",
            "[8] Edit AGENTS.md (auto-cek/install nano)",
            "[0] Keluar",
        ])
        c = input(f"{Y}Pilih menu [A, 0-8]: {X}").strip().lower()
        if c == "a": set_timeout()
        elif c == "1":
            if any([sync_pid(cfg, p) for p in list(cfg[rk])]): save_cfg(cfg)
        elif c == "2":
            p = pick_p(cfg)
            if p and sync_pid(cfg, p): save_cfg(cfg)
        elif c == "3": add_p(cfg)
        elif c == "4": update_p(cfg)
        elif c == "5": del_p(cfg)
        elif c == "6": detail_p(cfg)
        elif c == "7": agents_init()
        elif c == "8": agents_edit()
        elif c == "0": break

if __name__ == "__main__":
    main()
