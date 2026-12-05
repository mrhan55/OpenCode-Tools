# OpenCode Tools by NETMEDIA

Unofficial helper CLI untuk mengelola **Custom Provider (CPS)** dan **`AGENTS.md`** pada [OpenCode](https://opencode.ai) di lingkungan Linux / Proxmox LXC.
<img width="741" height="691" alt="Screenshot 2026-12-05 182906" src="https://github.com/user-attachments/assets/6d760d93-6b8d-447f-92e8-832de1159228" />

## Fitur Utama

### CPS (Custom Provider Setting)
- **[A] Atur Timeout Sync:** Kustomisasi batas waktu koneksi sinkronisasi (default 60 detik).
- **[1] & [2] Auto-Sync Model:** Mengambil daftar model terbaru dari endpoint `/v1/models` (mengganti daftar lama agar model yang sudah tidak aktif tidak menumpuk).
- **[3] Tambah API / Provider:** Wizard interaktif dengan navigasi `back` bertahap.
- **[4] Update URL / API Key:** Mengubah endpoint/key lalu otomatis *re-sync* daftar model.
- **[5] Hapus API / Provider:** Menghapus provider beserta seluruh modelnya.
- **[6] Lihat Daftar Provider & Model:** Menampilkan seluruh provider, URL, API key, dan daftar modelnya sekaligus.
- **Error Log:** Mencatat kegagalan sinkronisasi ke `~/.config/opencode/opencode-tools.log`.

### AGENTS Setting
- **[7] Pasang `AGENTS.md`:** Membuat template `AGENTS.md` di Global (`~/.config/opencode/AGENTS.md`), folder proyek saat ini, atau *custom path*.
- **[8] Edit `AGENTS.md`:** Otomatis mencari file `AGENTS.md` (termasuk *custom path*), mengecek/memasang `nano` jika belum ada, dan membuka editor.

## Instalasi Cepat

Jalankan perintah berikut di terminal Linux / LXC Anda:

```bash
curl -4fsSL https://raw.githubusercontent.com/mrhan55/OpenCode-Tools/main/install.sh | bash
```

Setelah terpasang, jalankan dengan mengetik:

```bash
opencode-tools
```
