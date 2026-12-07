#!/usr/bin/env bash
# OpenCode Tools by NETMEDIA — installer
# Deteksi OS otomatis: Linux/LXC, WSL, macOS, Termux (Android).
set -e

REPO_RAW="${OPENCODE_TOOLS_REPO_RAW:-https://raw.githubusercontent.com/mrhan55/OpenCode-Tools/main}"

IS_TERMUX=0
[ -n "${PREFIX:-}" ] && [ -d "$PREFIX/bin" ] && [ "${PREFIX#*com.termux}" != "$PREFIX" ] && IS_TERMUX=1

OS_NAME="$(uname -s)"
[ "$IS_TERMUX" -eq 1 ] && OS_NAME="Termux (Android)"

SUDO=""
if [ "$IS_TERMUX" -eq 0 ] && [ "$(id -u)" -ne 0 ] && command -v sudo >/dev/null 2>&1; then
  SUDO="sudo"
fi

echo ""
echo "=== Installer OpenCode Tools by NETMEDIA ==="
echo "[1/4] Mendeteksi sistem: $OS_NAME ($(uname -m))"

echo "[2/4] Mengecek dependensi (python3 & ca-certificates)..."
NEED_PY=0; command -v python3 >/dev/null 2>&1 || NEED_PY=1
NEED_CA=0
if [ "$IS_TERMUX" -eq 0 ] && [ "$(uname -s)" != "Darwin" ] \
   && [ ! -f /etc/ssl/certs/ca-certificates.crt ] \
   && [ ! -f /etc/pki/tls/certs/ca-bundle.crt ]; then
  NEED_CA=1
fi

if [ "$NEED_PY" -eq 0 ] && [ "$NEED_CA" -eq 0 ]; then
  echo "      -> Semua siap ($(python3 --version 2>&1))"
else
  echo "      -> Memasang paket yang diperlukan..."
  if [ "$IS_TERMUX" -eq 1 ]; then
    pkg update -y && pkg install -y python ca-certificates
  elif [ "$(uname -s)" = "Darwin" ]; then
    if command -v brew >/dev/null 2>&1; then
      brew install python
    else
      echo "[ERR] Pasang Homebrew atau Python 3 terlebih dahulu."; exit 1
    fi
  elif command -v apt-get >/dev/null 2>&1; then
    $SUDO apt-get update && $SUDO apt-get install -y python3 ca-certificates
  elif command -v pacman >/dev/null 2>&1; then
    $SUDO pacman -Sy --noconfirm python ca-certificates
  elif command -v dnf >/dev/null 2>&1; then
    $SUDO dnf install -y python3 ca-certificates
  elif command -v apk >/dev/null 2>&1; then
    $SUDO apk add --no-cache python3 ca-certificates
  else
    echo "[ERR] Package manager tidak dikenali. Pasang python3 & ca-certificates manual."; exit 1
  fi
fi

if [ "$IS_TERMUX" -eq 1 ]; then
  TARGET="$PREFIX/bin/opencode-tools"
  echo "[3/4] Mengunduh opencode-tools.py ke $TARGET..."
  curl -4fL --progress-bar "$REPO_RAW/opencode-tools.py" -o "$TARGET"
  echo "[4/4] Mengatur izin eksekusi..."
  chmod +x "$TARGET"
else
  TARGET="/usr/local/bin/opencode-tools"
  echo "[3/4] Mengunduh opencode-tools.py ke $TARGET..."
  $SUDO mkdir -p /usr/local/bin
  $SUDO curl -4fL --progress-bar "$REPO_RAW/opencode-tools.py" -o "$TARGET"
  echo "[4/4] Mengatur izin eksekusi & symlink..."
  $SUDO chmod +x "$TARGET"
  if [ -d /usr/bin ] && { [ -w /usr/bin ] || [ -n "$SUDO" ]; }; then
    $SUDO ln -sf "$TARGET" /usr/bin/opencode-tools 2>/dev/null || true
  fi
fi

# Verifikasi hasil unduhan benar-benar bisa dijalankan
if ! "$TARGET" --version >/dev/null 2>&1; then
  echo "[ERR] Verifikasi gagal: $TARGET tidak bisa dijalankan."
  echo "      Coba jalankan manual untuk melihat pesan error."
  exit 1
fi

# Backup config pengguna sebelum pemakaian pertama
CFG_DIR="$HOME/.config/opencode"
if [ -f "$CFG_DIR/opencode.json" ] && [ ! -f "$CFG_DIR/opencode.json.pre-opencode-tools" ]; then
  cp "$CFG_DIR/opencode.json" "$CFG_DIR/opencode.json.pre-opencode-tools" 2>/dev/null || true
  echo "      -> Backup awal: $CFG_DIR/opencode.json.pre-opencode-tools"
fi

echo ""
echo "[OK] opencode-tools berhasil terpasang di $TARGET!"
echo "     Versi: $("$TARGET" --version 2>/dev/null || echo '?')"
echo "     Jalankan dengan perintah: opencode-tools"
