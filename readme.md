# OpenCode Tools by NETMEDIA

Unofficial helper CLI untuk mengelola **Custom Provider (CPS)** dan **`AGENTS.md`** pada [OpenCode](https://opencode.ai).

<img width="741" height="691" alt="Screenshot 2026-12-05 182906" src="https://github.com/user-attachments/assets/9a1cedeb-81e2-4798-b71f-c2a27965e8b2" />

## Dukungan Sistem & Versi

Cukup gunakan **satu perintah instalasi yang sama**—installer akan mendeteksi sistem Anda secara otomatis:

- **Sistem Operasi:** Linux (Proxmox LXC, Debian, Ubuntu, Arch, Fedora, Alpine), Windows (via WSL), macOS (Homebrew), dan Android (**Termux**).
- **Versi OpenCode:** Otomatis mendukung **OpenCode V1** (`provider` / `options`) dan **OpenCode V2** (`providers` / `settings`).

## Prasyarat

Pastikan **OpenCode** sudah terpasang di sistem Anda terlebih dahulu (jika belum, pasang lewat `curl -fsSL https://opencode.ai/install | bash` untuk V1 atau `curl -fsSL https://opencode.ai/v2/install | bash` untuk V2).

## Instalasi Cepat

Jalankan perintah berikut di terminal (Linux / LXC / WSL / macOS / Termux):

```bash
curl -4fsSL https://raw.githubusercontent.com/mrhan55/OpenCode-Tools/main/install.sh | bash
```

Setelah selesai, jalankan tool dengan perintah:

```bash
opencode-tools
```

## Fitur Utama

### CPS (Custom Provider Setting)
- **[A] Atur Timeout Sync:** Kustomisasi batas waktu sinkronisasi (default 60 detik).
- **[1] & [2] Auto-Sync Model:** Mengambil daftar model terbaru dari endpoint `/v1/models` (mengganti daftar lama agar model yang sudah tidak aktif tidak menumpuk).
- **[3] Tambah API / Provider:** Wizard interaktif dengan navigasi `back` bertahap ke isian sebelumnya.
- **[4] Update URL / API Key:** Mengubah endpoint/key lalu otomatis *re-sync* daftar model.
- **[5] Hapus API / Provider:** Menghapus provider beserta seluruh modelnya.
- **[6] Lihat Daftar Provider & Model:** Menampilkan seluruh provider, URL, API key, dan daftar modelnya sekaligus.
- **Error Log:** Mencatat kegagalan sinkronisasi ke `~/.config/opencode/opencode-tools.log`.

### AGENTS Setting
- **[7] Pasang `AGENTS.md`:** Membuat template `AGENTS.md` di Global (`~/.config/opencode/AGENTS.md`), folder proyek saat ini, atau *custom path*.
- **[8] Edit `AGENTS.md`:** Otomatis mencari file `AGENTS.md` (termasuk *custom path*), memasang `nano` otomatis sesuai OS jika belum ada, dan langsung membuka editor.
