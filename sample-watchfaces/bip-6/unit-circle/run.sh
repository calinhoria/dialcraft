#!/bin/bash
# ./run.sh            build the face (needs tab.json: run ./run.sh measure once, or after changing a font or size)
export PATH=$HOME/.nvm/versions/node/v22.23.1/bin:$PATH
cd "$(dirname "$0")" || exit 1
if [ "$1" = measure ]; then MEASURE=1 node gen.js && (cd ../../.. && env -u ELECTRON_RUN_AS_NODE node_modules/.bin/electron tools/face-cli.js sample-watchfaces/bip-6/unit-circle/recipe.json >/dev/null)
  python3 -c "
import json,glob
p=json.load(open(glob.glob('project/*.wfproj.json')[0]));d=p['description'];assert d.startswith('TAB:'),d[:50]
open('tab.json','w').write(d[4:]);print('tab.json written')"
else node gen.js >/dev/null && cd ../../.. && env -u ELECTRON_RUN_AS_NODE node_modules/.bin/electron tools/face-cli.js sample-watchfaces/bip-6/unit-circle/recipe.json | tail -1 | python3 -c "
import json,sys;d=json.load(sys.stdin);print('ok',d['ok']);print([l for l in d['log'] if 'fail' in l]);print(d['log'][-1][:60]);print('\n'.join(d['lint']));print(d['export'])"; fi
