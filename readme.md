# OpenCode Tools by NETMEDIA

Unofficial helper CLI untuk mengelola **Custom Provider (CPS)** dan **`AGENTS.md`** pada [OpenCode](https://opencode.ai).

<img width="643" height="671" alt="Screenshot 2026-12-05 222607" src="https://github.com/user-attachments/assets/29197b5c-c351-4fbc-b32c-7c731086b6b2" />

## Dukungan Sistem & Versi

Cukup gunakan **satu perintah instalasi yang sama**—installer akan mendeteksi sistem Anda secara otomatis:

* **Sistem Operasi:** Linux (Proxmox LXC, Debian, Ubuntu, Arch, Fedora, Alpine), Windows (via WSL), macOS (Homebrew), dan Android (**Termux**).
* **Versi OpenCode:** Otomatis mendukung **OpenCode V1** (`provider` / `options`) dan **OpenCode V2** (`providers` / `settings`).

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

## Fitur Utama (v0.1.2)

### CPS (Custom Provider Setting)

* **\[A\] Atur Timeout Sync:** Kustomisasi batas waktu sinkronisasi (default 60 detik).
* **\[1\] Sync Semua Provider & \[2\] Sync Satu Provider:** Mengambil daftar model terbaru dari endpoint `/v1/models`. Provider mode **Auto** langsung menyinkronkan semua model, sedangkan provider mode **Custom** menampilkan opsi *Use last customed model*, *Sync all*, *Pilih ulang custom model*, atau *Lewati*.
* **\[3\] Tambah API / Provider Baru:** Wizard interaktif dengan navigasi `back` bertahap serta pilihan mode **Auto Sync** atau **Custom Selection Model** (pilih nomor/rentang model tertentu seperti `1,3,5-7`).
* **\[4\] Update URL / API Key (auto-sync):** Mengubah endpoint/key lalu otomatis *re-sync* sesuai mode provider (`Auto` atau `Custom`).
* **\[5\] Hapus API / Provider:** Menghapus provider beserta seluruh modelnya.
* **\[6\] Hapus Model:** Menghapus model tertentu dari provider yang dipilih (otomatis beralih ke mode `Custom` agar model yang dihapus tidak langsung masuk lagi saat sync).
* **\[7\] Lihat Daftar Provider & Model:** Menampilkan seluruh provider, mode (`Auto`/`Custom`), URL, API key, dan daftar modelnya sekaligus.
* **Error Log:** Mencatat kegagalan sinkronisasi ke `~/.config/opencode/opencode-tools.log`.

### AGENTS Setting

* **\[8\] Pasang `AGENTS.md` (Pengguna Baru):** Membuat template `AGENTS.md` di Global (`~/.config/opencode/AGENTS.md`), folder proyek saat ini, atau *custom path*.
* **\[9\] Edit `AGENTS.md` (Auto-Cek/Install Nano):** Otomatis mencari file `AGENTS.md` (termasuk *custom path*), memasang `nano` otomatis sesuai OS jika belum ada, dan langsung membuka editor.
