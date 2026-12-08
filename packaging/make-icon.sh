#!/usr/bin/env bash
# Generates assets/bdk-steam-hour-farm.png (256x256) from the SVG if it does not exist yet.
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
  echo "Install librsvg2-bin (rsvg-convert), imagemagick or inkscape to generate the PNG icon." >&2
  exit 1
fi
