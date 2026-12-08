#!/usr/bin/env bash
set -euo pipefail

APP="bdk-steam-hour-farm"
ROOT="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
PREFIX="${PREFIX:-$HOME/.local}"
export PREFIX

echo "==> Instalando $APP em $PREFIX"

# Verifica os arquivos necessários
for file in \
    "$ROOT/src/bdk_steam_hour_farm.py" \
    "$ROOT/assets/$APP.png" \
    "$ROOT/assets/$APP.svg" \
    "$ROOT/packaging/$APP.desktop" \
    "$ROOT/packaging/install.sh"; do
    if [[ ! -f "$file" ]]; then
        echo "ERRO: arquivo não encontrado: $file" >&2
        exit 1
    fi
done

# Verifica Python e Tkinter antes de instalar
if ! command -v python3 >/dev/null 2>&1; then
    echo "ERRO: Python 3 não encontrado. No Arch: sudo pacman -S python"
    exit 1
fi

if ! python3 -c 'import tkinter' 2>/dev/null; then
    echo "ERRO: Tkinter não encontrado. No Arch: sudo pacman -S tk"
    exit 1
fi

# Prepara temporariamente os arquivos no formato esperado pelo instalador
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

cp "$ROOT/src/bdk_steam_hour_farm.py" "$TMP/"
cp "$ROOT/assets/$APP.png" "$ROOT/assets/$APP.svg" "$TMP/"
cp "$ROOT/packaging/$APP.desktop" "$TMP/"
cp "$ROOT/packaging/install.sh" "$TMP/"

bash "$TMP/install.sh"

echo
echo "Instalação concluída!"
echo "Para abrir: $APP"
