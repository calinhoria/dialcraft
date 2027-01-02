#!/usr/bin/env bash
# build.sh <project folder>: after cells.py and pack.py; exports the face and its project -> build/cloth/zeus, and runs it once in Dialcraft
set -eo pipefail; cd "$(dirname "$0")/.."; N=cloth; R="$(cd ../.. && pwd)"; E=/Volumes/Projects/Projects/dialcraft/node_modules/.bin/electron; mkdir -p build/$N; rm -rf build/$N/zeus
uv run -q --with numpy --with scipy --with pillow --with opencv-python-headless python tools/face.py "$1" | cut -c1-260; cd "$R"; B=experiments/cloth/build/$N
for r in recipe recipe-run; do (env -u ELECTRON_RUN_AS_NODE $E tools/face-cli.js $B/$r.json > $B/$r.log 2>&1 || true; grep -oE '"(ok|warnings|error)":[^,]*|running [a-z]*' $B/$r.log | tr '\n' ' '; echo) & done; wait
