"""face.py <folder of the project> -> build/face/recipe.json: ground, scales, plain snakes, heads, eyes, date, always-on, layers, code"""
import sys, os, io, json, base64; DEST = os.path.abspath(sys.argv[1]); sys.argv = ['serpents-face.py']
from skins import *; from PIL import Image, ImageDraw, ImageFont; import digits; from concurrent.futures import ThreadPoolExecutor
SQ = HERE + '/../square-digits/'; images = []; L = []; HU = list(range(len(SKINS))); Z = np.load(HERE + '/build/pics.npz'); J = json.load(open(HERE + '/build/ride.json'))
def png(im, **k): b = io.BytesIO(); im.save(b, 'PNG', optimize=True, **k); return b.getvalue()
def few(a, n=250): # see-through picture with n colours of its own
    p = a.astype('float32'); p[..., :3] *= p[..., 3:] / 255; q = p.reshape(-1, 4); q = q[q[:, 3] > 2]; _, _, C = cv2.kmeans(q[::3], n, None, (3, 12, 1.), 1, cv2.KMEANS_RANDOM_CENTERS); C = np.vstack([np.zeros(4), C]).astype('float32'); f = p.reshape(-1, 4); ix = np.concatenate([((f[i:i + 4000, None] - C[None]) ** 2).sum(-1).argmin(1) for i in range(0, len(f), 4000)]); rgb = np.rint(C[:, :3] * 255 / np.maximum(C[:, 3:], 1)).clip(0, 255).astype('uint8'); im = Image.fromarray(ix.reshape(a.shape[:2]).astype('uint8'), 'P'); im.putpalette(rgb.tobytes()); return png(im, transparency=bytes(np.rint(C[:, 3]).clip(0, 255).astype('uint8')))
def add(n, b): im = Image.open(io.BytesIO(b)); images.append(dict(name=n, width=im.width, height=im.height, url='data:image/png;base64,' + base64.b64encode(b).decode())); return n
def pic(n, a): return add(n, png(a if isinstance(a, Image.Image) else Image.fromarray(a if a.dtype == np.uint8 else (np.clip(a, 0, 1) * 255).round().astype('uint8'))))
def lay(kind, n, group=None, **p): L.append(dict(kind=kind, group=group, patch=dict(name=n, **p)))
def dark(a): # black with 64 strengths
    k = np.rint(a / 255 * 63).astype('uint8'); im = Image.fromarray(k, 'P'); im.putpalette(bytes(192)); return png(im, transparency=bytes(np.rint(np.arange(64) / 63 * 255).astype('uint8')))
back = pic('ground.png', ground()); cv2.setRNGSeed(1); [add(f'scale_{c}_{k}.png', dark(Z[f'scale_{c}_{k}'])) for c in range(10) for k in range(STEPS)]; pic('eye.png', eye()); HF = faces(); SIZE = []; jobs = {}
for k in range(11):
    n = min(k, 7); w = round(46 + 34 * (n / 7) ** .8); q = [head(f, w, max(0, k - 7)) for f in HF]; SIZE += [[q[0].shape[1], q[0].shape[0]]] if k < 8 else []; jobs.update({f'head_{h}_{k}.png': (a * 255).round().astype('uint8') for h, a in enumerate(q)})
jobs.update({f'plain_{c}.png': Z[f'whole_{[0, 1, 2, 3, 4, 5, 6, 7, 2, 3][c]}_{c}'] for c in range(10)})
with ThreadPoolExecutor(6) as ex: B = dict(zip(jobs, ex.map(few, jobs.values())))
[add(n, b) for n, b in B.items()]
def line(c): # always-on: the outline, and two eyes that watch
    a = np.dstack([np.broadcast_to([.28, .62, .36], (BH, BW, 3)), Z[f'line_{c}'] * .9]).astype('float64'); x, y = J['end'][int(c)]; e = eye()
    for dx in (-12, 12): X, Y = int(np.clip(x + dx - 5, 0, BW - 11)), int(np.clip(y - 5, 0, BH - 11)); z = np.s_[Y:Y + 11, X:X + 11]; on = e[..., 3] > .2; a[z][on] = (e * [.9, .9, .9, 1])[on]
    return a
aod = [pic(f'aod_{c}.png', line(c)) for c in '0123456789']; prev = [add(f'preview_{c}__src.png', B[f'plain_{c}.png']) for c in range(10)]
F = ImageFont.truetype(digits.paper.FONTS + 'Montserrat-Bold.ttf', 42); SPACE, GAP, TOP, FH = 1, 12, 459, 42; INK = (236, 232, 214)
def word(s, w=None, side='c', dim=1):
    x = [0]; [x.append(x[-1] + F.getlength(c) + SPACE) for c in s]; n = x[-1] - SPACE; w = w or round(n) + 2; k = tuple(int(v * dim) for v in INK); im = Image.new('RGBA', (w, FH), k + (0,)); d = ImageDraw.Draw(im); o = dict(r=w - n - 1, c=(w - n) / 2)[side]; [d.text((o + a, 36), c, k + (255,), font=F, anchor='ls') for c, a in zip(s, x)]; return im, n
DAYS = ['MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT', 'SUN']; wd = [word(s)[1] for s in DAYS]; WW = round(max(wd)) + 4; NW = round(max(F.getlength(c) for c in '0123456789')) + 2; row = np.mean(wd) + GAP + 2 * NW; DX = round(216 - row / 2 + np.mean(wd) + GAP); WX = DX - GAP - WW
dates = lambda t, dim: ([pic(f'{t}week_{i}.png', word(s, WW, 'r', dim)[0]) for i, s in enumerate(DAYS)], [pic(f'{t}day_{i}.png', word(str(i), NW, 'c', dim)[0]) for i in range(10)]); ND, AD = dates('', 1), dates('aod_', .55)
b = open(HERE + '/build/serpents.glow', 'rb').read(); loop = b'LOOP' + b[4:]
lay('LOOP', 'Movie (played by the code)', 'gLive', loop='serpents.loop', src='', x=0, y=0, w=432, h=514, show='aod'); lay('IMG', 'Ground', None, src=back, x=0, y=0, w=432, h=514, show='normal')
for i, c in enumerate((1, 0, 0, 9)): lay('IMG', f'Snake {i + 1}', 'gDigits', handle=f'digit{i}', src=f'plain_{c}.png', x=AX[i], y=AY[i], w=BW, h=BH, show='normal')
for n, part, j in (('Hour', 'hour', 0), ('Minute', 'minute', 2)):
    lay('IMG_TIME', f'{n} (preview only)', 'gLive', handle=part + 'Preview', part=part, images=prev, zero=1, space=0, x=AX[j], y=AY[j], previewOnly=True, show='normal'); lay('IMG_TIME', f'{n} AOD', 'gAod', part=part, images=aod, zero=1, space=0, x=AX[j], y=AY[j], show='aod')
for i in range(4): lay('CANVAS', f'Body {i + 1}', 'gLive', handle=f'body{i}', x=AX[i], y=AY[i], w=BW, h=BH, show='normal')
for i, c in enumerate((1, 0, 0, 9)): lay('IMG', f'Scales {i + 1}', 'gScales', handle=f'scale{i}', src=f'scale_{c}_0.png', x=AX[i], y=AY[i], w=BW, h=BH, show='normal')
for i in range(8): lay('IMG', f'Eye {i + 1}', 'gHead', handle=f'eye{i}', src='eye.png', x=210, y=240, w=11, h=11, show='normal')
lay('IMG', 'Head', 'gHead', handle='head', src='head_0_0.png', x=180, y=200, w=SIZE[0][0], h=SIZE[0][1], show='normal')
for tag, (w, d), sh in ((' AOD', AD, 'aod'), ('', ND, 'normal')): g = 'gDateAod' if tag else 'gDate'; lay('IMG_WEEK', 'Weekday' + tag, g, images=w, x=WX, y=TOP, show=sh); lay('IMG_DATE', 'Day' + tag, g, part='day', images=d, zero=1, space=0, x=DX, y=TOP, show=sh)
data = dict(movie='serpents.bin', hues=len(HU), show=SHOW, late=[0, 1, 3, 4], x=AX, y=AY, w=BW, h=BH, size=SIZE, **J)
imports = open(HERE + '/../burning-timber/lib/face-imports.js').read().replace('createDrops, ', ''); imports = imports[:imports.index('function tfGlow')] + '\n' + open(SQ + 'lib/glow.js').read()
face = dict(images=images, layers=L, groups=dict(gDigits='Snakes at rest', gLive='Living digits', gScales='Scales', gHead='Eyes and head', gDate='Date', gAod='Digits AOD', gDateAod='Date AOD'), loop=base64.b64encode(loop).decode(), userImports=imports, userCode=open(HERE + '/lib/face-code.js').read().replace('__DATA__', json.dumps(data, separators=(',', ':'))))
build = open(SQ + 'tools/face.py').read().split("build = '''")[1].split("'''")[0].replace('__MOVIE__', 'serpents').replace('__FACE__', json.dumps(face)); O = HERE + '/build/face'; os.makedirs(O, exist_ok=True); os.makedirs(DEST, exist_ok=True)
base = dict(name='Serpents', device='bip-max', language='en-US', description='Snakes slide out of the dark and lay themselves into the digits; their scales keep gliding, and one lifts its head and stares.', steps=[{'preset': 'bg'}, {'edit': 'Background', 'set': {'color': '#000000', 'show': 'both'}}, {'script': build}])
json.dump(dict(base, preview=O + '/still.png', previewAod=DEST + '/preview-aod.png', save=DEST, out=O + '/zeus', build=True), open(O + '/recipe.json', 'w')); run = dict(base, preview=O + '/app-running.png'); run['steps'] = base['steps'] + [{'script': "startCodeRun(); await new Promise((f) => setTimeout(f, 1500)); return 'running ' + String(!!codeRun)"}]; json.dump(run, open(O + '/recipe-run.json', 'w'))
kb = lambda t: sum(len(i['url']) for i in images if i['name'].startswith(t)) * 3 // 4096; print('ground', kb('ground'), 'KB; scales', kb('scale'), 'KB; plain', kb('plain'), 'KB; heads', kb('head'), 'KB; movie', len(loop) // 1024, 'KB; date', WX, DX, 'head sizes', SIZE[0], SIZE[-1])
