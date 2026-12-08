#!/usr/bin/env bash
set -e
APP=bdk-steam-hour-farm
PREFIX="${PREFIX:-$HOME/.local}"
rm -rf "$PREFIX/share/$APP"
rm -f "$PREFIX/bin/$APP" "$PREFIX/share/applications/$APP.desktop" \
      "$PREFIX/share/icons/hicolor/256x256/apps/$APP.png" \
      "$PREFIX/share/icons/hicolor/scalable/apps/$APP.svg"
echo "Removido."
