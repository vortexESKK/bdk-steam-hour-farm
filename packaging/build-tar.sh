#!/usr/bin/env bash
set -e
cd "$(dirname "$0")/.."
bash packaging/make-icon.sh
APP=bdk-steam-hour-farm
VER="$(cat VERSION)"
OUT=dist; D="build/tar/$APP-$VER"
rm -rf "build/tar"; mkdir -p "$D" "$OUT"
cp src/bdk_steam_hour_farm.py "$D/"
cp assets/$APP.png assets/$APP.svg packaging/$APP.desktop "$D/"
cp packaging/install.sh packaging/uninstall.sh LICENSE README.md "$D/"
chmod 755 "$D"/*.sh "$D/bdk_steam_hour_farm.py"
tar --owner=0 --group=0 -czf "$OUT/$APP-$VER.tar.gz" -C build/tar "$APP-$VER"
echo "=> $OUT/$APP-$VER.tar.gz"
