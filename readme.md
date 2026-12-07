# OpenCode Tools by NETMEDIA

[![Tests](https://github.com/mrhan55/OpenCode-Tools/actions/workflows/tests.yml/badge.svg)](https://github.com/mrhan55/OpenCode-Tools/actions/workflows/tests.yml)

Unofficial helper CLI untuk mengelola **Custom Provider (CPS)** dan **`AGENTS.md`** pada [OpenCode](https://opencode.ai).

<img width="643" height="671" alt="Screenshot 2026-12-05 222607" src="https://github.com/user-attachments/assets/29197b5c-c351-4fbc-b32c-7c731086b6b2" />

## Dukungan Sistem & Versi

Cukup gunakan **satu perintah instalasi yang sama**—installer akan mendeteksi sistem Anda secara otomatis:

* **Sistem Operasi:** Linux (Proxmox LXC, Debian, Ubuntu, Arch, Fedora, Alpine), Windows (via WSL), macOS (Homebrew), dan Android (**Termux**).
* **Versi OpenCode:** Otomatis mendukung **OpenCode V1** (`provider` / `options`) dan **OpenCode V2** (`providers` / `settings`).

Skema mana yang dipakai ditentukan dari isi config Anda, bukan dari tebakan:

| Skema | Penanda di config | Struktur |
| --- | --- | --- |
| **V1** | ada key `provider` | `provider` + `options` |
| **V2** | ada key `providers` | `providers` + `settings` |

Bila config belum ada sama sekali, tool menebak dari versi binary `opencode` (`2.x` → V2, selain itu V1).

Python 3 stdlib saja — tanpa dependensi eksternal.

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

## Fitur Utama (v1.0.1)

### CPS (Custom Provider Setting)

* **\[A\] Atur Timeout Sync:** Kustomisasi batas waktu sinkronisasi (default 60 detik).
* **\[1\] Sync Semua Provider:** Menyinkronkan seluruh provider lalu merangkum mana yang berhasil dan mana yang dilewati/gagal.
* **\[2\] Sync Satu Provider:** Mengambil daftar model terbaru dari endpoint `/models`. Provider mode **Auto** langsung menyinkronkan semua model, sedangkan provider mode **Custom** menampilkan opsi *Use last customed model*, *Sync all*, *Pilih ulang custom model*, atau *Lewati*.
* **\[3\] Tambah API / Provider Baru:** Wizard interaktif dengan navigasi `back` bertahap serta pilihan mode **Auto Sync** atau **Custom Selection Model** (pilih nomor/rentang model tertentu seperti `1,3,5-7`).
* **\[4\] Update URL / API Key (auto-sync):** Mengubah endpoint/key lalu otomatis *re-sync* sesuai mode provider (`Auto` atau `Custom`).
* **\[5\] Hapus API / Provider:** Menghapus provider beserta seluruh modelnya.
* **\[6\] Hapus Model:** Menghapus model tertentu dari provider yang dipilih (otomatis beralih ke mode `Custom` agar model yang dihapus tidak langsung masuk lagi saat sync).
* **\[7\] Lihat Daftar Provider & Model:** Menampilkan seluruh provider, mode (`Auto`/`Custom`), URL, API key (dimaskir), dan daftar modelnya sekaligus.
* **Error Log:** Mencatat kegagalan sinkronisasi ke `~/.config/opencode/opencode-tools.log`.

### Update Mandiri

- **[U] Cek & pasang update:** memeriksa versi terbaru di repo. Bila ada, ditampilkan pilihan **Update sekarang** atau **Nanti saja**.
- **Notifikasi otomatis:** banner menampilkan `Update : versi X.Y.Z tersedia!` begitu versi baru terdeteksi — tidak perlu membuka GitHub.
- **CLI:** `opencode-tools --check-update` untuk cek saja (exit code `1` bila ada update) dan `opencode-tools --update` untuk memasang langsung.

### AGENTS Setting

* **\[8\] Pasang `AGENTS.md` (Pengguna Baru):** Membuat template `AGENTS.md` di Global (`~/.config/opencode/AGENTS.md`), folder proyek saat ini, atau *custom path*.
* **\[9\] Edit `AGENTS.md` (Auto-Cek/Install Nano):** Otomatis mencari file `AGENTS.md` (termasuk *custom path*), memilih editor yang tersedia (`$EDITOR` → `nano` → `vim` → `vi`), dan memasang `nano` otomatis sesuai OS jika belum ada.

## Keamanan Penulisan Config

* **Backup otomatis:** `opencode.json.bak` dibuat setiap kali config disimpan.
* **Penulisan atomik:** data ditulis ke file sementara lalu dipindahkan dengan `os.replace`, sehingga config tidak pernah dalam keadaan setengah jadi.
* **API key dimaskir** saat ditampilkan (`sk-a***3456`), aman untuk *screen sharing*.
* **Validasi input:** URL wajib diawali `http://` / `https://`, ID provider dibatasi karakter aman (`A-Z a-z 0-9 . _ -`), dan timeout minimal 5 detik.

## Struktur File

```
~/.config/opencode/opencode.json          # config provider (dikelola tool ini)
~/.config/opencode/.sync_settings.json    # timeout + mode per provider
~/.config/opencode/.agents_paths.json     # daftar path AGENTS.md yang dipantau
~/.config/opencode/opencode-tools.log     # log kegagalan sync
```

## Pengembangan

```bash
# jalankan test suite
python3 tests/test_opencode_tools.py
```

Test mencakup deteksi skema V1/V2, round-trip config, penulisan atomik dan backup, parsing rentang model, masking key, mode provider, serta operasi `AGENTS.md`. CI menjalankan suite ini di Ubuntu + macOS untuk Python 3.9–3.13.

## Lisensi

MIT
