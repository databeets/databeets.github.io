#!/bin/sh
# Screenshots of the page in light and dark, at phone (390 px) and desktop (1440 px) widths,
# with headless Google Chrome. Headless Chrome will not make a window narrower than about
# 500 px, so the phone width is an iframe of exactly 390 px inside a wider window.
# Usage: scripts/screenshots.sh [output-dir]   (default: reports/screenshots, which git ignores)
set -eu
cd "$(dirname "$0")/.."
OUT="${1:-reports/screenshots}"
mkdir -p "$OUT"
CHROME="${CHROME:-/Applications/Google Chrome.app/Contents/MacOS/Google Chrome}"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
cat > "$TMP/phone.html" <<HTML
<!doctype html><meta charset="utf-8"><style>html,body{margin:0;background:#888}iframe{border:0;display:block;width:390px;height:5000px}</style>
<iframe src="file://$PWD/index.html"></iframe>
HTML
shot() { # name url window-width window-height scheme(0=dark,1=light) scale
  "$CHROME" --headless=new --disable-gpu --hide-scrollbars --allow-file-access-from-files \
    --user-data-dir="$TMP/profile" --blink-settings=preferredColorScheme="$5" \
    --force-device-scale-factor="$6" --window-size="$3,$4" \
    --screenshot="$PWD/$OUT/$1.png" "$2" >/dev/null 2>&1
}
shot phone-light "file://$TMP/phone.html" 600 5000 1 1
shot phone-dark "file://$TMP/phone.html" 600 5000 0 1
for n in phone-light phone-dark; do
  python3 -I -c 'import sys; from PIL import Image; p=sys.argv[1]; Image.open(p).crop((0, 0, 390, 5000)).save(p)' "$OUT/$n.png"
done
shot desktop-light "file://$PWD/index.html" 1440 3300 1 1
shot desktop-dark "file://$PWD/index.html" 1440 3300 0 1
ls "$OUT"/*.png
