#!/usr/bin/env bash
# HTML 로 그린 썸네일을 PNG 로 찍는다. 기본은 CSS 1200×600 을 배율 2로 찍어 2400×1200.
# 벨로그는 썸네일을 줄여서 보여 주니 원본은 크게 만든다.
#
#   thumb.sh 썸네일.html 결과.png               # 2400×1200
#   thumb.sh 썸네일.html 결과.png 1600 800 1    # 가로 세로(CSS px) 배율 직접
#
# 크롬 · 크로미움 · 엣지 중 하나가 필요하다. 다른 곳에 있으면 CHROME=경로 로 준다.
# HTML 이 그림 파일(로고 SVG 등)을 상대 경로로 쓰면 그 파일을 HTML 옆에 둔다.
set -euo pipefail
[ $# -ge 2 ] || { sed -n '2,9p' "$0" >&2; exit 2; }
src="$1"; out="$2"; w="${3:-1200}"; h="${4:-600}"; scale="${5:-2}"

chrome="${CHROME:-}"
if [ -z "$chrome" ]; then
  for c in "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" \
           "/Applications/Chromium.app/Contents/MacOS/Chromium" \
           "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge" \
           google-chrome google-chrome-stable chromium chromium-browser microsoft-edge; do
    if [ -x "$c" ]; then chrome="$c"; break; fi
    if command -v "$c" >/dev/null 2>&1; then chrome="$(command -v "$c")"; break; fi
  done
fi
[ -n "$chrome" ] || { echo "크롬을 못 찾았다. CHROME=경로 로 준다" >&2; exit 1; }

abs="$(cd "$(dirname "$src")" && pwd)/$(basename "$src")"
case "$out" in /*) ;; *) out="$(pwd)/$out" ;; esac
prof="$(mktemp -d "${TMPDIR:-/tmp}/velog-thumb.XXXXXX")"
trap 'rm -rf "$prof"' EXIT
"$chrome" --headless=new --disable-gpu --hide-scrollbars --user-data-dir="$prof" \
  --window-size="$w,$h" --force-device-scale-factor="$scale" --screenshot="$out" "file://$abs" >/dev/null 2>&1 || true
[ -s "$out" ] || { echo "찍지 못했다: $out" >&2; exit 1; }
python3 - "$out" <<'PY'
import struct, sys
with open(sys.argv[1], 'rb') as f:
    head = f.read(24)
w, h = struct.unpack('>II', head[16:24])
print(f'{sys.argv[1]}  {w}×{h}')
PY
