#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "Building ZMAX Pets Engine (Windows & Linux)..."
rm -rf classes ZMAX.jar
mkdir -p classes

mapfile -t JAVA_FILES < <(find src src_generic src_win -name "*.java" | sort)
if [ "${#JAVA_FILES[@]}" -eq 0 ]; then
    echo "Error: No Java source files found." >&2
    exit 1
fi

javac -encoding UTF-8 -cp "lib/*" -d classes "${JAVA_FILES[@]}"
jar cfm ZMAX.jar MANIFEST.MF -C classes .

echo "Build successful! Created ZMAX.jar"
