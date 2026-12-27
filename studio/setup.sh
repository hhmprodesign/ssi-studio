#!/usr/bin/env bash
# One-time setup for the studio (any machine / new chat). Downloads free data into studio/.cache.
set -euo pipefail
cd "$(dirname "$0")"
C=.cache; mkdir -p $C/fonts $C/naturalearth $C/kokoro
PIP="pip install -q"; python3 -c "import sys; sys.exit(0 if sys.prefix==sys.base_prefix else 1)" && PIP="$PIP --break-system-packages" || true
$PIP numpy pillow shapely pyproj pyshp soundfile kokoro-onnx basemap-data scipy opencv-python-headless
R=https://raw.githubusercontent.com
get() { [ -s "$2" ] || curl -sSfL --retry 8 --retry-all-errors --retry-delay 6 -o "$2" "$1"; }
# fonts (SIL Open Font License)
get "$R/google/fonts/main/ofl/montserrat/Montserrat%5Bwght%5D.ttf" $C/fonts/Montserrat.ttf
get "$R/google/fonts/main/ofl/cinzel/Cinzel%5Bwght%5D.ttf" $C/fonts/Cinzel.ttf
# Natural Earth (public domain) — "_ind" = India's official point of view for borders
NE=$R/nvkelso/natural-earth-vector/master
for f in 10m_cultural/ne_10m_admin_0_countries_ind 10m_cultural/ne_10m_admin_1_states_provinces 10m_physical/ne_10m_rivers_lake_centerlines 10m_physical/ne_10m_lakes; do
  for e in shp shx dbf prj; do get "$NE/$f.$e" "$C/naturalearth/$(basename $f).$e"; done
done
# Kokoro voice (free, offline)
# (skipped with STUDIO_NO_KOKORO=1 — the render workflow only needs Parler clips)
if [ -z "${STUDIO_NO_KOKORO:-}" ]; then
  K=https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0
  get $K/kokoro-v1.0.onnx $C/kokoro/kokoro-v1.0.onnx
  get $K/voices-v1.0.bin $C/kokoro/voices-v1.0.bin
fi
command -v ffmpeg >/dev/null || echo "WARNING: install ffmpeg"
echo "studio setup done"
