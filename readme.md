# OpenCode Tools by NETMEDIA

[![Tests](https://github.com/mrhan55/OpenCode-Tools/actions/workflows/tests.yml/badge.svg)](https://github.com/mrhan55/OpenCode-Tools/actions/workflows/tests.yml)

Unofficial helper CLI untuk mengelola **Custom Provider (CPS)** dan **`AGENTS.md`** pada [OpenCode](https://opencode.ai).

<img width="623" height="689" alt="Screenshot 2026-12-07 163353" src="https://github.com/user-attachments/assets/421eec4d-a8c0-4f42-8e6c-1c9376ed5fc1" />


## Cara Update — Pengguna Baru & Lama

Tidak perlu buka GitHub. Tool memeriksa versi baru sendiri.

| Kamu | Yang dilakukan |
| --- | --- |
| **Pengguna baru** | Jalankan installer sekali — selalu memasang versi terbaru |
| **Pengguna lama (v1.0.0+)** | Buka tool → pilih menu **`[U]`** → klik **Update sekarang** |
| **Masih di v0.1.2 atau lebih lama** | Jalankan installer **sekali** (versi lama belum punya menu `[U]`), setelah itu bisa lewat menu |

Installer selalu mengambil file terbaru dari branch `main`:

```bash
curl -4fsSL https://raw.githubusercontent.com/mrhan55/OpenCode-Tools/main/install.sh | bash
```

Saat ada versi baru, banner otomatis memberi tahu:

```
Host   : namahost (v1.0.0)
Status : 3 Provider | 84 Model
Update : versi 1.0.1 tersedia! Pilih [U] untuk memperbarui
```

Pilih `[U]`, lalu tinggal pilih **Update sekarang** atau **Nanti saja**.
Data provider, API key, dan model **tidak tersentuh** — hanya file program yang
diganti, dengan backup `.bak` otomatis.

Config gaya v0.1.2 sudah diuji terbaca sempurna oleh versi terbaru, jadi
pembaruan dari versi lama **aman tanpa migrasi**.

Rincian lengkap: [Update & Versi](#update--versi).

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

## Fitur Utama (v1.0.3)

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
* **Auto-clear & jeda baca:** layar dibersihkan tiap kembali ke menu supaya output tidak menumpuk. Menu **[1]** dan **[2]** berhenti sejenak (`Tekan Enter ...`) agar log hasil sync sempat dibaca, sama seperti menu **[7]**. Lihat [Auto-Clear Layar](#auto-clear-layar).

### Auto-Clear Layar

Menu utama dibersihkan setiap kali digambar ulang, jadi output dari eksekusi
sebelumnya tidak menumpuk dan banner tidak terdorong keluar layar.

**Mematikan auto-clear** bila tidak diinginkan:

```bash
# khusus satu kali jalan
OPENCODE_TOOLS_NO_CLEAR=1 opencode-tools

# atau lewat NO_COLOR (sekaligus mematikan warna)
NO_COLOR=1 opencode-tools

# permanen untuk sesi shell
export OPENCODE_TOOLS_NO_CLEAR=1
opencode-tools
```

Auto-clear juga **otomatis tidak aktif** saat output dialihkan ke pipe atau file,
misalnya `opencode-tools > log.txt`, supaya berkas log tetap utuh tanpa karakter
escape.

### Update Mandiri

- **[U] Cek & pasang update:** memeriksa versi terbaru di repo. Bila ada, ditampilkan pilihan **Update sekarang** atau **Nanti saja**.
- **Notifikasi otomatis:** banner menampilkan `Update : versi X.Y.Z tersedia!` begitu versi baru terdeteksi — tidak perlu membuka GitHub.
- **CLI:** `opencode-tools --check-update` untuk cek saja (exit code `1` bila ada update) dan `opencode-tools --update` untuk memasang langsung.

## Update & Versi

Tidak perlu membuka GitHub untuk tahu ada versi baru. Tool memeriksanya sendiri.

### Kalau kamu pengguna baru

Cukup jalankan installer sekali:

```bash
curl -4fsSL https://raw.githubusercontent.com/mrhan55/OpenCode-Tools/main/install.sh | bash
opencode-tools
```

Installer selalu mengambil file terbaru dari branch `main`, jadi yang terpasang
selalu versi terkini. Cek versi yang terpasang kapan saja:

```bash
opencode-tools --version
```

### Kalau kamu pengguna lama

Ada dua kemungkinan, tergantung versi yang terpasang sekarang.

**A. Sudah di v1.0.0 atau lebih baru** → perbarui langsung dari dalam tool:

```bash
opencode-tools
```

Kalau ada versi baru, banner langsung memberi tahu:

```
Host   : namahost (v1.0.0)
Status : 3 Provider | 84 Model
Update : versi 1.0.1 tersedia! Pilih [U] untuk memperbarui
```

Pilih **`[U]`**, lalu tool menampilkan pilihan:

```
--- Cek Pembaruan ---
Versi terpasang : v1.0.0
Versi tersedia  : v1.0.1

  [1] Update sekarang
  [2] Nanti saja
```

Pilih **1** untuk memasang, atau **2** kalau mau menundanya. Tidak ada paksaan —
tool akan mengingatkan lagi lain waktu.

**B. Masih di v0.1.2 atau lebih lama** → jalankan installer **satu kali**:

```bash
curl -4fsSL https://raw.githubusercontent.com/mrhan55/OpenCode-Tools/main/install.sh | bash
```

Ini perlu karena fitur pembaruan mandiri baru ada sejak **v1.0.0**. Versi lama
belum punya menu `[U]`, jadi belum bisa memperbarui dirinya sendiri. Setelah
sekali ini, pembaruan berikutnya cukup dari dalam tool.

### Cara lain lewat terminal

| Perintah | Fungsi |
| --- | --- |
| `opencode-tools` → `[U]` | Cek update, lalu pilih update atau tunda (interaktif) |
| `opencode-tools --check-update` | Cek saja. Exit code `1` bila ada versi baru, `0` bila sudah terbaru |
| `opencode-tools --update` | Langsung pasang versi terbaru |
| `opencode-tools --version` | Tampilkan versi terpasang |

### Yang perlu diketahui

- **Pembaruan dari v1.0.0 ke atas aman** — format `opencode.json`, lokasi
  `.sync_settings.json`, dan `.agents_paths.json` tidak berubah. Tidak ada
  migrasi manual.
- **Pembaruan dari v0.1.2 juga aman.** Sudah diuji: config gaya v0.1.2 dibaca
  v1.0.1 dengan benar — provider, model, timeout, dan mode `Custom` semuanya
  utuh.
- **Data kamu tidak tersentuh.** Update hanya mengganti file program; provider,
  API key, model, dan pengaturan sync tetap seperti sebelumnya.
- **Versi lama disimpan** sebagai `opencode-tools.py.bak` sebelum diganti, jadi
  selalu bisa dikembalikan bila ada masalah.
- **Pergantian file bersifat atomik**, sehingga update yang terputus di tengah
  (listrik mati, koneksi putus) tidak akan merusak instalasi.
- **Tanpa internet tetap jalan.** Kalau pengecekan versi gagal, tool hanya
  melewatinya dan tetap berfungsi normal — tidak ada error.
- **Hasil cek versi di-cache 6 jam** agar banner tidak terus-menerus memanggil
  jaringan. Pakai `--check-update` bila ingin memaksa cek ulang saat itu juga.

### Riwayat versi

Lihat [CHANGELOG.md](CHANGELOG.md) untuk rincian setiap rilis, atau
[halaman Releases](https://github.com/mrhan55/OpenCode-Tools/releases) untuk
catatan pembaruan per versi.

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
