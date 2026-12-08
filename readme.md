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

Installer selalu mengambil file terbaru dari branch `main`.
**Perintahnya berbeda per platform** — Linux/macOS/WSL/Termux pakai `curl | bash`,
Windows native pakai `irm | iex`:

```bash
# Linux / macOS / WSL / Termux
curl -4fsSL https://raw.githubusercontent.com/mrhan55/OpenCode-Tools/main/install.sh | bash
```

```powershell
# Windows native (PowerShell) — TANPA WSL, TANPA sudo
irm https://raw.githubusercontent.com/mrhan55/OpenCode-Tools/main/install.ps1 | iex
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

* **Sistem Operasi:** Linux (Proxmox LXC, Debian, Ubuntu, Arch, Fedora, Alpine), **Windows native** (PowerShell, tanpa WSL), Windows (via WSL), macOS (Homebrew), dan Android (**Termux**).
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

Kebutuhan tambahan:

* **Linux / macOS / Termux:** `python3` (≥ 3.8) — installer memasangnya otomatis bila paket manager dikenali.
* **Windows:** **Python 3 ≥ 3.8** — installer mendeteksi `python`/`py -3`, lalu mencoba memasang lewat `winget` bila belum ada. Kalau `winget` tidak tersedia, pasang manual dari [python.org](https://www.python.org/downloads/windows/) dan centang **"Add python.exe to PATH"**.

## Instalasi Cepat

Pilih sesuai sistem operasi kamu. **Link-nya berbeda** karena format skrip
installer-nya berbeda: `.sh` untuk shell Unix, `.ps1` untuk PowerShell.

### Linux / LXC / macOS / WSL / Termux

```bash
curl -4fsSL https://raw.githubusercontent.com/mrhan55/OpenCode-Tools/main/install.sh | bash
```

### Windows native (tanpa WSL)

Buka **PowerShell** — cukup PowerShell biasa, **tidak perlu Administrator**:

```powershell
irm https://raw.githubusercontent.com/mrhan55/OpenCode-Tools/main/install.ps1 | iex
```

Kalau ingin memeriksa isi skrip dulu sebelum menjalankannya:

```powershell
Invoke-WebRequest https://raw.githubusercontent.com/mrhan55/OpenCode-Tools/main/install.ps1 -OutFile install.ps1
notepad install.ps1
powershell -ExecutionPolicy Bypass -File .\install.ps1
```

> **Kenapa `install.sh` tidak bisa dipakai di Windows?** Karena `install.sh`
> adalah skrip **bash**. Di Command Prompt/PowerShell tidak ada `bash`, dan
> tidak ada `sudo` — jadi installer Windows memakai PowerShell dan tidak pernah
> meminta password sama sekali.

Setelah selesai, jalankan tool dengan perintah:

```bash
opencode-tools
```

```powershell
# Windows
opencode-tools
```

> Di Windows, **buka jendela terminal baru** dulu supaya perubahan PATH terbaca.

### Beda perintah per platform (ringkas)

| Platform | Installer | Perintah pasang |
| --- | --- | --- |
| Linux / LXC / macOS / WSL / Termux | `install.sh` | `curl -4fsSL .../install.sh \| bash` |
| **Windows native** | `install.ps1` | `irm .../install.ps1 \| iex` |

## Instalasi di Windows (Detail)

### Apa yang dilakukan installer Windows

```
[1/4] Deteksi Windows + arsitektur (x86_64 / arm64; x86 ditolak)
[2/4] Cek Python 3 >= 3.8, kalau tidak ada -> otomatis lewat winget
[3/4] Unduh opencode-tools.py ke %LOCALAPPDATA%\OpenCodeTools\
[4/4] Buat launcher .cmd, verifikasi --version, daftarkan ke PATH user
      -> backup opencode.json ke opencode.json.pre-opencode-tools
```

Tidak ada `sudo`, tidak ada hak Administrator, dan tidak ada perubahan di luar
folder `%LOCALAPPDATA%\OpenCodeTools` serta PATH milik user itu sendiri.

### Perbedaan path: Linux vs Windows

Ini yang **berbeda**, dan sudah disesuaikan otomatis oleh `opencode-tools.py`:

| Item | Linux / macOS / Termux | Windows native |
| --- | --- | --- |
| Config OpenCode | `~/.config/opencode/opencode.json` | `%USERPROFILE%\.config\opencode\opencode.json` |
| Bila `XDG_CONFIG_HOME` diset | `$XDG_CONFIG_HOME/opencode` | `%XDG_CONFIG_HOME%\opencode` |
| Pengaturan tool | `~/.config/opencode/.sync_settings.json` | `%USERPROFILE%\.config\opencode\.sync_settings.json` |
| Log sync | `~/.config/opencode/opencode-tools.log` | `%USERPROFILE%\.config\opencode\opencode-tools.log` |
| Lokasi program | `/usr/local/bin/opencode-tools` | `%LOCALAPPDATA%\OpenCodeTools\opencode-tools.cmd` |
| Python | `python3` | `python.exe` / `py -3` / install per-user |
| Editor `AGENTS.md` | `nano` -> `vim` -> `vi` | `notepad.exe` (sudah bawaan) |
| Password sudo | perlu untuk `/usr/local/bin` | **tidak ada** |

> OpenCode di Windows tetap membaca folder `.config/opencode`, bukan `%APPDATA%`.
> Jadi config tetap berada di `%USERPROFILE%\.config\opencode\`.

### Hal khusus Windows yang sudah ditangani

* **Warna ANSI/VT** — Windows 10 lama (conhost) belum mengaktifkan VT. Tool
  mendeteksinya lewat `SetConsoleMode`; bila tidak didukung, warna dimatikan
  otomatis supaya tidak muncul teks sampah seperti `←[91m`.
* **Encoding** — semua baca/tulis file memakai UTF-8 eksplisit. Default Windows
  (`cp1252`) bisa gagal pada karakter non-ASCII.
* **`os.replace` terkunci** — antivirus/editor bisa memegang file; ada retry
  singkat lalu fallback tulis langsung.
* **`opencode.cmd`** — deteksi skema V1/V2 memakai `shell=True` karena
  `.cmd`/`.bat` tidak bisa dieksekusi langsung oleh `subprocess`.
* **Launcher `.cmd`** — ditulis dengan CRLF; `cmd.exe` tidak menerima LF saja.
* **PATH user** — entri PATH dikumpulkan sebagai array sebelum ditambah, supaya
  PATH yang hanya berisi satu entri tidak tergabung tanpa pemisah `;`
  (dua folder berbeda akan menempel jadi satu path rusak).
* **Code page launcher** — `.cmd` ditulis memakai code page OEM sistem, bukan
  UTF-8, lalu diverifikasi bisa dibaca balik persis. Bila path Python memuat
  karakter di luar code page itu (mis. profil bernama aksen), installer memilih
  pemanggil pendek `py -3` / `python` yang selalu ASCII; kalau tidak ada yang
  aman, instalasi berhenti dengan pesan jelas alih-alih menulis launcher rusak.
* **Alias Python palsu** — alias `python.exe` di `WindowsApps` (yang hanya
  membuka Microsoft Store) diabaikan saat deteksi.

### Variabel environment (opsional)

| Variabel | Fungsi |
| --- | --- |
| `OPENCODE_TOOLS_REPO_RAW` | Ganti sumber raw (mirror / repo lokal) |
| `OPENCODE_TOOLS_DIR` | Ganti folder target (default `%LOCALAPPDATA%\OpenCodeTools`) |
| `OPENCODE_TOOLS_NO_CLEAR` | Jangan bersihkan layar |
| `NO_COLOR` | Matikan warna ANSI |

Contoh memasang dari mirror:

```powershell
$env:OPENCODE_TOOLS_REPO_RAW = "https://mirror.local/opencode-tools/main"
irm "$env:OPENCODE_TOOLS_REPO_RAW/install.ps1" | iex
```

### Uninstall di Windows

```powershell
Remove-Item -Recurse -Force "$env:LOCALAPPDATA\OpenCodeTools"
# lalu hapus folder itu dari PATH user (Environment Variables -> Path)
```

Config OpenCode tidak disentuh. Untuk memulihkan backup:

```powershell
Copy-Item "$env:USERPROFILE\.config\opencode\opencode.json.pre-opencode-tools" `
          "$env:USERPROFILE\.config\opencode\opencode.json"
```

## Fitur Utama (v1.1.0)

### CPS (Custom Provider Setting)

* **\[A\] Atur Timeout Sync:** Kustomisasi batas waktu sinkronisasi (default 60 detik).
* **\[1\] Sync Semua Provider:** Menyinkronkan seluruh provider lalu merangkum mana yang berhasil dan mana yang dilewati/gagal.
* **\[2\] Sync Satu Provider:** Mengambil daftar model terbaru dari endpoint `/models`. Provider mode **Auto** langsung menyinkronkan semua model, sedangkan provider mode **Custom** menampilkan opsi *Use last customed model*, *Sync all*, *Pilih ulang custom model*, atau *Lewati*.
* **\[3\] Tambah API / Provider Baru:** Wizard interaktif dengan navigasi `back` bertahap serta pilihan mode **Auto Sync** atau **Custom Selection Model** (pilih nomor/rentang model tertentu seperti `1,3,5-7`).
* **\[4\] Update URL / API Key (auto-sync):** Mengubah endpoint/key lalu otomatis *re-sync* sesuai mode provider (`Auto` atau `Custom`).
* **\[5\] Hapus API / Provider:** Menghapus provider beserta seluruh modelnya.
* **\[6\] Hapus Model:** Menghapus model tertentu dari provider yang dipilih (otomatis beralih ke mode `Custom` agar model yang dihapus tidak langsung masuk lagi saat sync).
* **\[7\] Lihat Daftar Provider & Model:** Menampilkan seluruh provider, mode (`Auto`/`Custom`), URL, API key (dimaskir), dan daftar modelnya sekaligus.
* **Error Log:** Mencatat kegagalan sinkronisasi ke `~/.config/opencode/opencode-tools.log` (`%USERPROFILE%\.config\opencode\opencode-tools.log` di Windows).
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

Di Windows (PowerShell):

```powershell
$env:OPENCODE_TOOLS_NO_CLEAR = "1"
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

**B. Masih di v0.1.2 atau lebih lama** → jalankan installer **satu kali**
(pakai perintah sesuai platform kamu):

```bash
# Linux / macOS / WSL / Termux
curl -4fsSL https://raw.githubusercontent.com/mrhan55/OpenCode-Tools/main/install.sh | bash
```

```powershell
# Windows native
irm https://raw.githubusercontent.com/mrhan55/OpenCode-Tools/main/install.ps1 | iex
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

Semua perintah itu bekerja sama di Windows (`opencode-tools.cmd` meneruskan
argumen apa adanya ke `opencode-tools.py`).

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

* **\[8\] Pasang `AGENTS.md` (Pengguna Baru):** Membuat template `AGENTS.md` di Global (`~/.config/opencode/AGENTS.md`, atau `%USERPROFILE%\.config\opencode\AGENTS.md` di Windows), folder proyek saat ini, atau *custom path*.
* **\[9\] Edit `AGENTS.md` (Auto-Cek/Install Nano):** Otomatis mencari file `AGENTS.md` (termasuk *custom path*), memilih editor yang tersedia (`$EDITOR` → `nano` → `vim` → `vi`), dan memasang `nano` otomatis sesuai OS jika belum ada. **Di Windows** tidak perlu memasang apa pun — langsung membuka `notepad.exe` yang sudah bawaan.

## Keamanan Penulisan Config

* **Backup otomatis:** `opencode.json.bak` dibuat setiap kali config disimpan.
* **Penulisan atomik:** data ditulis ke file sementara lalu dipindahkan dengan `os.replace`, sehingga config tidak pernah dalam keadaan setengah jadi.
* **API key dimaskir** saat ditampilkan (`sk-a***3456`), aman untuk *screen sharing*.
* **Validasi input:** URL wajib diawali `http://` / `https://`, ID provider dibatasi karakter aman (`A-Z a-z 0-9 . _ -`), dan timeout minimal 5 detik.

## Struktur File

Linux / macOS / Termux (`~` = home):

```
~/.config/opencode/opencode.json          # config provider (dikelola tool ini)
~/.config/opencode/.sync_settings.json    # timeout + mode per provider
~/.config/opencode/.agents_paths.json     # daftar path AGENTS.md yang dipantau
~/.config/opencode/opencode-tools.log     # log kegagalan sync
```

Windows native (`%USERPROFILE%` = `C:\Users\<nama kamu>`):

```
%USERPROFILE%\.config\opencode\opencode.json          # config provider
%USERPROFILE%\.config\opencode\.sync_settings.json    # timeout + mode per provider
%USERPROFILE%\.config\opencode\.agents_paths.json     # daftar path AGENTS.md
%USERPROFILE%\.config\opencode\opencode-tools.log     # log kegagalan sync
%LOCALAPPDATA%\OpenCodeTools\opencode-tools.py         # program
%LOCALAPPDATA%\OpenCodeTools\opencode-tools.cmd        # launcher
```

## Pengembangan

```bash
# jalankan test suite
python3 tests/test_opencode_tools.py
```

Test mencakup deteksi skema V1/V2, round-trip config, penulisan atomik dan backup, parsing rentang model, masking key, mode provider, operasi `AGENTS.md`, serta penjaga statis untuk `install.ps1`. CI menjalankan suite ini di Ubuntu + macOS untuk Python 3.9–3.13, plus job `windows-installer` yang mem-parse `install.ps1` dengan PowerShell 7.

## Lisensi

MIT
