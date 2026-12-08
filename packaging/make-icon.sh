#!/usr/bin/env bash
# Gera assets/bdk-steam-hour-farm.png (256x256) a partir do SVG, se ainda nao existir.
set -e
cd "$(dirname "$0")/.."
OUT=assets/bdk-steam-hour-farm.png
[ -f "$OUT" ] && exit 0
if command -v rsvg-convert >/dev/null; then
  rsvg-convert -w 256 -h 256 assets/bdk-steam-hour-farm.svg -o "$OUT"
elif command -v convert >/dev/null; then
  convert -background none -density 384 assets/bdk-steam-hour-farm.svg -resize 256x256 "$OUT"
elif command -v inkscape >/dev/null; then
  inkscape assets/bdk-steam-hour-farm.svg -w 256 -h 256 -o "$OUT"
else
  echo "Instale librsvg2-bin (rsvg-convert), imagemagick ou inkscape para gerar o icone PNG." >&2
  exit 1
fi
