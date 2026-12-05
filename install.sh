#!/usr/bin/env bash
set -e

REPO_RAW="https://raw.githubusercontent.com/mrhan55/OpenCode-Tools/main"
IS_TERMUX=0
[ -n "${PREFIX:-}" ] && [ -d "$PREFIX/bin" ] && [ "${PREFIX#*com.termux}" != "$PREFIX" ] && IS_TERMUX=1

SUDO=""
if [ "$IS_TERMUX" -eq 0 ] && [ "$(id -u)" -ne 0 ] && command -v sudo >/dev/null 2>&1; then
  SUDO="sudo"
fi

if ! command -v python3 >/dev/null 2>&1; then
  echo "[*] Memasang python3..."
  if [ "$IS_TERMUX" -eq 1 ]; then
    pkg update -y && pkg install -y python
  elif [ "$(uname -s)" = "Darwin" ]; then
    command -v brew >/dev/null 2>&1 && brew install python || { echo "[ERR] Pasang Homebrew atau Python 3 terlebih dahulu."; exit 1; }
  elif command -v apt-get >/dev/null 2>&1; then
    $SUDO apt-get update && $SUDO apt-get install -y python3
  elif command -v pacman >/dev/null 2>&1; then
    $SUDO pacman -Sy --noconfirm python
  elif command -v dnf >/dev/null 2>&1; then
    $SUDO dnf install -y python3
  elif command -v apk >/dev/null 2>&1; then
    $SUDO apk add --no-cache python3
  else
    echo "[ERR] Package manager tidak dikenali. Pasang python3 secara manual."
    exit 1
  fi
fi

if [ "$IS_TERMUX" -eq 1 ]; then
  TARGET="$PREFIX/bin/opencode-tools"
  curl -4fsSL "$REPO_RAW/opencode-tools.py" -o "$TARGET"
  chmod +x "$TARGET"
else
  TARGET="/usr/local/bin/opencode-tools"
  $SUDO mkdir -p /usr/local/bin
  $SUDO curl -4fsSL "$REPO_RAW/opencode-tools.py" -o "$TARGET"
  $SUDO chmod +x "$TARGET"
  if [ -d /usr/bin ] && [ -w /usr/bin -o -n "$SUDO" ]; then
    $SUDO ln -sf "$TARGET" /usr/bin/opencode-tools 2>/dev/null || true
  fi
fi

echo "[OK] opencode-tools terpasang! Jalankan dengan perintah: opencode-tools"
