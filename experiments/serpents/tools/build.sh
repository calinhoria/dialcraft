#!/usr/bin/env bash
# build.sh <project folder>: after pack.py; exports the face and its project -> build/face/zeus, and runs it once in Dialcraft
set -eo pipefail; cd "$(dirname "$0")/.."; R="$(cd ../.. && pwd)"; E=/Volumes/Projects/Projects/dialcraft/node_modules/.bin/electron; mkdir -p build/face; rm -rf build/face/zeus
tools/py tools/face.py "$1" | cut -c1-260; cd "$R"; B=experiments/serpents/build/face
for r in recipe recipe-run; do (env -u ELECTRON_RUN_AS_NODE $E tools/face-cli.js $B/$r.json > $B/$r.log 2>&1 || true; echo "$r: $(grep -oE '"(ok|warnings|error|syntax)":[^,]*|running [a-z]*' $B/$r.log | tr '\n' ' ')") & done; wait
