#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# Prefer X11 backend on Wayland/Kali sessions for transparent overlay windows
if [ -z "${QT_QPA_PLATFORM:-}" ] && [ -n "${DISPLAY:-}" ]; then
    export QT_QPA_PLATFORM=xcb
fi

if [ -x "$SCRIPT_DIR/ZMAX_Pets" ]; then
    exec "$SCRIPT_DIR/ZMAX_Pets" "$@"
fi

if command -v python3 >/dev/null 2>&1; then
    exec python3 "$SCRIPT_DIR/zmax_pets_app.py" "$@"
fi

echo "Error: python3 not found. Please run ./install_kali.sh first." >&2
exit 1
