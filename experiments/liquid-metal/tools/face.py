"""face.py <folder of the project> -> build/metal/recipe.json: backdrop, finished digits, date, always-on, layers, code"""
import sys, os, io, json, base64, struct; DEST = os.path.abspath(sys.argv[1]); sys.argv = ['metal-face.py']
import cells, numpy as np; from cells import OUT, HERE, AT, CAN, PL, SHOW, shape, X0, Y0, DW, DH; from PIL import Image, ImageDraw, ImageFont; from scipy.ndimage import binary_erosion, gaussian_filter as G; import digits
SQ = HERE + '/../square-digits/'; images = []; L = []; X, Y = [a[0] for a in AT], [a[1] for a in AT]; CW, CH = 216, 240; D = np.s_[Y0:Y0 + DH, X0:X0 + DW]
def pic(n, a, colours=0):
    im = a if isinstance(a, Image.Image) else Image.fromarray(a if a.dtype == np.uint8 else (np.clip(a, 0, 1) * 255).round().astype('uint8')); im = im.quantize(colours) if colours else im; b = io.BytesIO(); im.save(b, 'PNG', optimize=True); images.append(dict(name=n, width=im.width, height=im.height, url='data:image/png;base64,' + base64.b64encode(b.getvalue()).decode())); return n
def lay(kind, n, group=None, **p): L.append(dict(kind=kind, group=group, patch=dict(name=n, **p)))
done = lambda p, c: np.load(OUT + f'{p}{c}.npy', mmap_mode='r')[SHOW] * GL[Y[p]:Y[p] + CH, X[p]:X[p] + CW, None]; GL = cells.GLASS.astype('uint8')
back = pic('back_0.png', np.load(OUT + 'first.npy')); plates = [{c: pic(f'digit_0_p{p}_{c}.png', done(p, c), 64) for c in CAN[p]} for p in range(4)]
def rim(c): s = shape(c); e = s * (1 - G(binary_erosion(s > .5, iterations=4).astype(float), .6)); return np.dstack([np.broadcast_to(np.array([.56, .66, .78]), s.shape + (3,)), e])[D]
aod = [pic(f'aod_{c}.png', rim(c)) for c in '0123456789']
F = ImageFont.truetype(digits.paper.FONTS + 'Montserrat-Bold.ttf', 25); SPACE, GAP, TOP, FH = 3, 11, 471, 30; INK = (196, 210, 228)
def word(s, w=None, side='c', dim=1):
    x = [0]; [x.append(x[-1] + F.getlength(c) + SPACE) for c in s]; n = x[-1] - SPACE; w = w or round(n) + 2; k = tuple(int(v * dim) for v in INK); im = Image.new('RGBA', (w, FH), k + (0,)); d = ImageDraw.Draw(im); o = dict(r=w - n - 1, c=(w - n) / 2)[side]; [d.text((o + a, 24), c, k + (255,), font=F, anchor='ls') for c, a in zip(s, x)]; return im, n
DAYS = ['MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT', 'SUN']; wd = [word(s)[1] for s in DAYS]; WW = round(max(wd)) + 4; NW = round(max(F.getlength(c) for c in '0123456789')) + 2; row = np.mean(wd) + GAP + 2 * NW; DX = round(216 - row / 2 + np.mean(wd) + GAP); WX = DX - GAP - WW
dates = lambda t, dim: ([pic(f'{t}week_{i}.png', word(s, WW, 'r', dim)[0]) for i, s in enumerate(DAYS)], [pic(f'{t}day_{i}.png', word(str(i), NW, 'c', dim)[0]) for i in range(10)]); ND, AD = dates('', 1), dates('aod_', .55)
b = open(HERE + '/build/metal.glow', 'rb').read(); loop = b'LOOP' + b[4:]
def only(p, c): m = cells.put(p, shape(c))[Y[p]:Y[p] + CH, X[p]:X[p] + CW]; return np.dstack([done(p, c) / 255, np.clip(cells.blur(m, 1.2) * 2.5, 0, 1)]) # one set of pictures serves both digits of a row: only the metal
prev = {k: [pic(f'preview_{k}_{c}__src.png', only(p, c)) for c in '0123456789'] for k, p in (('hour', 1), ('minute', 3))} # Dialcraft cannot read the movie
lay('LOOP', 'Movie (played by the code)', 'gLive', loop='metal.loop', src='', x=0, y=0, w=432, h=514, show='aod'); lay('IMG', 'Floor', None, handle='back', src=back, x=0, y=0, w=432, h=514, show='normal')
for i, c in enumerate('1009'): lay('IMG', f'Digit {i + 1}', 'gDigits', handle=f'digit{i}', src=plates[i][c], x=X[i], y=Y[i], w=CW, h=CH, show='normal')
for n, part, j in (('Hour', 'hour', 0), ('Minute', 'minute', 2)):
    lay('IMG_TIME', f'{n} (preview only)', 'gLive', handle=part + 'Preview', part=part, images=prev[part], zero=1, space=-PL[0][0], x=PL[0][0], y=Y[j], previewOnly=True, show='normal'); lay('IMG_TIME', f'{n} AOD', 'gAod', part=part, images=aod, zero=1, space=PL[1][0] - PL[0][0] - DW, x=PL[j][0] + X0, y=PL[j][1] + Y0, show='aod')
for i in range(4): lay('CANVAS', f'Live digit {i + 1}', 'gLive', handle=f'glow{i}', x=X[i], y=Y[i], w=CW, h=CH, show='normal')
for tag, (w, d), sh in ((' AOD', AD, 'aod'), ('', ND, 'normal')): g = 'gDateAod' if tag else 'gDate'; lay('IMG_WEEK', 'Weekday' + tag, g, images=w, x=WX, y=TOP, show=sh); lay('IMG_DATE', 'Day' + tag, g, part='day', images=d, zero=1, space=0, x=DX, y=TOP, show=sh)
data = dict(movie='metal.bin', hues=1, x=X, y=Y, w=CW, h=CH, dx=0, dy=0, metal=36) # from this picture on the clock stands
imports = open(HERE + '/../burning-timber/lib/face-imports.js').read().replace('createDrops, ', ''); imports = imports[:imports.index('function tfGlow')] + '\n' + open(SQ + 'lib/glow.js').read()
face = dict(images=images, layers=L, groups=dict(gDigits='Digits', gLive='Living digits', gDate='Date', gAod='Digits AOD', gDateAod='Date AOD'), loop=base64.b64encode(loop).decode(), userImports=imports, userCode=open(SQ + 'lib/face-code.js').read().replace('__DATA__', json.dumps(data, separators=(',', ':'))))
s = open(SQ + 'tools/face.py').read(); build = s.split("build = '''")[1].split("'''")[0].replace('__MOVIE__', 'metal').replace('__FACE__', json.dumps(face)); B = HERE + '/build/metal'; os.makedirs(B, exist_ok=True); os.makedirs(DEST, exist_ok=True)
base = dict(name='Liquid Metal', device='bip-max', language='en-US', description='A pool of liquid metal climbs from the floor and leaves the time standing in chrome.', steps=[{'preset': 'bg'}, {'edit': 'Background', 'set': {'color': '#000000', 'show': 'both'}}, {'script': build}])
json.dump(dict(base, preview=B + '/still.png', previewAod=DEST + '/preview-aod.png', save=DEST, out=B + '/zeus', build=True), open(B + '/recipe.json', 'w')); run = dict(base, preview=B + '/app-running.png'); run['steps'] = base['steps'] + [{'script': "startCodeRun(); await new Promise((f) => setTimeout(f, 1500)); return 'running ' + String(!!codeRun)"}]; json.dump(run, open(B + '/recipe-run.json', 'w'))
kb = lambda t: sum(len(i['url']) for i in images if i['name'].startswith(t)) * 3 // 4096; print('floor', kb('back'), 'KB; digits', kb('digit_'), 'KB; movie', len(loop) // 1024, 'KB; date', WX, DX)
