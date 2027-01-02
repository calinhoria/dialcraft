"""face.py energy|beer|cells <folder of the project> -> build/<name>/recipe.json: backgrounds, plain digits, date, always-on, layers, code"""
import sys, os, io, json, base64; os.environ.update({'WIDE': '1'} if sys.argv[1] == 'sun' else {}); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); name = sys.argv[1]; import numpy as np, struct
from PIL import Image, ImageDraw, ImageFont; from scipy.ndimage import binary_erosion, gaussian_filter as G; from digits import *; import importlib, pack; M = pack.M; import hues
TITLE, MOVIE, ABOUT = dict(energy=('Flowing Energy', 'energy', 'Streams of energy race through the digits, every time in another colour of radiation.'), beer=('Beer Digits', 'beer', 'The digits are glasses: the beer rises, the foam runs over and the bubbles go on.'), cells=('Living Cells', 'cells', 'Cells grow and divide until they fill the digits, every time in another colour.'), smoke=('Colour Smoke', 'smoke', 'Two colours of smoke pour into the digits, curl and mix, every time in another pair of colours.'), sun=('Sun Surface', 'sun', 'The digits are cut out of the boiling Sun; at every waking plasma erupts from one of them.'))[name]
images = []; L = []; X, Y = (44 - X0, 228 - X0) * 2, (38 - Y0,) * 2 + (258 - Y0,) * 2; D = np.s_[Y0:Y0 + DH, X0:X0 + DW]; OX, OY, PW, PH = (0, 0, CW, CH) if name == 'sun' else (X0, Y0, DW, DH); E = np.s_[OY:OY + PH, OX:OX + PW] # E: the plain digit, the sun's has its glow around it
def pic(n, a, colours=0):
    im = a if isinstance(a, Image.Image) else Image.fromarray((np.clip(a, 0, 1) * 255).round().astype('uint8')); im = im.quantize(colours, Image.FASTOCTREE) if colours else im; b = io.BytesIO(); im.save(b, 'PNG', optimize=True); images.append(dict(name=n, width=im.width, height=im.height, url='data:image/png;base64,' + base64.b64encode(b.getvalue()).decode())); return n
def lay(kind, n, group=None, **p): L.append(dict(kind=kind, group=group, patch=dict(name=n, **p)))
import film; got = []; film.film = lambda n, r, back, *a, **k: got.append(back); src = open(M.__file__).read().split('if __name__')[1].split('film(', 1)[1]; back = eval('(lambda n, r, b, *a, **k: b)(' + src.strip(), dict(vars(M))); back = back if isinstance(back, list) else [back]; NH = len(back)
step = lambda a: np.rint(np.clip(a, 0, 1) * 255) / 255
backs = [pic(f'back_{h}.png', step(np.asarray(b)[:514, :432])) for h, b in enumerate(back)]
def plain(c, h):
    a = shape(c)
    if name == 'sun': return M.still(c)
    if name == 'energy': rgb = M.COL[h](pack.base(c))
    elif name == 'smoke': rgb = np.broadcast_to(M.col(h, np.float64(.5), np.float64(M.DIM)).reshape(3), (CH, CW, 3))
    elif name == 'cells': rgb = M.COLS[h][3](np.full((CH, CW), .2))
    else: rgb = M.render(c, np.random.default_rng(1), 0)[1][..., :3]
    return np.dstack([rgb, a])[D]
if name == 'beer': os.environ['FACE'] = ''; M.N = 1
plates = [[pic(f'digit_{h}_{c}.png', plain(c, h), 48 if name == 'energy' else 96 if name == 'sun' else 0) for c in '0123456789'] for h in range(NH)]
tint = dict(energy=hues.tone(200, .30), beer=np.array([.86, .52, .10]), cells=hues.tone(150, .30), smoke=np.array([.62, .46, .95]), sun=np.array([.95, .45, .05]))[name]
def rim(c): s = shape(c); m = s > .5; e = s * (1 - G(binary_erosion(m, iterations=4).astype(float), .6)); return np.dstack([np.broadcast_to(tint, (CH, CW, 3)), e])[D]
aod = [pic(f'aod_{c}.png', rim(c)) for c in '0123456789']
F = ImageFont.truetype(paper.FONTS + 'Montserrat-Bold.ttf', 27); SPACE, GAP, TOP, FH = 3, 11, 463, 30; INK = dict(energy=(196, 204, 214), beer=(245, 226, 190), cells=(196, 208, 204), smoke=(206, 200, 222), sun=(255, 214, 150))[name]
def word(s, w=None, side='c', dim=1):
    x = [0]; [x.append(x[-1] + F.getlength(c) + SPACE) for c in s]; n = x[-1] - SPACE; w = w or round(n) + 2; im = Image.new('RGBA', (w, FH), tuple(int(v * dim) for v in INK) + (0,)); d = ImageDraw.Draw(im); o = dict(r=w - n - 1, c=(w - n) / 2)[side]; [d.text((o + a, 24), c, tuple(int(v * dim) for v in INK) + (255,), font=F, anchor='ls') for c, a in zip(s, x)]; return im, n
DAYS = ['MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT', 'SUN']; wd = [word(s)[1] for s in DAYS]; WW = round(max(wd)) + 4; NW = round(max(F.getlength(c) for c in '0123456789')) + 2; row = np.mean(wd) + GAP + 2 * NW; DX = round(216 - row / 2 + np.mean(wd) + GAP); WX = DX - GAP - WW
dates = lambda t, dim: ([pic(f'{t}week_{i}.png', word(s, WW, 'r', dim)[0]) for i, s in enumerate(DAYS)], [pic(f'{t}day_{i}.png', word(str(i), NW, 'c', dim)[0]) for i in range(10)]); ND, AD = dates('', 1), dates('aod_', .55)
b = open(f'build/{name}.glow', 'rb').read(); loop = b'LOOP' + b[4:]; SET = json.loads(b[8:8 + struct.unpack_from('<I', b, 4)[0]])
def still(c, f=46): # a picture of the movie for the preview of Dialcraft, which cannot read the file
    z = 8 + struct.unpack_from('<I', b, 4)[0]; col = np.frombuffer(b, '<u4', 256, z); at = z + SET['hues'] * 1024; each = SET['show'] + SET['loop']; k = len(SET['digits']) * SET['shows'] * each; o = np.frombuffer(b, '<u4', k + 1, at); d = at + (k + 1) * 4; s0 = SET['digits'].index(c) * SET['shows'] * each; im = np.zeros((CH, CW, 4)); im[E] = plain(c, 0); im[..., 3] = np.where(im[..., 3] > 0, im[..., 3], 0); base = im.copy()
    for i in range(f):
        q = np.frombuffer(b[d + o[s0 + i] + 2:d + o[s0 + i + 1]], 'uint8').reshape(-1, 5)
        for x1, y1, x2, y2, v in q: im[y1:y2 + 1, x1:x2 + 1] = base[y1:y2 + 1, x1:x2 + 1] if v == 255 else [(col[v] >> s & 255) / 255 for s in (16, 8, 0)] + [1]
    return im
prev = [pic(f'preview_{c}__src.png', still(c)) for c in '0123456789']
lay('LOOP', 'Movie (played by the code)', 'gLive', loop=MOVIE + '.loop', src='', x=0, y=0, w=432, h=514, show='aod')
lay('IMG', 'Backdrop', None, handle='back', src=backs[0], x=0, y=0, w=432, h=514, show='normal')
for i, c in enumerate('1009'): lay('IMG', f'Digit {i + 1}', 'gDigits', handle=f'digit{i}', src=plates[0][int(c)], x=X[i] + OX, y=Y[i] + OY, w=PW, h=PH, show='normal')
for n, part, j in (('Hour', 'hour', 0), ('Minute', 'minute', 2)):
    lay('IMG_TIME', f'{n} (preview only)', 'gLive', handle=part + 'Preview', part=part, images=prev, zero=1, space=X[1] - X[0] - CW, x=X[j], y=Y[j], previewOnly=True, show='normal'); lay('IMG_TIME', f'{n} AOD', 'gAod', part=part, images=aod, zero=1, space=X[1] - X[0] - DW, x=X[j] + X0, y=Y[j] + Y0, show='aod')
for i in range(4): lay('CANVAS', f'Live digit {i + 1}', 'gLive', handle=f'glow{i}', x=X[i], y=Y[i], w=CW, h=CH, show='normal')
for tag, (w, d), sh in ((' AOD', AD, 'aod'), ('', ND, 'normal')): g = 'gDateAod' if tag else 'gDate'; lay('IMG_WEEK', 'Weekday' + tag, g, images=w, x=WX, y=TOP, show=sh); lay('IMG_DATE', 'Day' + tag, g, part='day', images=d, zero=1, space=0, x=DX, y=TOP, show=sh)
data = dict(movie=MOVIE + '.bin', hues=NH, x=X, y=Y, w=CW, h=CH, dx=OX, dy=OY, **({'sweep': 1} if name == 'smoke' else {'erupt': 1} if name == 'sun' else {})); assert SET['hues'] == NH and SET['cell'] == [CW, CH]
imports = open('../burning-timber/lib/face-imports.js').read().replace('createDrops, ', ''); imports = imports[:imports.index('function tfGlow')] + '\n' + open('lib/glow.js').read()
face = dict(images=images, layers=L, groups=dict(gDigits='Digits', gLive='Living digits', gDate='Date', gAod='Digits AOD', gDateAod='Date AOD'), loop=base64.b64encode(loop).decode(), userImports=imports, userCode=open('lib/face-code.js').read().replace('__DATA__', json.dumps(data, separators=(',', ':'))))
build = '''const FACE = __FACE__; registerLoop('__MOVIE__.loop', FACE.loop); for (const im of FACE.images) project.images.push(im);
for (const l of FACE.layers) { const e = newElement(l.kind, l.patch); e.id = 'el_' + l.patch.name.toLowerCase().replace(/[^a-z0-9]+/g, '_'); e.group = l.group; project.elements.push(e) }
project.groups = Object.assign(project.groups || {}, FACE.groups); project.userImports = FACE.userImports; project.userCode = FACE.userCode; await loadAllImages(); return project.elements.map((e) => e.name + ':' + e.kind).join(', ')'''
out = os.path.abspath(sys.argv[2]); B = os.path.abspath(f'build/{name}'); os.makedirs(B, exist_ok=True); os.makedirs(out, exist_ok=True)
base = dict(name=TITLE, device='bip-max', language='en-US', description=ABOUT, steps=[{'preset': 'bg'}, {'edit': 'Background', 'set': {'color': '#000000', 'show': 'both'}}, {'script': build.replace('__MOVIE__', MOVIE).replace('__FACE__', json.dumps(face))}])
json.dump(dict(base, preview=B + '/still.png', previewAod=out + '/preview-aod.png', save=out, out=B + '/zeus', build=True), open(B + '/recipe.json', 'w'))
run = dict(base, preview=B + '/app-running.png'); run['steps'] = base['steps'] + [{'script': "startCodeRun(); await new Promise((f) => setTimeout(f, 1500)); return 'running ' + String(!!codeRun)"}]; json.dump(run, open(B + '/recipe-run.json', 'w'))
print(TITLE, len(images), 'pictures', sum(len(i['url']) for i in images if '__src' not in i['name']) * 3 // 4096, 'KB; backs', [len(i['url']) * 3 // 4096 for i in images if i['name'].startswith('back')], 'digit', len(images[NH]['url']) * 3 // 4096, 'KB; movie', len(loop) // 1024, 'KB; date', WX, DX)
