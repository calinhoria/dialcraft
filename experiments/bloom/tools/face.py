"""face.py <folder of the project> -> build/face/recipe.json: garden, flower digits, petals, date, always-on, layers, code"""
import sys, os, io, json, base64; DEST = os.path.abspath(sys.argv[1]); sys.argv = ['bloom-face.py']
from bloom import *; from PIL import Image, ImageDraw, ImageFont; import digits; from concurrent.futures import ThreadPoolExecutor
SQ = HERE + '/../square-digits/'; images = []; L = []; HU = list(HUES); Z = np.load(HERE + '/build/pics.npz'); PETALS = 5
def png(im, **k): b = io.BytesIO(); im.save(b, 'PNG', optimize=True, **k); return b.getvalue()
def few(a, n=250): # see-through picture with n colours of its own
    p = a.astype('float32'); p[..., :3] *= p[..., 3:] / 255; q = p.reshape(-1, 4); q = q[q[:, 3] > 2]; _, _, C = cv2.kmeans(q[::3], n, None, (3, 12, 1.), 1, cv2.KMEANS_RANDOM_CENTERS); C = np.vstack([np.zeros(4), C]).astype('float32'); f = p.reshape(-1, 4); ix = np.concatenate([((f[i:i + 4000, None] - C[None]) ** 2).sum(-1).argmin(1) for i in range(0, len(f), 4000)]); rgb = np.rint(C[:, :3] * 255 / np.maximum(C[:, 3:], 1)).clip(0, 255).astype('uint8'); im = Image.fromarray(ix.reshape(a.shape[:2]).astype('uint8'), 'P'); im.putpalette(rgb.tobytes()); return png(im, transparency=bytes(np.rint(C[:, 3]).clip(0, 255).astype('uint8')))
def add(n, b): im = Image.open(io.BytesIO(b)); images.append(dict(name=n, width=im.width, height=im.height, url='data:image/png;base64,' + base64.b64encode(b).decode())); return n
def pic(n, a): return add(n, png(a if isinstance(a, Image.Image) else Image.fromarray(a if a.dtype == np.uint8 else (np.clip(a, 0, 1) * 255).round().astype('uint8'))))
def lay(kind, n, group=None, **p): L.append(dict(kind=kind, group=group, patch=dict(name=n, **p)))
back = pic('garden.png', garden()); cv2.setRNGSeed(1)
with ThreadPoolExecutor(6) as ex: B = list(ex.map(lambda k: few(Z[f'{HU[k[0]]}_{k[1]}']), [(h, c) for h in range(len(HU)) for c in range(10)]))
fl = {(h, c): add(f'flower_{h}_{c}.png', B[h * 10 + c]) for h in range(len(HU)) for c in range(10)}
for h, n in enumerate(HU):
    for k in range(8): pic(f'petal_{h}_{k}.png', Z[f'petal_{n}_{k}'])
def line(c): a, b = Z[f'line_{c}'], Z[f'dots_{c}'] * .9; return np.dstack([np.where((b > a)[..., None], [.86, .66, .12], [.80, .34, .50]), np.maximum(a, b)])
aod = [pic(f'aod_{c}.png', line(c)) for c in '0123456789']; prev = [add(f'preview_{c}__src.png', B[[0, 1, 2, 3, 4, 5, 6, 7, 1, 3][c] * 10 + c]) for c in range(10)]
F = ImageFont.truetype(digits.paper.FONTS + 'Montserrat-Bold.ttf', 42); SPACE, GAP, TOP, FH = 1, 12, 459, 42; INK = (250, 244, 232)
def word(s, w=None, side='c', dim=1):
    x = [0]; [x.append(x[-1] + F.getlength(c) + SPACE) for c in s]; n = x[-1] - SPACE; w = w or round(n) + 2; k = tuple(int(v * dim) for v in INK); im = Image.new('RGBA', (w, FH), k + (0,)); d = ImageDraw.Draw(im); o = dict(r=w - n - 1, c=(w - n) / 2)[side]; [d.text((o + a, 36), c, k + (255,), font=F, anchor='ls') for c, a in zip(s, x)]; return im, n
DAYS = ['MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT', 'SUN']; wd = [word(s)[1] for s in DAYS]; WW = round(max(wd)) + 4; NW = round(max(F.getlength(c) for c in '0123456789')) + 2; row = np.mean(wd) + GAP + 2 * NW; DX = round(216 - row / 2 + np.mean(wd) + GAP); WX = DX - GAP - WW
dates = lambda t, dim: ([pic(f'{t}week_{i}.png', word(s, WW, 'r', dim)[0]) for i, s in enumerate(DAYS)], [pic(f'{t}day_{i}.png', word(str(i), NW, 'c', dim)[0]) for i in range(10)]); ND, AD = dates('', 1), dates('aod_', .55)
b = open(HERE + '/build/bloom.glow', 'rb').read(); loop = b'LOOP' + b[4:]
lay('LOOP', 'Movie (played by the code)', 'gLive', loop='bloom.loop', src='', x=0, y=0, w=432, h=514, show='aod'); lay('IMG', 'Garden', None, src=back, x=0, y=0, w=432, h=514, show='normal')
for i, (c, h) in enumerate(zip((1, 0, 0, 9), (0, 1, 2, 3))): lay('IMG', f'Flowers {i + 1}', 'gDigits', handle=f'digit{i}', src=fl[h, c], x=AX[i], y=AY[i], w=BW, h=BH, show='normal')
for n, part, j in (('Hour', 'hour', 0), ('Minute', 'minute', 2)):
    lay('IMG_TIME', f'{n} (preview only)', 'gLive', handle=part + 'Preview', part=part, images=prev, zero=1, space=0, x=AX[j], y=AY[j], previewOnly=True, show='normal'); lay('IMG_TIME', f'{n} AOD', 'gAod', part=part, images=aod, zero=1, space=0, x=AX[j], y=AY[j], show='aod')
for i in range(4): lay('CANVAS', f'Hedge {i + 1}', 'gLive', handle=f'hedge{i}', x=AX[i], y=AY[i], w=BW, h=BH, show='normal')
for j in range(PETALS): lay('IMG', f'Petal {j + 1}', 'gPetals', handle=f'petal{j}', src='petal_0_0.png', x=0, y=0, w=22, h=22, show='normal')
for tag, (w, d), sh in ((' AOD', AD, 'aod'), ('', ND, 'normal')): g = 'gDateAod' if tag else 'gDate'; lay('IMG_WEEK', 'Weekday' + tag, g, images=w, x=WX, y=TOP, show=sh); lay('IMG_DATE', 'Day' + tag, g, part='day', images=d, zero=1, space=0, x=DX, y=TOP, show=sh)
data = dict(movie='bloom.bin', hues=len(HU), reds=[HU.index(n) for n in ('pink', 'red', 'rose')], x=AX, y=AY, w=BW, h=BH, petals=PETALS)
imports = open(HERE + '/../burning-timber/lib/face-imports.js').read().replace('createDrops, ', ''); imports = imports[:imports.index('function tfGlow')] + '\n' + open(SQ + 'lib/glow.js').read()
face = dict(images=images, layers=L, groups=dict(gDigits='Flowers', gLive='Living digits', gPetals='Petals', gDate='Date', gAod='Digits AOD', gDateAod='Date AOD'), loop=base64.b64encode(loop).decode(), userImports=imports, userCode=open(HERE + '/lib/face-code.js').read().replace('__DATA__', json.dumps(data, separators=(',', ':'))))
build = open(SQ + 'tools/face.py').read().split("build = '''")[1].split("'''")[0].replace('__MOVIE__', 'bloom').replace('__FACE__', json.dumps(face)); O = HERE + '/build/face'; os.makedirs(O, exist_ok=True); os.makedirs(DEST, exist_ok=True)
base = dict(name='In Bloom', device='bip-max', language='en-US', description='Hedge digits on which blossoms open, one here and one there, until the time stands in flowers; other colours every time.', steps=[{'preset': 'bg'}, {'edit': 'Background', 'set': {'color': '#000000', 'show': 'both'}}, {'script': build}])
json.dump(dict(base, preview=O + '/still.png', previewAod=DEST + '/preview-aod.png', save=DEST, out=O + '/zeus', build=True), open(O + '/recipe.json', 'w')); run = dict(base, preview=O + '/app-running.png'); run['steps'] = base['steps'] + [{'script': "startCodeRun(); await new Promise((f) => setTimeout(f, 1500)); return 'running ' + String(!!codeRun)"}]; json.dump(run, open(O + '/recipe-run.json', 'w'))
kb = lambda t: sum(len(i['url']) for i in images if i['name'].startswith(t)) * 3 // 4096; print('garden', kb('garden'), 'KB; flowers', kb('flower'), 'KB; petals', kb('petal'), 'KB; movie', len(loop) // 1024, 'KB; date', WX, DX)
