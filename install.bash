#!/usr/bin/env bash
set -e

REPO_RAW="https://raw.githubusercontent.com/mrhan55/OpenCode-Tools/main"
TARGET="/usr/local/bin/opencode-tools"

if ! command -v python3 >/dev/null 2>&1; then
  echo "[*] Memasang python3..."
  apt-get update && apt-get install -y python3
fi

echo "[*] Mengunduh opencode-tools..."
curl -4fsSL "$REPO_RAW/opencode-tools.py" -o "$TARGET"
chmod +x "$TARGET"
ln -sf "$TARGET" /usr/bin/opencode-tools

echo "[OK] opencode-tools terpasang! Jalankan dengan perintah: opencode-tools"