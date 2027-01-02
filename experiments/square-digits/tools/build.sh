#!/usr/bin/env bash
# build.sh energy|beer|cells|smoke <project folder>: the movie is made (pack.py); this exports the face and its project -> build/<name>/zeus, and runs it once in Dialcraft
set -e; cd "$(dirname "$0")/.."; N=$1; R="$(cd ../.. && pwd)"; E=/Volumes/Projects/Projects/dialcraft/node_modules/.bin/electron; mkdir -p build/$N; rm -rf build/$N/zeus
uv run -q --with numpy --with scipy --with pillow --with opencv-python-headless python tools/face.py $N "$2" | cut -c1-260; cd "$R"; B=experiments/square-digits/build/$N
for r in recipe recipe-run; do (env -u ELECTRON_RUN_AS_NODE $E tools/face-cli.js $B/$r.json > $B/$r.log 2>&1 || true; grep -oE '"(ok|warnings|error)":[^,]*|running [a-z]*' $B/$r.log | tr '\n' ' '; echo) & done; wait
