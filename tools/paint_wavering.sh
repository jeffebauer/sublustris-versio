#!/usr/bin/env bash
# Paint wavering hunt: demo 02 ("Freeze, then paint") 100 % wet, with its controls.
# Usage: tools/paint_wavering.sh <iv_render> <src 02.wav> <out dir> [tag]
#   full      the demo's buttons: freeze 1.6-1.7, paint 15.4-20.6, release 22.5-22.6
#   none      the button never pressed
#   freeze    the freeze tap only (held to the end)
#   nopaint   freeze and release, no paint
#   chord     the demo's buttons on the chord alone (the source silent from 3.9 s: nothing to paint)
# The source comes from docs/minisite/tools/demos/build_sources.py <dir> 02 05 (branch claude/v1084-demos).
set -euo pipefail
R=$1; SRC=$2; OUT=$3; TAG=${4:-}
mkdir -p "$OUT"
SET=(--set space=HALL --set attack=NATURAL --set decay=0.75 --set tone=0.5 --set era=0.1 --set size=0.5
     --set drift=0.5 --set time=0.2 --set mix=1)
a() { echo "{\"buttons\": $1}" > "$OUT/auto_$2.json"; }
a '[[1.6, 1.7], [15.4, 20.6], [22.5, 22.6]]' full
a '[]' none
a '[[1.6, 1.7]]' freeze
a '[[1.6, 1.7], [22.5, 22.6]]' nopaint
if [ ! -f "$OUT/chord_src.wav" ]; then
  "${PY:-python3}" - "$SRC" "$OUT/chord_src.wav" <<'PY'
import sys, soundfile as sf
x, sr = sf.read(sys.argv[1], always_2d=True); x[int(3.9 * sr):] = 0; sf.write(sys.argv[2], x, sr, subtype="FLOAT")
PY
fi
for v in full none freeze nopaint; do
  "$R" "$SRC" "$OUT/${v}${TAG}.wav" "${SET[@]}" --auto "$OUT/auto_${v/none/none}.json" >/dev/null 2>&1
done
"$R" "$OUT/chord_src.wav" "$OUT/chord${TAG}.wav" "${SET[@]}" --auto "$OUT/auto_full.json" >/dev/null 2>&1
echo "rendered full none freeze nopaint chord${TAG:+ ($TAG)} into $OUT"
