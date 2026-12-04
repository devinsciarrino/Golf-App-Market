#!/bin/sh
# Render the LinkedIn cover (1920x1080) with headless Chrome: sh src/cover/render.sh
cd "$(dirname "$0")/../.."
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --disable-gpu --hide-scrollbars \
  --force-device-scale-factor=1 --window-size=1920,1080 \
  --screenshot="$PWD/figures/cover.png" "file://$PWD/src/cover/cover.html" 2>/dev/null
echo "figures/cover.png"
