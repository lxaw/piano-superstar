#!/usr/bin/env bash
# ─────────────────────────────────────────────────────────────────────────────
# build.sh  –  build Piano Superstar.app and zip it for distribution
#
# Requirements:
#   pip install pygame Pillow pyinstaller
#
# Usage:
#   chmod +x build.sh
#   ./build.sh
#
# Output:
#   dist/Piano Superstar.app      <- macOS app bundle
#   PianoSuperstar-macOS.zip      <- ready to upload as a GitHub Release
# ─────────────────────────────────────────────────────────────────────────────
set -e
cd "$(dirname "$0")"

# ── sanity checks ─────────────────────────────────────────────────────────────
if [ ! -d "../piano/assets/chords" ]; then
    echo "ERROR: ../piano/assets/chords not found."
    echo "Run the asset-generation scripts in the piano/ directory first."
    exit 1
fi

if ! command -v pyinstaller &>/dev/null; then
    echo "ERROR: pyinstaller not found. Run: pip install pyinstaller"
    exit 1
fi

# ── build ─────────────────────────────────────────────────────────────────────
echo "==> Cleaning previous build..."
rm -rf build dist

echo "==> Building Piano Superstar.app ..."
pyinstaller piano_superstar.spec --clean --noconfirm

# ── zip for distribution ──────────────────────────────────────────────────────
echo "==> Creating distributable zip..."
cd dist
zip -r --symlinks "../PianoSuperstar-macOS.zip" "Piano Superstar.app"
cd ..

echo ""
echo "✓  Build complete!"
echo ""
echo "   App bundle : dist/Piano Superstar.app"
echo "   Zip file   : PianoSuperstar-macOS.zip  (upload this to a GitHub Release)"
echo ""
echo "To create a GitHub Release:"
echo "  1. git tag v1.0.0 && git push origin v1.0.0"
echo "  2. Go to https://github.com/lxaw/piano-superstar/releases/new"
echo "  3. Choose the tag, add release notes, upload PianoSuperstar-macOS.zip"
