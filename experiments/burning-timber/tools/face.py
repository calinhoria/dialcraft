"""recipe.json of the face: digit pictures, date pictures, layers, code. face.py <folder of the project>"""
import sys, os, io, json, base64; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import numpy as np
from PIL import Image, ImageDraw, ImageFont; from plates import plates
TEST = len(sys.argv) > 2; images = []; L = [] # a second argument: the measuring version
def pic(name, im): b = io.BytesIO(); im.save(b, 'PNG'); images.append(dict(name=name, width=im.width, height=im.height, url='data:image/png;base64,' + base64.b64encode(b.getvalue()).decode())); return name
def lay(kind, name, group=None, **p): L.append(dict(kind=kind, group=group, patch=dict(name=name, **p)))
big = [pic(f'timber_{i}.png', Image.fromarray((p * 255).round().astype('uint8'))) for i, p in enumerate(plates())]
def embers(p): hot = np.clip((p[..., 0] - p[..., 2] - .42) / .25, 0, 1)[..., None]; return np.clip(p * hot * .8, 0, 1) # always-on: only what glows, the wood is black
aod = [pic(f'aod_{i}.png', Image.fromarray((embers(p) * 255).round().astype('uint8'))) for i, p in enumerate(plates())]
F = ImageFont.truetype('../../assets/fonts/Montserrat-Bold.ttf', 34); INK = (222, 112, 38); GAP, SPACE = 13, 3; asc = F.getbbox('H', anchor='ls')
def word(s, w, right): # letters spaced by hand, one line for all
    x = [0]; [x.append(x[-1] + F.getlength(c) + SPACE) for c in s]; ink = x[-1] - SPACE; im = Image.new('RGBA', (w, 34)); d = ImageDraw.Draw(im); o = w - ink if right else (w - ink) / 2
    for c, a in zip(s, x): d.text((o + a, 29), c, INK + (255,), font=F, anchor='ls')
    return im, ink
days = ['MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT', 'SUN']; ink = [word(s, 120, True)[1] for s in days]; WW = int(max(ink)) + 4; DW = int(max(F.getlength(c) for c in '0123456789')) + 2
week = [pic(f'week_{i}.png', word(s, WW, True)[0]) for i, s in enumerate(days)]; day = [pic(f'day_{i}.png', word(str(i), DW, False)[0]) for i in range(10)]
dim = lambda im: Image.fromarray((np.asarray(im) * np.array([.5, .5, .5, 1])).astype('uint8')); aweek = [pic(f'aod_week_{i}.png', dim(word(s, WW, True)[0])) for i, s in enumerate(days)]; aday = [pic(f'aod_day_{i}.png', dim(word(str(i), DW, False)[0])) for i in range(10)]
row = np.mean(ink) + GAP + 2 * DW; x = round(216 + row / 2 - 2 * DW); y = 447
lay('LOOP', 'Fire movie (played by the code)', 'gFire', loop='timber-fire.loop', src='', x=0, y=0, w=432, h=514, show='aod')
for tag, pics, show in ((' AOD', aod, 'aod'), ('', big, 'normal')):
    for n, part, y0 in (('Minute', 'minute', 226), ('Hour', 'hour', 12)): lay('IMG_TIME', n + tag, 'gAod' if tag else 'gClock', part=part, images=pics, zero=1, space=0, x=36, y=y0, show=show)
for tag, w, dd, show in ((' AOD', aweek, aday, 'aod'), ('', week, day, 'normal')): lay('IMG_WEEK', 'Weekday' + tag, 'gDateAod' if tag else 'gDate', images=w, x=x - GAP - WW, y=y, show=show); lay('IMG_DATE', 'Day' + tag, 'gDateAod' if tag else 'gDate', part='day', images=dd, zero=1, space=0, x=x, y=y, show=show)
if TEST:
    L[0]['patch']['loop'] = 'timber-fire60.loop'
    for f in ('ready60', 'ready90'): lay('LOOP', f, 'gFire', loop=f + '.loop', src='', x=0, y=0, w=432, h=514, show='aod')
    for i in range(4): lay('CANVAS', f'Digit {i}', 'gFire', handle=f'c{i}', x=36 + i % 2 * 180, y=12 + i // 2 * 214, w=180, h=214, show='normal')
    for l in L: l['patch'].update({'Hour': dict(handle='hour'), 'Minute': dict(handle='minute')}.get(l['patch']['name'], {}))
    for i in range(12): pic(f'flame_{i}.png', Image.open(f'build/flame_{i}.png'))
else:
  for i in range(4): lay('CANVAS', f'Flames {i + 1}', 'gFire', handle=f'fire{i}', x=36 + i % 2 * 180, y=12 + i // 2 * 214, w=180, h=214, show='normal')
if not TEST:
    sys.path.insert(0, '../ink-windows/tools'); from replay import replay # flames for the preview in Dialcraft, which cannot read the movie file: never exported
    fl = [pic(f'preview_fire_{d}__src.png', Image.fromarray(replay('assets/ready82.loop', str(d), lambda t: t == 30)[0])) for d in range(10)]
    for n, part, y0 in (('Minute', 'minute', 226), ('Hour', 'hour', 12)): lay('IMG_TIME', f'{n} flames (preview only)', 'gFire', handle=part + 'Preview', part=part, images=fl, zero=1, space=0, x=36, y=y0, previewOnly=True, show='normal')
face = dict(images=images, layers=L, light={f + '.loop': base64.b64encode(open(f'assets/{f}.loop', 'rb').read()).decode() for f in ('timber-fire60', 'ready60', 'ready90')} if TEST else {}, groups=dict(gClock='Clock', gAod='Clock AOD', gDate='Date', gDateAod='Date AOD', gFire='Fire'), loop=base64.b64encode(open('assets/ready82.loop', 'rb').read()).decode(),
    userImports=open('lib/face-imports.js').read() + '\n' + open('lib/digits.js').read().replace('export function', 'function'), userCode=open('lib/face-code-test.js' if TEST else 'lib/face-code.js').read())
build = '''const FACE = __FACE__; registerLoop('timber-fire.loop', FACE.loop); for (const f in FACE.light) registerLoop(f, FACE.light[f]); for (const im of FACE.images) project.images.push(im);
for (const l of FACE.layers) { const e = newElement(l.kind, l.patch); e.id = 'el_' + l.patch.name.toLowerCase().replace(/[^a-z0-9]+/g, '_'); e.group = l.group; project.elements.push(e) }
project.groups = Object.assign(project.groups || {}, FACE.groups); project.userImports = FACE.userImports; project.userCode = FACE.userCode; await loadAllImages(); return project.elements.map((e) => e.name + ':' + e.kind).join(', ')'''
scene = dict(clock=dict(h=10, m=9, s=0)); out = os.path.abspath(sys.argv[1])
json.dump(dict(name='Timber Test' if TEST else 'Burning Timber', device='bip-max', language='en-US', description='The digits are blocks of charred timber, and they are on fire.', steps=[{'preset': 'bg'}, {'edit': 'Background', 'set': {'color': '#000000', 'show': 'both'}}, {'script': build.replace('__FACE__', json.dumps(face))}],
    preview=os.path.abspath('build/still.png'), previewAod=out + '/preview-aod.png', save=out, out=os.path.abspath('build/zeus-test' if TEST else 'build/zeus'), build=True), open('build/recipe.json', 'w'))
print('date row', [round(v) for v in ink], x, y, 'pictures', len(images))
