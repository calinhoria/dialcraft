#!/bin/bash
export PATH=$HOME/.nvm/versions/node/v22.23.1/bin:$PATH
cd "$(dirname "$0")" || exit 1
node gen.js >/dev/null && cd ../../.. && env -u ELECTRON_RUN_AS_NODE node_modules/.bin/electron tools/face-cli.js sample-watchfaces/bip-6/rose-curve/recipe.json | tail -1 | python3 -c "
import json,sys;d=json.load(sys.stdin);print('ok',d['ok']);print([l for l in d['log'] if 'fail' in l]);print(d['log'][-1][:120]);print('\n'.join(d['lint']));print(d['export'])"
