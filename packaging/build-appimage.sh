#!/usr/bin/env bash
# Builds the AppImage. Needs network the first time (downloads appimagetool).
# The AppImage uses the Python 3 + tkinter of the host system.
set -e
cd "$(dirname "$0")/.."
bash packaging/make-icon.sh
APP=bdk-steam-hour-farm
VER="$(cat VERSION)"
OUT=dist; AD="build/AppDir"
rm -rf "$AD"; mkdir -p "$OUT" "$AD/usr/share/$APP"
cp src/bdk_steam_hour_farm.py "$AD/usr/share/$APP/"
cp assets/$APP.png "$AD/usr/share/$APP/"
cp assets/$APP.png "$AD/$APP.png"; cp assets/$APP.png "$AD/.DirIcon"
cp packaging/$APP.desktop "$AD/$APP.desktop"
cat > "$AD/AppRun" << 'RUN'
#!/bin/sh
HERE="$(dirname "$(readlink -f "$0")")"
if ! python3 -c "import tkinter" 2>/dev/null && [ "$#" -eq 0 ]; then
  echo "tkinter not found. Install: pacman -S tk | apt install python3-tk | dnf install python3-tkinter" >&2
  exit 1
fi
exec python3 "$HERE/usr/share/bdk-steam-hour-farm/bdk_steam_hour_farm.py" "$@"
RUN
chmod 755 "$AD/AppRun"
TOOL="${APPIMAGETOOL:-build/appimagetool}"
if ! command -v appimagetool >/dev/null 2>&1; then
  if [ ! -x "$TOOL" ]; then
    mkdir -p build
    curl -fsSL -o "$TOOL" "https://github.com/AppImage/appimagetool/releases/download/continuous/appimagetool-x86_64.AppImage"
    chmod +x "$TOOL"
  fi
else
  TOOL=appimagetool
fi
ARCH=x86_64 "$TOOL" --appimage-extract-and-run "$AD" "$OUT/BDK_Steam_Hour_Farm-$VER-x86_64.AppImage" 2>&1 || \
ARCH=x86_64 "$TOOL" "$AD" "$OUT/BDK_Steam_Hour_Farm-$VER-x86_64.AppImage"
echo "=> $OUT/BDK_Steam_Hour_Farm-$VER-x86_64.AppImage"
