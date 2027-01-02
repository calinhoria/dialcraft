"""face.py <folder of the project> -> build/mirrors/recipe.json: dark wall, joints, stars, plain digits (only if the movie is missing), date, always-on, layers, code"""
import sys, os, io, json, base64; DEST = os.path.abspath(sys.argv[1]); sys.argv = ['mirrors-face.py']
import numpy as np; from mirrors import HERE, SETS, GLASS, blur, star, xx, yy, shape, e; from PIL import Image, ImageDraw, ImageFont; from scipy.ndimage import binary_erosion, gaussian_filter as G; import digits; from digits import X0, Y0, DW, DH
SQ = HERE + '/../square-digits/'; images = []; L = []; K = json.load(open(HERE + '/build/pack.json')); X, Y = [a[0] for a in K['at']], [a[1] for a in K['at']]; (CW, CH), PAD = K['cell'], K['pad']; Z = np.load(HERE + '/build/lay.npz'); D = np.s_[Y0:Y0 + DH, X0:X0 + DW]; WALL = np.array([.012, .010, .022])
def pic(n, a, colours=0):
    im = a if isinstance(a, Image.Image) else Image.fromarray(a if a.dtype == np.uint8 else (np.clip(a, 0, 1) * 255).round().astype('uint8')); im = im.quantize(colours) if colours else im; b = io.BytesIO(); im.save(b, 'PNG', optimize=True); images.append(dict(name=n, width=im.width, height=im.height, url='data:image/png;base64,' + base64.b64encode(b.getvalue()).decode())); return n
def lay(kind, n, group=None, **p): L.append(dict(kind=kind, group=group, patch=dict(name=n, **p)))
SPOTS = [(40, 256, 19, 1), (404, 258, 24, 0), (214, 252, 19, 2), (408, 352, 15, 3), (22, 300, 15, 2), (70, 482, 21, 3), (352, 484, 22, 1), (212, 40, 14, 3), (408, 120, 17, 1), (20, 150, 16, 0)] # dim spots where no digit stands
def wall(c): a = np.zeros((514, 432, 3)) + WALL; return (a + sum(.15 * np.exp(-((np.hypot(xx - x, (yy - y) * 1.15)) / r) ** 4)[..., None] * np.array(c[k]) for x, y, r, k in SPOTS)) * GLASS[..., None]
backs = [pic(f'back_{h}.png', wall(c), 64) for h, c in enumerate(SETS)]; inn = np.s_[PAD:PAD + DH, PAD:PAD + DW]
plates = {c: pic(f'digit_0_{c}.png', np.dstack([np.broadcast_to(np.array([.74, .77, .84]), (DH, DW, 3)), Z['m' + c][inn]])) for c in '0123456789'}
def over(c): # the joints and bevels inside, the wall where a mirror sticks out of the digit
    m, j, l, s = (Z[k + c] for k in 'mjls'); dark = 1 - (1 - .76 * j) * (1 - 1.7 * np.maximum(-l, 0)); white = .9 * np.maximum(l, 0); a = 1 - (1 - dark) * (1 - white); w = white / np.maximum(a, 1e-6); rim = np.clip(blur((s > 0).astype('float32'), 1.4) * 2.2, 0, 1); rim[s > 0] = 1; A = a * m + rim * (1 - m); k = (w * a * m)[..., None] + WALL * (rim * (1 - m))[..., None]; return np.dstack([k / np.maximum(A, 1e-6)[..., None], A])
covers = {c: pic(f'cover_{c}.png', over(c)) for c in '0123456789'}; stars = [pic(f'star_{i}.png', np.dstack([np.ones((43, 43, 3)), star(k)])) for i, k in enumerate((.35, .7, 1.))]
def rim(c): s = shape(c); q = s * (1 - G(binary_erosion(s > .5, iterations=4).astype(float), .6)); return np.dstack([np.broadcast_to(np.array([.64, .66, .74]), s.shape + (3,)), q])[D]
aod = [pic(f'aod_{c}.png', rim(c)) for c in '0123456789']
F = ImageFont.truetype(digits.paper.FONTS + 'Montserrat-Bold.ttf', 25); SPACE, GAP, TOP, FH = 3, 11, 473, 30; INK = (222, 224, 236)
def word(s, w=None, side='c', dim=1):
    x = [0]; [x.append(x[-1] + F.getlength(c) + SPACE) for c in s]; n = x[-1] - SPACE; w = w or round(n) + 2; k = tuple(int(v * dim) for v in INK); im = Image.new('RGBA', (w, FH), k + (0,)); d = ImageDraw.Draw(im); o = dict(r=w - n - 1, c=(w - n) / 2)[side]; [d.text((o + a, 24), c, k + (255,), font=F, anchor='ls') for c, a in zip(s, x)]; return im, n
DAYS = ['MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT', 'SUN']; wd = [word(s)[1] for s in DAYS]; WW = round(max(wd)) + 4; NW = round(max(F.getlength(c) for c in '0123456789')) + 2; row = np.mean(wd) + GAP + 2 * NW; DX = round(216 - row / 2 + np.mean(wd) + GAP); WX = DX - GAP - WW
dates = lambda t, dim: ([pic(f'{t}week_{i}.png', word(s, WW, 'r', dim)[0]) for i, s in enumerate(DAYS)], [pic(f'{t}day_{i}.png', word(str(i), NW, 'c', dim)[0]) for i in range(10)]); ND, AD = dates('', 1), dates('aod_', .55)
b = open(HERE + '/build/mirrors.glow', 'rb').read(); loop = b'LOOP' + b[4:]
def still(c): # for Dialcraft, which cannot read the movie: the digit in the light of the first mood, a picture of the movie itself
    import struct; n = struct.unpack('<I', b[4:8])[0]; S = json.loads(b[8:8 + n]); at = 8 + n; N = S['show'] + S['loop']; col = np.frombuffer(b, '<u4', 256, at); q = at + S['hues'] * 1024; off = np.frombuffer(b, '<u4', 40 * N + 1, q); data = q + 4 * (40 * N + 1); first = (int(c) * 4 + 1) * N; a = np.zeros((CH, CW, 3))
    for i in range(first, first + S['show']):
        o = data + off[i]; k = struct.unpack('<H', b[o:o + 2])[0]
        for x1, y1, x2, y2, v in np.frombuffer(b, 'u1', 5 * k, o + 2).reshape(-1, 5): a[y1:y2 + 1, x1:x2 + 1] = [(col[v] >> s & 255) / 255 for s in (16, 8, 0)]
    u = over(c); A = u[..., 3:]; return np.dstack([a * (1 - A) + u[..., :3] * A, Z['m' + c]])
prev = [pic(f'preview_{c}__src.png', still(c)) for c in '0123456789']
lay('LOOP', 'Movie (played by the code)', 'gLive', loop='mirrors.loop', src='', x=0, y=0, w=432, h=514, show='aod'); lay('IMG', 'Wall', None, handle='back', src=backs[0], x=0, y=0, w=432, h=514, show='normal')
for i, c in enumerate('1009'): lay('IMG', f'Digit {i + 1}', 'gDigits', handle=f'digit{i}', src=plates[c], x=X[i] + PAD, y=Y[i] + PAD, w=DW, h=DH, show='normal')
for n, part, j in (('Hour', 'hour', 0), ('Minute', 'minute', 2)):
    lay('IMG_TIME', f'{n} (preview only)', 'gLive', handle=part + 'Preview', part=part, images=prev, zero=1, space=X[1] - X[0] - CW, x=X[j], y=Y[j], previewOnly=True, show='normal'); lay('IMG_TIME', f'{n} AOD', 'gAod', part=part, images=aod, zero=1, space=X[1] - X[0] - DW, x=X[j] + PAD, y=Y[j] + PAD, show='aod')
for i in range(4): lay('CANVAS', f'Live digit {i + 1}', 'gLive', handle=f'glow{i}', x=X[i], y=Y[i], w=CW, h=CH, show='normal')
for i, c in enumerate('1009'): lay('IMG', f'Joints {i + 1}', 'gDigits', handle=f'cover{i}', src=covers[c], x=X[i], y=Y[i], w=CW, h=CH, show='normal')
for j in range(3): lay('IMG', f'Star {j + 1}', 'gDigits', handle=f'star{j}', src=stars[0], x=0, y=0, w=43, h=43, show='normal')
for tag, (w, d), sh in ((' AOD', AD, 'aod'), ('', ND, 'normal')): g = 'gDateAod' if tag else 'gDate'; lay('IMG_WEEK', 'Weekday' + tag, g, images=w, x=WX, y=TOP, show=sh); lay('IMG_DATE', 'Day' + tag, g, part='day', images=d, zero=1, space=0, x=DX, y=TOP, show=sh)
data = dict(movie='mirrors.bin', hues=len(SETS), x=X, y=Y, w=CW, h=CH, dx=[PAD] * 4, dy=[PAD] * 4, mirror=1, stars=3, lead=K['lead'])
imports = open(HERE + '/../burning-timber/lib/face-imports.js').read().replace('createDrops, ', ''); imports = imports[:imports.index('function tfGlow')] + '\n' + open(SQ + 'lib/glow.js').read()
face = dict(images=images, layers=L, groups=dict(gDigits='Digits', gLive='Living digits', gDate='Date', gAod='Digits AOD', gDateAod='Date AOD'), loop=base64.b64encode(loop).decode(), userImports=imports, userCode=open(SQ + 'lib/face-code.js').read().replace('__DATA__', json.dumps(data, separators=(',', ':'))))
s = open(SQ + 'tools/face.py').read(); build = s.split("build = '''")[1].split("'''")[0].replace('__MOVIE__', 'mirrors').replace('__FACE__', json.dumps(face)); B = HERE + '/build/mirrors'; os.makedirs(B, exist_ok=True); os.makedirs(DEST, exist_ok=True)
base = dict(name='Mirror Digits', device='bip-max', language='en-US', description='Every digit is a disco ball in its own shape: light runs over the mirrors, flashes and sparkles, every time in another mood.', steps=[{'preset': 'bg'}, {'edit': 'Background', 'set': {'color': '#000000', 'show': 'both'}}, {'script': build}])
json.dump(dict(base, preview=B + '/still.png', previewAod=DEST + '/preview-aod.png', save=DEST, out=B + '/zeus', build=True), open(B + '/recipe.json', 'w')); run = dict(base, preview=B + '/app-running.png'); run['steps'] = base['steps'] + [{'script': "startCodeRun(); await new Promise((f) => setTimeout(f, 1500)); return 'running ' + String(!!codeRun)"}]; json.dump(run, open(B + '/recipe-run.json', 'w'))
kb = lambda t: sum(len(i['url']) for i in images if i['name'].startswith(t)) * 3 // 4096; print('walls', kb('back'), 'KB; joints', kb('cover'), 'KB; plain digits', kb('digit_'), 'KB; movie', len(loop) // 1024, 'KB; date', WX, DX)
