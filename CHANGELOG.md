# Changelog

Semua perubahan penting pada proyek ini didokumentasikan di file ini.
Format mengikuti [Keep a Changelog](https://keepachangelog.com/) dan
[Semantic Versioning](https://semver.org/lang/id/).

## [1.1.0] - 2026-12-08

### Ditambahkan

- **Dukungan Windows native** lewat `install.ps1` (PowerShell 5.1+/7, tanpa WSL,
  tanpa sudo): deteksi arsitektur x64/arm64, cari Python 3 (`python`, `py -3`,
  folder instalasi per-user) atau pasang otomatis via `winget`, unduh tool ke
  `%LOCALAPPDATA%\OpenCodeTools`, buat launcher `.cmd`, daftarkan ke PATH user,
  dan backup `opencode.json` sebelum pemakaian pertama.
- `opencode-tools.py` jadi lintas platform: folder config mengikuti
  `%USERPROFILE%\.config\opencode` di Windows (atau `%XDG_CONFIG_HOME%`), deteksi
  dukungan VT console dengan fallback tanpa warna, UTF-8 eksplisit pada semua
  baca/tulis, retry `os.replace` bila file terkunci antivirus/editor, dan
  `shell=True` khusus `opencode.cmd`.
- Menu `[9]` di Windows membuka `notepad.exe` (tanpa perlu memasang nano).
- README: bagian instalasi Windows, tabel perbedaan path Linux vs Windows,
  langkah uninstall, dan daftar variabel environment.
- CI: job `windows-installer` — parse `install.ps1` dengan PowerShell 7 dan
  menjaga aturan launcher/PATH.

### Diperbaiki

- **Installer Windows bisa menghasilkan PATH user yang rusak.** Entri PATH
  dikumpulkan lewat pipeline tanpa `@()`; bila PATH hanya berisi satu entri,
  hasilnya string tunggal sehingga `$parts + $Dest` menggabung dua folder tanpa
  pemisah `;` (dua path menempel jadi satu).
- **Launcher `.cmd` rusak bila path Python mengandung karakter non-ASCII.**
  Launcher ditulis dengan encoding ASCII, jadi `C:\Users\José\...` menjadi
  `C:\Users\Jos?\...` dan perintah tidak bisa dijalankan. Sekarang launcher
  ditulis memakai code page OEM sistem, diverifikasi dengan uji round-trip, dan
  installer memilih pemanggil pendek (`py -3` / `python`) yang selalu ASCII bila
  path absolut tidak bisa direpresentasikan. Bila tidak ada yang aman,
  instalasi berhenti dengan pesan jelas daripada menulis launcher rusak.

### Catatan

- 2 test baru (penjaga statis `install.ps1`). Total 36 test.
- Dukungan Windows sudah diuji sintaksnya di CI, tetapi instalasi penuh pada
  mesin Windows nyata belum diverifikasi oleh proyek ini.

## [1.0.4] - 2026-12-07

### Diperbaiki

- **Setelah update, layar kosong lalu kembali ke menu versi lama.** Dua sebab:
  1. `update_menu()` kembali ke menu loop setelah `self_update()`, sehingga
     proses tetap memakai kode lama di memori. Sekarang `self_update()`
     mengurus jeda Enter + restart ke versi baru.
  2. `EOFError` saat stdin habis tidak ditangani, membuat proses mati tanpa
     pesan. Sekarang ditangani dan keluar dengan rapi.
- Alur update kini utuh: log unduhan terlihat → `Tekan Enter untuk memuat ulang`
  → restart → banner versi baru muncul.
- Pesan "sudah terbaru", "ditunda", dan "pilihan tidak valid" berhenti sejenak.

### Catatan

- 2 test baru (`EOFError`, `restart_self`). Total 36 test.

## [1.0.3] - 2026-12-07

### Diperbaiki

- **Setelah update, tool tetap memakai versi lama di memori.** Proses yang
  berjalan masih memakai kode lama sehingga banner menampilkan versi usang dan
  fitur baru belum aktif, meskipun file di disk sudah diganti.
- Sekarang muncul jeda `Tekan Enter untuk memuat ulang` (konsisten dengan menu
  [1], [2], [7]), lalu proses **menjalankan ulang dirinya** lewat `os.execv`
  agar versi baru langsung terpakai.
- Bila `execv` gagal, ditampilkan pesan dan perintah manual — tidak crash.

### Catatan

- 2 test baru untuk `restart_self`. Total 34 test.

## [1.0.2] - 2026-12-07

### Ditambahkan

- **Auto-clear layar.** Menu utama dibersihkan sebelum digambar ulang sehingga
  output tidak menumpuk. Nonaktif bila `OPENCODE_TOOLS_NO_CLEAR=1` atau
  `NO_COLOR=1`, dan otomatis mati saat output dialihkan ke pipe/file.
- **Menu [1] dan [2] berhenti sejenak** setelah selesai (`Tekan Enter ...`) agar
  log hasil sync sempat dibaca, konsisten dengan menu [7].
- Pesan error dan menu tidak dikenal juga berhenti sejenak.

### Catatan

- Tiga test baru untuk `clear_screen` dan `pause`. Total 32 test.
- Format `opencode.json` dan lokasi file tidak berubah.

## [1.0.1] - 2026-12-07

### Ditambahkan

- **Pembaruan mandiri (self-update)** — tidak perlu lagi membuka GitHub atau
  menjalankan ulang installer untuk mendapat versi terbaru:
  - Menu **[U] Cek & pasang update** di menu utama.
  - **Notifikasi otomatis di banner** saat versi baru tersedia
    (`Update : versi X.Y.Z tersedia! Pilih [U]`).
  - Alur interaktif: setelah versi baru ditemukan, pengguna memilih
    **[1] Update sekarang** atau **[2] Nanti saja**.
  - Flag CLI: `--update` (pasang langsung) dan `--check-update`
    (cek saja, exit code `1` bila ada versi baru — berguna untuk skrip).
- Pergantian file bersifat **atomik** (`os.replace`) dan versi lama disimpan
  sebagai `.bak`, jadi update yang gagal tidak merusak instalasi.
- Bila tidak punya izin tulis ke lokasi script, tool menampilkan perintah
  installer sebagai jalan keluar alih-alih gagal diam-diam.

### Catatan

- Cek versi di-cache 6 jam agar banner tidak memanggil jaringan terus-menerus.
- Kegagalan jaringan **tidak pernah** dianggap error; tool tetap berjalan normal.
- Lokasi file dan format config tidak berubah — pembaruan dari v1.0.0 aman.

## [1.0.0] - 2026-12-07

Rilis stabil pertama: struktur kode dirapikan, skema ditambah, dan test suite
otomatis ditambahkan. Semua fitur v0.1.2 tetap berfungsi.

### Ditambahkan

- **Test suite** (`tests/test_opencode_tools.py`) — 29 test tanpa dependensi
  eksternal, mencakup deteksi skema, round-trip config, penulisan atomik,
  parsing rentang model, masking key, mode provider, dan operasi `AGENTS.md`.
- **CI GitHub Actions** yang menguji Ubuntu + macOS pada Python 3.9–3.13,
  plus smoke test mode non-interaktif.
- **Mode `--help` dan `--version`** lewat argumen CLI.
- **Validasi input wizard:** ID provider dibatasi `A-Z a-z 0-9 . _ -`,
  URL wajib `http(s)://`, dan nama provider ganda ditolak.
- Info **Skema** (V1/V2) dan lokasi **Config** pada banner.
- Ringkasan hasil pada **Sync Semua Provider**: berapa berhasil, mana yang gagal.

### Diubah

- Kode ditata ulang per bagian (pengaturan, deteksi skema, networking,
  CRUD provider, `AGENTS.md`, UI) dengan docstring dan penamaan yang konsisten.
- Logika `parse_range` disatukan — sebelumnya diduplikasi di tiga tempat.
- Pemilihan editor menghormati `$EDITOR` / `$VISUAL` sebelum jatuh ke `nano`.
- `fetch_models` menerima respons berbentuk `{"data": [...]}`, `{"models": [...]}`,
  maupun array polos, dan tetap membuang entri tanpa `id`.
- Timeout dan mode provider kini tahan terhadap nilai korup di settings
  (mis. `timeout` bukan angka, `modes` bukan objek).

### Diperbaiki

- **Penyimpanan config kini atomik.** Sebelumnya config ditulis langsung,
  sehingga proses yang mati di tengah bisa meninggalkan `opencode.json` rusak.
  Kini ditulis ke file sementara lalu dipindahkan dengan `os.replace`.
- **Backup memakai `shutil.copy2`** sehingga izin dan metadata file asli terjaga
  (sebelumnya ditulis ulang lewat `open().write()`).
- **API key tidak lagi tampil utuh** di daftar provider maupun prompt update —
  sekarang dimaskir (`sk-a***3456`).
- `pick_p` dan `agents_edit` menangani input bukan angka tanpa melempar
  `ValueError` yang tidak tertangani.
- Menu tidak dikenal memberi pesan jelas, bukan diam saja.
- `Ctrl+C` saat input membatalkan langkah tersebut, bukan menghentikan program.
- File `AGENTS.md` yang tidak bisa ditulis (izin/hak akses) dilaporkan sebagai
  error yang rapi, bukan traceback.
- Pembacaan `.agents_paths.json` yang korup tidak lagi membuat tool crash.

### Catatan

- Konfigurasi, lokasi file, dan nama variabel tidak berubah — pengguna v0.1.2
  dapat memperbarui tanpa migrasi apa pun.
