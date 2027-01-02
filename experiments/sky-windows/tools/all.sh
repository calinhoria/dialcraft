#!/usr/bin/env bash
# everything from the footage to the tested face: all.sh [rectangles]
set -e; cd "$(dirname "$0")/.."; R="$(cd ../.. && pwd)"; P="uv run -q --with numpy --with pillow --with scipy python"; E=/Volumes/Projects/Projects/dialcraft/node_modules/.bin/electron; O="$R/sample-watchfaces/bip-max/Sky Windows"
$P tools/clouds.py ${1:-70}; $P tools/moods.py > build/moods.txt; rm -rf build/zeus "$O"; $P tools/face.py "$O"; cd "$R"
for r in recipe recipe-run; do env -u ELECTRON_RUN_AS_NODE $E tools/face-cli.js experiments/sky-windows/build/$r.json > experiments/sky-windows/build/$r.log 2>&1 || true; tail -1 experiments/sky-windows/build/$r.log | cut -c1-2500; done
cd experiments/sky-windows; node tools/watch.mjs build/zeus; tools/film.sh
ffmpeg -v error -y -i build/film.png -vf crop=432:514:864:0 -frames:v 1 "$O/preview.png"; cp build/aod.png "$O/preview-aod.png"; cp build/sky-watch.gif "$O/preview.gif"
