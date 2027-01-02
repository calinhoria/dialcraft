#!/usr/bin/env bash
# everything from the pictures to the tested face: all.sh
set -e; cd "$(dirname "$0")/.."; R="$(cd ../.. && pwd)"; P="uv run -q --with numpy --with pillow --with scipy python"; E=/Volumes/Projects/Projects/dialcraft/node_modules/.bin/electron
$P tools/swim.py 55; rm -rf build/zeus "$R/sample-watchfaces/bip-max/Tide Pools"; $P tools/face.py "$R/sample-watchfaces/bip-max/Tide Pools"; cd "$R"
for r in recipe recipe-run; do env -u ELECTRON_RUN_AS_NODE $E tools/face-cli.js experiments/tide-line/build/$r.json > experiments/tide-line/build/$r.log 2>&1; tail -1 experiments/tide-line/build/$r.log | grep -o '"log".*"layers\|"export".*'; done
cd experiments/tide-line; node tools/watch.mjs build/zeus; tools/film.sh
