#!/usr/bin/env bash
# build.sh: pictures and movies are made (pics.py, movies.py); this exports the face and its project -> build/face/zeus
set -e; cd "$(dirname "$0")/.."; R="$(cd ../.. && pwd)"; E=/Volumes/Projects/Projects/dialcraft/node_modules/.bin/electron; rm -rf build/face/zeus; uv run -q --with numpy --with pillow --with opencv-python-headless python tools/face.py "$R/sample-watchfaces/bip-max/Cat Digits" | cut -c1-120; cd "$R"
for r in recipe recipe-run; do (env -u ELECTRON_RUN_AS_NODE $E tools/face-cli.js experiments/cat-tree/build/face/$r.json > experiments/cat-tree/build/face/$r.log 2>&1 || true; grep -oE '"(ok|warnings|error)":[^,]*|running [a-z]*' experiments/cat-tree/build/face/$r.log | tr '\n' ' '; echo) & done; wait
