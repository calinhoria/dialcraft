#!/usr/bin/env bash
# everything from the approved picture to the tested face, and the project of it in the folder of this checkout
set -e; cd "$(dirname "$0")/.."; R="$(cd ../.. && pwd)"; P="uv run -q --with numpy --with pillow --with scipy python"; E=/Volumes/Projects/Projects/dialcraft/node_modules/.bin/electron; O="$R/sample-watchfaces/bip-max/Dark Forest"; mkdir -p build
[ "$1" = face ] || { $P tools/scene.py; $P tools/events.py > build/events.log; head -5 build/events.log; }
rm -rf build/zeus "$O"; $P tools/face.py "$O"; cd "$R"; L=experiments/dark-forest/build
for r in run plain; do env -u ELECTRON_RUN_AS_NODE $E tools/face-cli.js $L/recipe-$r.json > $L/recipe-$r.log 2>&1 & done
env -u ELECTRON_RUN_AS_NODE $E tools/face-cli.js $L/recipe.json > $L/recipe.log 2>&1 || true; wait
tail -1 $L/recipe.log | grep -o '"lint":\[[^]]*\]\|"warnings.*'; grep -ho 'running [^"]*ms' $L/recipe-run.log $L/recipe-plain.log | sort -u
cd experiments/dark-forest; node tools/watch.mjs build/zeus > build/watch.log 2>&1 & W=$!; tools/film.sh; wait $W || { cat build/watch.log; exit 1; }; cat build/watch.log
cp build/still.png "$O/preview.png"; cp build/aod.png "$O/preview-aod.png"; cp build/dark-watch.gif "$O/preview.gif"
