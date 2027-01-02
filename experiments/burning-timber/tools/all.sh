#!/usr/bin/env bash
# the face from the finished fire movie (tools/make.py, tools/ready.py), tested and filmed
set -e; cd "$(dirname "$0")/.."; R="$(cd ../.. && pwd)"; O="$R/sample-watchfaces/bip-max/Burning Timber"; rm -rf build/zeus "$O"
uv run -q --with numpy --with pillow --with scipy python tools/face.py "$O"; cd "$R"; env -u ELECTRON_RUN_AS_NODE /Volumes/Projects/Projects/dialcraft/node_modules/.bin/electron tools/face-cli.js experiments/burning-timber/build/recipe.json > experiments/burning-timber/build/recipe.log 2>&1 || true
tail -1 experiments/burning-timber/build/recipe.log | grep -o '"lint":\[[^]]*\]\|"warnings.*'; cd experiments/burning-timber
node tools/watch.mjs build/zeus > build/watch.log 2>&1 & W=$!; tools/film.sh; wait $W || { cat build/watch.log; exit 1; }; cat build/watch.log
cp build/still.png "$O/preview.png"; cp build/aod.png "$O/preview-aod.png"; cp build/timber-watch.gif "$O/preview.gif"
