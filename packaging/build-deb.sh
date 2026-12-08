#!/usr/bin/env bash
set -e
cd "$(dirname "$0")/.."
bash packaging/make-icon.sh
APP=bdk-steam-hour-farm
VER="$(cat VERSION)"
OUT=dist; ROOT="build/deb/${APP}_${VER}_all"
rm -rf build/deb; mkdir -p "$OUT"
install -Dm755 src/bdk_steam_hour_farm.py "$ROOT/usr/share/$APP/bdk_steam_hour_farm.py"
install -Dm644 assets/$APP.png "$ROOT/usr/share/icons/hicolor/256x256/apps/$APP.png"
install -Dm644 assets/$APP.svg "$ROOT/usr/share/icons/hicolor/scalable/apps/$APP.svg"
install -Dm644 packaging/$APP.desktop "$ROOT/usr/share/applications/$APP.desktop"
install -Dm644 LICENSE "$ROOT/usr/share/doc/$APP/copyright"
install -d "$ROOT/usr/bin"
printf '#!/bin/sh\nexec python3 /usr/share/%s/bdk_steam_hour_farm.py "$@"\n' "$APP" > "$ROOT/usr/bin/$APP"
chmod 755 "$ROOT/usr/bin/$APP"
install -d "$ROOT/DEBIAN"
SIZE=$(du -sk "$ROOT/usr" | cut -f1)
cat > "$ROOT/DEBIAN/control" << CTRL
Package: $APP
Version: $VER
Section: games
Priority: optional
Architecture: all
Depends: python3, python3-tk
Recommends: steam-launcher | steam
Installed-Size: $SIZE
Maintainer: BDK Steam Hour Farm contributors <noreply@users.noreply.github.com>
Homepage: https://github.com/vortexESKK/bdk-steam-hour-farm
Description: Farm de horas na Steam para varios jogos ao mesmo tempo
 Reimplementacao nativa para Linux do BDK Steam Hour Farm. Abre um processo
 por AppID usando a libsteam_api.so, com interface grafica em tkinter.
CTRL
cat > "$ROOT/DEBIAN/postinst" << 'POST'
#!/bin/sh
set -e
command -v update-desktop-database >/dev/null && update-desktop-database -q || true
command -v gtk-update-icon-cache >/dev/null && gtk-update-icon-cache -q -t /usr/share/icons/hicolor || true
exit 0
POST
chmod 755 "$ROOT/DEBIAN/postinst"
find "$ROOT" -type d -exec chmod 755 {} +
dpkg-deb --root-owner-group --build "$ROOT" "$OUT/${APP}_${VER}_all.deb"
echo "=> $OUT/${APP}_${VER}_all.deb"
