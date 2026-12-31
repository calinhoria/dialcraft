#!/bin/bash
# rebuilds everything: ./run.sh   (PY = a python3 with numpy + pillow)
set -e
H=$(cd "$(dirname "$0")" && pwd); ROOT=$H; while [ ! -f "$ROOT/tools/face-cli.js" ]; do ROOT=$(dirname "$ROOT"); done; PY=${PY:-python3}
EL=$ROOT/node_modules/.bin/electron; [ -x "$EL" ] || EL=$ROOT/../../../node_modules/.bin/electron
"$PY" "$H/art.py"
cli() { (cd "$ROOT" && env -u ELECTRON_RUN_AS_NODE "$EL" tools/face-cli.js "$1" 2>&1 | tail -1 | "$PY" -c "import sys,json;r=json.loads(sys.stdin.read());print('ok' if r['ok'] else 'FAILED',r.get('error') or '');print(json.dumps(r.get('log'))[:900]);print('lint',json.dumps(r.get('lint'),indent=1));print(json.dumps(r.get('export'))[:900])"); }
cli "$H/recipe.json" > "$H/.a.log" &
(for l in inverted night night-inverted; do echo "$l: $(cli "$H/recipe-$l.json" | head -1)"; done) > "$H/.b.log" & wait
cat "$H/.a.log" "$H/.b.log"; rm -f "$H/.a.log" "$H/.b.log"
