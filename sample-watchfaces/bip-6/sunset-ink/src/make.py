#!/usr/bin/env python3
"""Builds recipe.json for Sunset Ink: python3 src/cut.py && python3 src/make.py, then from the repo root
env -u ELECTRON_RUN_AS_NODE node_modules/.bin/electron tools/face-cli.js sample-watchfaces/bip-6/sunset-ink/recipe.json"""
import json, base64, os, glob
HERE = os.path.dirname(os.path.abspath(__file__)); FACE = os.path.dirname(HERE)
ROOT = os.path.abspath(os.path.join(FACE, '..', '..'))
SK = os.path.expanduser('~/.claude/skills/create-amazfit-watchface/examples/animated')
KIT = open(SK + '/kit.js').read()
CFG = json.load(open(HERE + '/config.json'))
art = {os.path.basename(f)[:-4]: base64.b64encode(open(f, 'rb').read()).decode() for f in sorted(glob.glob(FACE + '/art/*.png'))}


def font(path, fam):
    return "await registerCustomFont({name:'%s',family:'%s',format:'truetype',ext:'.ttf',dataBase64:'%s'}); " % (os.path.basename(path), fam, base64.b64encode(open(path, 'rb').read()).decode())


steps = [{"script": font(FACE + '/fonts/libre-caslon-text-700.ttf', 'Libre Caslon Text') + font(FACE + '/fonts/libre-baskerville-700-i.ttf', 'Libre Baskerville Italic') + "glyphFont='Libre Caslon Text'; return 1"}]
for p in ['bg', 'weekday', 'month', 'day', 'clock', 'temp', 'battery', 'steps', 'hr']:
    steps.append({"preset": p})
for name, gl, st in CFG['styles']:
    s = {"edit": name, "glyph": gl}
    if st: s["set"] = st
    steps.append(s)
consts = ''.join('const %s = %s;\n' % (k, json.dumps(v)) for k, v in CFG['consts'].items())
place = open(HERE + '/place.js').read().replace('/*ART*/{}', json.dumps(art))
steps.append({"script": consts + KIT + "\n" + place})
rec = {"name": "Sunset Ink", "device": "bip-6", "font": "Libre Caslon Text", "language": "en-US",
       "description": "A sunset beach with the time, date and readings drawn as black and red tattoo ink.",
       "translations": {"names": {"week.short": {"en-US": ["Mon,", "Tue,", "Wed,", "Thu,", "Fri,", "Sat,", "Sun,"]}}},
       "previewScene": CFG['scene'], "steps": steps, "preview": "preview.png", "previewAod": "preview-aod.png", "save": "project", "out": "out/sunset-ink"}
json.dump(rec, open(FACE + '/recipe.json', 'w'))
print('wrote recipe.json', len(steps), 'steps')
