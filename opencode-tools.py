#!/usr/bin/env python3
import json, os, re, shutil, socket, subprocess, sys, time, urllib.request, urllib.error

CFG = os.path.expanduser("~/.config/opencode/opencode.json")
SFILE = os.path.expanduser("~/.config/opencode/.sync_settings.json")
APATHS = os.path.expanduser("~/.config/opencode/.agents_paths.json")
LOGF = os.path.expanduser("~/.config/opencode/opencode-tools.log")

R, G, Y, B, C, W, X = "\033[91m", "\033[92m", "\033[93m", "\033[94m", "\033[96m", "\033[97m", "\033[0m"

def load_settings():
    try:
        with open(SFILE) as f:
            d = json.load(f)
        if isinstance(d, dict):
            d.setdefault("timeout", 60)
            d.setdefault("modes", {})
            return d
    except Exception: pass
    return {"timeout": 60, "modes": {}}

def save_settings(d):
    os.makedirs(os.path.dirname(SFILE), exist_ok=True)
    with open(SFILE, "w") as f:
        json.dump(d, f, indent=2)

def get_timeout():
    try: return max(5, int(load_settings().get("timeout", 60)))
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
        st = load_settings(); st["timeout"] = val; save_settings(st)
        print(f"{G}[OK] Timeout sync diubah menjadi {val} detik.{X}")
    except ValueError:
        print(f"{R}[!] Masukkan angka bulat minimal 5 detik.{X}")

def get_pmode(pid):
    return load_settings()["modes"].get(pid, {"mode": "auto", "selected": []})

def set_pmode(pid, mode, selected=None):
    st = load_settings()
    st["modes"][pid] = {"mode": mode, "selected": list(selected or [])}
    save_settings(st)

def del_pmode(pid):
    st = load_settings()
    if pid in st["modes"]:
        del st["modes"][pid]
        save_settings(st)

def is_v2_cli():
    try:
        out = subprocess.check_output(["opencode", "--version"], stderr=subprocess.DEVNULL, text=True, timeout=3).strip()
        return out.startswith("2.")
    except Exception: return False

def schema_keys(cfg):
    if "providers" in cfg and "provider" not in cfg: return "providers", "settings", "V2"
    if "provider" in cfg: return "provider", "options", "V1"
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
    if os.path.exists(CFG): open(CFG + ".bak", "w").write(open(CFG).read())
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
        pv = ps[pid]; opt = pv.get(ok, {})
        md = get_pmode(pid).get("mode", "auto")
        tag = "Custom" if md == "custom" else "Auto"
        print(f" {i}. {pid} ({pv.get('name', pid)}) [{tag}] | {opt.get('baseURL', '-')} | Key: {mask(opt.get('apiKey', ''))} | {len(pv.get('models', {}))} model")
    return keys

def detail_p(cfg):
    rk, ok, _ = schema_keys(cfg)
    ps = cfg[rk]
    if not ps:
        print("\nBelum ada provider.")
    else:
        for idx, (pid, pv) in enumerate(ps.items(), 1):
            opt = pv.get(ok, {}); ms = list(pv.get("models", {}).keys())
            md = "Custom" if get_pmode(pid).get("mode") == "custom" else "Auto"
            print(f"\n{C}[{idx}] {pid} ({pv.get('name', pid)}) [{md}]{X} | {opt.get('baseURL', '-')} | Key: {mask(opt.get('apiKey', ''))} | {len(ms)} model")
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

def select_models_ui(all_models, prev_sel=None):
    ids = list(all_models.keys())
    prev = set(prev_sel or [])
    print(f"\n{C}--- Pilih Model ({len(ids)} tersedia) ---{X}")
    for i, mid in enumerate(ids, 1):
        mark = "*" if mid in prev else " "
        print(f"  [{i:>2}] {mark} {mid}")
    print("Ketik nomor dipisah koma/rentang (contoh: 1,3,5-7), 'all', atau '0/back' batal:")
    raw = input("Pilihan model: ").strip().lower()
    if raw in ("0", "back", "b", ""): return None
    if raw == "all": return ids
    chosen = []
    try:
        for part in raw.split(","):
            part = part.strip()
            if not part: continue
            if "-" in part:
                a, b = [int(x) for x in part.split("-", 1)]
                for k in range(a, b + 1):
                    if 1 <= k <= len(ids) and ids[k - 1] not in chosen: chosen.append(ids[k - 1])
            else:
                k = int(part)
                if 1 <= k <= len(ids) and ids[k - 1] not in chosen: chosen.append(ids[k - 1])
    except ValueError:
        print(f"{R}[!] Format pilihan tidak valid.{X}")
        return None
    if not chosen:
        print(f"{R}[!] Tidak ada model yang dipilih.{X}")
        return None
    return chosen

def fetch_with_log(pid, url, key):
    try:
        models = fetch_models(url, key)
        if not models:
            print(f"{Y}[!] {pid}: endpoint merespons OK tapi daftar model kosong.{X}")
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
    print(f"{R}[ERR] {pid}: gagal sync -> {msg}{X}")
    os.makedirs(os.path.dirname(LOGF), exist_ok=True)
    with open(LOGF, "a") as lf:
        lf.write(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {pid} ({url}): {msg}\n")
    return None

def sync_pid(cfg, pid, force_prompt=True):
    rk, ok, _ = schema_keys(cfg)
    p = cfg[rk][pid]; opt = p.get(ok, {})
    url, key = opt.get("baseURL", ""), opt.get("apiKey", "")
    if not url:
        print(f"{Y}[!] {pid}: baseURL kosong, dilewati.{X}")
        return False
    pm = get_pmode(pid)
    mode = pm.get("mode", "auto")
    action = "all"
    if force_prompt and mode == "custom":
        prev = pm.get("selected", [])
        print(f"\n{Y}[*] Provider '{pid}' memakai Custom Model Selection ({len(prev)} model terpilih).{X}")
        print("  [1] Use last customed model (sinkronkan hanya model pilihan terakhir)")
        print("  [2] Sync all (masukkan semua model & ubah ke Auto Sync)")
        print("  [3] Pilih ulang custom model")
        print("  [0] Lewati provider ini")
        ch = input("Pilih [0-3]: ").strip().lower()
        if ch in ("0", "back", "b", ""): return False
        if ch == "1": action = "last"
        elif ch == "2": action = "all_auto"
        elif ch == "3": action = "pick"
        else:
            print(f"{R}[!] Pilihan tidak valid, dilewati.{X}")
            return False

    models = fetch_with_log(pid, url, key)
    if not models: return False

    if action == "last":
        prev = pm.get("selected", [])
        kept = {m: models[m] for m in prev if m in models}
        if not kept:
            print(f"{Y}[!] Tidak ada model pilihan terakhir yang tersisa di server. Pilih ulang:{X}")
            chosen = select_models_ui(models, prev)
            if not chosen: return False
            p["models"] = {m: models[m] for m in chosen}
            set_pmode(pid, "custom", chosen)
        else:
            p["models"] = kept
            set_pmode(pid, "custom", list(kept.keys()))
        print(f"{G}[OK] {pid}: {len(p['models'])}/{len(models)} custom model disinkronkan.{X}")
        return True
    elif action == "pick":
        chosen = select_models_ui(models, pm.get("selected", []))
        if not chosen: return False
        p["models"] = {m: models[m] for m in chosen}
        set_pmode(pid, "custom", chosen)
        print(f"{G}[OK] {pid}: {len(chosen)}/{len(models)} custom model disimpan.{X}")
        return True
    else:
        p["models"] = models
        if action == "all_auto": set_pmode(pid, "auto", [])
        print(f"{G}[OK] {pid}: {len(models)} model disinkronkan.{X}")
        return True

def add_p(cfg):
    rk, ok, _ = schema_keys(cfg)
    pid = name = url = key = ""
    mode_choice = "1"
    step = 0
    while step < 5:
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
        elif step == 4:
            print("\nMode sinkronisasi model:")
            print("  [1] Auto Sync (semua model masuk otomatis)")
            print("  [2] Custom Selection Model (pilih model tertentu saja)")
            print("  [0] Kembali ubah API Key ('back')")
            v = input("Pilih mode [1-2 / back]: ").strip().lower()
            if v in ("0", "back", "b"): step = 3; continue
            if v in ("1", "2"): mode_choice = v; step = 5
            else: print(f"{R}[!] Pilihan tidak valid.{X}")

    cfg[rk][pid] = {"npm": "@ai-sdk/openai-compatible", "name": name, ok: {"baseURL": url, "apiKey": key}, "models": {}}
    if mode_choice == "1":
        set_pmode(pid, "auto", [])
        sync_pid(cfg, pid, force_prompt=False)
    else:
        models = fetch_with_log(pid, url, key)
        if models:
            chosen = select_models_ui(models)
            if chosen:
                cfg[rk][pid]["models"] = {m: models[m] for m in chosen}
                set_pmode(pid, "custom", chosen)
                print(f"{G}[OK] {pid}: {len(chosen)}/{len(models)} custom model disimpan.{X}")
            else:
                set_pmode(pid, "custom", [])
                print(f"{Y}[!] Provider disimpan tanpa model. Jalankan Sync nanti untuk memilih.{X}")
        else:
            set_pmode(pid, "custom", [])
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
        del_pmode(pid)
        save_cfg(cfg)
        print(f"{G}[OK] '{pid}' dihapus.{X}")

def del_models(cfg):
    rk, _, _ = schema_keys(cfg)
    while True:
        pid = pick_p(cfg)
        if not pid: return
        ms = cfg[rk][pid].get("models", {})
        if not ms:
            print(f"{Y}[!] Provider '{pid}' belum memiliki model.{X}")
            continue
        ids = list(ms.keys())
        print(f"\n{C}--- Hapus Model pada '{pid}' ({len(ids)} model) ---{X}")
        for i, mid in enumerate(ids, 1):
            print(f"  [{i:>2}] {mid}")
        print("Ketik nomor model yang ingin dihapus (contoh: 1,3,5-7), 'all', atau '0/back' kembali:")
        raw = input("Pilihan model: ").strip().lower()
        if raw in ("0", "back", "b", ""): continue
        targets = []
        if raw == "all":
            targets = list(ids)
        else:
            try:
                for part in raw.split(","):
                    part = part.strip()
                    if not part: continue
                    if "-" in part:
                        a, b = [int(x) for x in part.split("-", 1)]
                        for k in range(a, b + 1):
                            if 1 <= k <= len(ids) and ids[k - 1] not in targets: targets.append(ids[k - 1])
                    else:
                        k = int(part)
                        if 1 <= k <= len(ids) and ids[k - 1] not in targets: targets.append(ids[k - 1])
            except ValueError:
                print(f"{R}[!] Format pilihan tidak valid.{X}")
                continue
        if not targets:
            print(f"{R}[!] Tidak ada model yang dipilih.{X}")
            continue
        if input(f"Hapus {len(targets)} model dari '{pid}'? (y/N): ").strip().lower() != "y":
            continue
        for mid in targets:
            ms.pop(mid, None)
        remaining = list(ms.keys())
        was_auto = get_pmode(pid).get("mode", "auto") == "auto"
        set_pmode(pid, "custom", remaining)
        save_cfg(cfg)
        print(f"{G}[OK] {len(targets)} model dihapus dari '{pid}'. Tersisa {len(remaining)} model.{X}")
        if was_auto:
            print(f"{Y}[*] Mode '{pid}' diubah ke Custom agar model yang dihapus tidak langsung masuk lagi saat sync.{X}")
        return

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
    if "com.termux" in os.environ.get("PREFIX", "") and shutil.which("pkg"): cmd = "pkg install -y nano"
    elif sys.platform == "darwin" and shutil.which("brew"): cmd = "brew install nano"
    elif shutil.which("apt-get"): cmd = f"{pre}apt-get update && {pre}apt-get install -y nano"
    elif shutil.which("pacman"): cmd = f"{pre}pacman -Sy --noconfirm nano"
    elif shutil.which("dnf"): cmd = f"{pre}dnf install -y nano"
    elif shutil.which("apk"): cmd = f"{pre}apk add --no-cache nano"
    else: return False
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
        print(f" {C}Host   :{X} {socket.gethostname()} (v0.1.2)")
        print(f" {C}Status : {X}{n_prov} Provider | {n_mod} Model")
        print(f" {C}GitHub :{X} https://github.com/mrhan55")
        print(f"{B}{sep}{X}")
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
            "[0] Keluar",
        ])
        c = input(f"{Y}Pilih menu [A, 0-9]: {X}").strip().lower()
        if c == "a": set_timeout()
        elif c == "1":
            if any([sync_pid(cfg, p) for p in list(cfg[rk])]): save_cfg(cfg)
        elif c == "2":
            p = pick_p(cfg)
            if p and sync_pid(cfg, p): save_cfg(cfg)
        elif c == "3": add_p(cfg)
        elif c == "4": update_p(cfg)
        elif c == "5": del_p(cfg)
        elif c == "6": del_models(cfg)
        elif c == "7": detail_p(cfg)
        elif c == "8": agents_init()
        elif c == "9": agents_edit()
        elif c == "0": break

if __name__ == "__main__":
    main()