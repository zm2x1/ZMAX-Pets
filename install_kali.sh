#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "============================================"
echo "  ZMAX Pets Setup for Kali Linux / Debian"
echo "  Developed by Eyad Alaa"
echo "============================================"

if command -v apt-get >/dev/null 2>&1; then
    echo "[1/3] Installing system dependencies (Java, Python3, Qt/X11)..."
    sudo apt-get update -y
    sudo apt-get install -y \
        default-jre \
        python3 \
        python3-pip \
        python3-venv \
        libxcb-xinerama0 \
        libxcb-cursor0 \
        libxkbcommon-x11-0 \
        libnotify-bin \
        fonts-noto-core || true
fi

echo "[2/3] Installing Python dependencies (PySide6, Pillow)..."
python3 -m pip install --upgrade --break-system-packages PySide6 Pillow 2>/dev/null \
    || python3 -m pip install --upgrade PySide6 Pillow

echo "[3/3] Creating launcher permissions and desktop entry..."
chmod +x "$SCRIPT_DIR/launch_linux.sh" "$SCRIPT_DIR/build_linux.sh" "$SCRIPT_DIR/install_kali.sh"

DESKTOP_FILE="${XDG_DATA_HOME:-$HOME/.local/share}/applications/zmax-pets.desktop"
mkdir -p "$(dirname "$DESKTOP_FILE")"
cat > "$DESKTOP_FILE" <<EOF
[Desktop Entry]
Type=Application
Name=ZMAX Pets
Comment=Interactive Desktop Companions (Arabic RTL & English)
Exec=bash "$SCRIPT_DIR/launch_linux.sh"
Path=$SCRIPT_DIR
Icon=$SCRIPT_DIR/assets/zmax_logo.png
Terminal=false
Categories=Utility;Amusement;
EOF

echo ""
echo "Done! Launch ZMAX Pets using:"
echo "  ./launch_linux.sh"
echo "Or open it from your Kali Applications menu."
