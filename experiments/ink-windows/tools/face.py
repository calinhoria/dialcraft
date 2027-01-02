"""recipe.json of the face: paper, digits, date, layers, code. face.py <folder of the project>"""
import sys, os, io, json, base64; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import numpy as np
from PIL import Image, ImageDraw, ImageFont; from scipy.ndimage import gaussian_filter as G; import paper, ink; from paper import CW, CH, XS, YS
images = []; L = []
def pic(name, a): im = a if isinstance(a, Image.Image) else Image.fromarray((np.clip(a, 0, 1) * 255).round().astype('uint8')); b = io.BytesIO(); im.save(b, 'PNG'); images.append(dict(name=name, width=im.width, height=im.height, url='data:image/png;base64,' + base64.b64encode(b.getvalue()).decode())); return name
def lay(kind, name, group=None, **p): L.append(dict(kind=kind, group=group, patch=dict(name=name, **p)))
big, aod, hub = [], [], np.load('build/hub.npy')
for d in '0123456789':
    rgb, a = paper.sheet(d + d + d + d, date=False); c = np.s_[YS[0]:YS[0] + CH, XS[0]:XS[0] + CW]; big.append(pic(f'paper_{d}.png', np.dstack([rgb[c], a[c]])))
    m = paper.mask(d); band = np.clip(m - np.clip((G(m, 3.2) - .80) / .17, 0, 1), 0, 1)[..., None]; k = int(d); y, x = (k * 53) % (462 - CH), (k * 71) % (352 - CW); h = hub[y:y + CH, x:x + CW]; h = np.where(h.max(-1, keepdims=True) < .3, ink.BLUE, h); aod.append(pic(f'aod_{d}.png', h * band * .8)) # always-on: a coloured line along the edge
bare, a = paper.sheet('', date=False)
for x in XS:
    for y in YS: bare[y:y + CH, x:x + CW] = ink.NAVY
F = ImageFont.truetype(paper.FONTS + 'Montserrat-Bold.ttf', 30); SPACE, GAP = 3, 12; INK = (26, 28, 82)
def word(s, w=None, side='c', col=INK):
    x = [0]; [x.append(x[-1] + F.getlength(c) + SPACE) for c in s]; n = x[-1] - SPACE; w = w or round(n) + 2; im = Image.new('RGBA', (w, 30), col + (0,)); d = ImageDraw.Draw(im); o = dict(r=w - n - 1, l=1, c=(w - n) / 2)[side]; [d.text((o + a, 26), c, col + (255,), font=F, anchor='ls') for c, a in zip(s, x)]; return im, n
D, M = ['MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT', 'SUN'], 'JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC'.split(); wd, wm = [[word(s)[1] for s in v] for v in (D, M)]; WW, WM, DW = round(max(wd)) + 3, round(max(wm)) + 3, round(max(F.getlength(c) for c in '0123456789')) + SPACE
row = np.mean(wd) + np.mean(wm) + 2 * DW + 2 * GAP; x = round(216 - row / 2 + np.mean(wd) + GAP); y = 242
def dates(tag, col): return [[pic(f'{tag}week_{i}.png', word(s, WW, 'r', col)[0]) for i, s in enumerate(D)], [pic(f'{tag}day_{i}.png', word(str(i), DW, 'c', col)[0]) for i in range(10)], [pic(f'{tag}month_{i:02}.png', word(s, WM, 'l', col)[0]) for i, s in enumerate(M)]]
lay('LOOP', 'Ink movie (played by the code)', 'gInk', loop='ink.loop', src='', x=0, y=0, w=432, h=514, show='aod')
lay('IMG', 'Paper', 'gClock', src=pic('paper.png', bare), x=0, y=0, w=432, h=514, show='normal')
from replay import replay # only for the preview in Dialcraft, which cannot read the movie file: never exported
film = [replay('assets/ink.loop', str(i), lambda t: t >= ink.IN and True) for i in range(4)]; frames = []
for t in range(len(film[0])): f = np.zeros((462, 352, 4), 'uint8'); [f.__setitem__(np.s_[YS[i // 2] - 26:YS[i // 2] - 26 + CH, XS[i % 2] - 40:XS[i % 2] - 40 + CW], film[i][t]) for i in range(4)]; frames.append(pic(f'preview_ink_{t}__src.png', Image.fromarray(f).quantize(64)))
lay('IMG_ANIM', 'Ink (preview only)', 'gInk', handle='inkPreview', frames=frames, fps=16, repeat=0, x=40, y=26, previewOnly=True, show='normal')
for i in range(4): lay('CANVAS', f'Ink {i + 1}', 'gInk', handle=f'ink{i}', x=XS[i % 2], y=YS[i // 2], w=CW, h=CH, show='normal')
for tag, pics, show in ((' AOD', aod, 'aod'), ('', big, 'normal')):
    for n, part, y0 in (('Hour', 'hour', YS[0]), ('Minute', 'minute', YS[1])): lay('IMG_TIME', n + tag, 'gAod' if tag else 'gClock', part=part, images=pics, zero=1, space=0, x=XS[0], y=y0, show=show, **({} if tag else dict(handle=part)))
for tag, (w, d, m), show in ((' AOD', dates('aod_', (92, 90, 110)), 'aod'), ('', dates('', INK), 'normal')):
    g = 'gDateAod' if tag else 'gDate'; lay('IMG_WEEK', 'Weekday' + tag, g, images=w, x=x - GAP - WW, y=y, show=show); lay('IMG_DATE', 'Day' + tag, g, part='day', images=d, zero=1, space=0, x=x, y=y, show=show); lay('IMG_DATE', 'Month' + tag, g, part='month', isCharacter=True, images=m, x=x + 2 * DW + GAP, y=y, show=show)
P = {k: {k + '_startX': XS[0], k + '_startY': y0, k + '_zero': 1, k + '_space': 0, k + '_array': ['images/' + n for n in big], k + '_follow': 0} for k, y0 in zip(('hour', 'minute'), YS)}
face = dict(images=images, layers=L, groups=dict(gClock='Paper', gInk='Ink', gDate='Date', gAod='Clock AOD', gDateAod='Date AOD'), loop=base64.b64encode(open('assets/ink.loop', 'rb').read()).decode(),
    userImports=open('lib/face-imports.js').read() + '\n' + open('../burning-timber/lib/digits.js').read().replace('export function', 'function'), userCode=open('lib/face-code.js').read().replace('__PAPER__', json.dumps(P)))
build = '''const FACE = __FACE__; registerLoop('ink.loop', FACE.loop); for (const im of FACE.images) project.images.push(im);
for (const l of FACE.layers) { const e = newElement(l.kind, l.patch); e.id = 'el_' + l.patch.name.toLowerCase().replace(/[^a-z0-9]+/g, '_'); e.group = l.group; project.elements.push(e) }
project.groups = Object.assign(project.groups || {}, FACE.groups); project.userImports = FACE.userImports; project.userCode = FACE.userCode; await loadAllImages(); return project.elements.map((e) => e.name + ':' + e.kind).join(', ')'''
out = os.path.abspath(sys.argv[1]); os.makedirs(out, exist_ok=True)
json.dump(dict(name='Ink Windows', device='bip-max', language='en-US', description='The time is cut out of thick paper, and marbled ink flows behind it.', steps=[{'preset': 'bg'}, {'edit': 'Background', 'set': {'color': '#000000', 'show': 'both'}}, {'script': build.replace('__FACE__', json.dumps(face))}],
    preview=os.path.abspath('build/still.png'), previewAod=out + '/preview-aod.png', save=out, out=os.path.abspath('build/zeus'), build=True), open('build/recipe.json', 'w')); print('date row from', round(x - GAP - np.mean(wd)), 'to', round(x + 2 * DW + GAP + np.mean(wm)), 'pictures', len(images))
