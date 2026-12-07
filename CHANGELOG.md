# Changelog

Semua perubahan penting pada proyek ini didokumentasikan di file ini.
Format mengikuti [Keep a Changelog](https://keepachangelog.com/) dan
[Semantic Versioning](https://semver.org/lang/id/).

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
