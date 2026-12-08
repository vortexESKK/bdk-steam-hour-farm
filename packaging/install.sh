#!/usr/bin/env bash
# Instala o BDK Steam Hour Farm para o seu usuario (sem sudo).
# Para instalar no sistema todo:  PREFIX=/usr/local sudo -E ./install.sh
set -e
APP=bdk-steam-hour-farm
SRC="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
PREFIX="${PREFIX:-$HOME/.local}"

install -Dm755 "$SRC/bdk_steam_hour_farm.py" "$PREFIX/share/$APP/bdk_steam_hour_farm.py"
install -Dm644 "$SRC/$APP.png" "$PREFIX/share/icons/hicolor/256x256/apps/$APP.png"
install -Dm644 "$SRC/$APP.svg" "$PREFIX/share/icons/hicolor/scalable/apps/$APP.svg"
install -Dm644 "$SRC/$APP.png" "$PREFIX/share/$APP/$APP.png"

mkdir -p "$PREFIX/bin"
cat > "$PREFIX/bin/$APP" << WRAP
#!/bin/sh
exec python3 "$PREFIX/share/$APP/bdk_steam_hour_farm.py" "\$@"
WRAP
chmod 755 "$PREFIX/bin/$APP"

install -Dm644 "$SRC/$APP.desktop" "$PREFIX/share/applications/$APP.desktop"
sed -i "s|^Exec=.*|Exec=$PREFIX/bin/$APP|" "$PREFIX/share/applications/$APP.desktop"

command -v update-desktop-database >/dev/null && update-desktop-database "$PREFIX/share/applications" 2>/dev/null || true
command -v gtk-update-icon-cache >/dev/null && gtk-update-icon-cache -q -t "$PREFIX/share/icons/hicolor" 2>/dev/null || true

echo "Instalado em $PREFIX. Procure 'BDK Steam Hour Farm' no menu de aplicativos."
case ":$PATH:" in *":$PREFIX/bin:"*) ;; *) echo "Obs: $PREFIX/bin nao esta no seu PATH (o menu funciona mesmo assim).";; esac
