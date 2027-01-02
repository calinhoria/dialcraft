"""face.py <folder of the project> -> build/face/recipe.json: wall, glowing liquid, glass over the wax, date, always-on, layers, code. The code is the shared one of square-digits (mirror + pairs), with three small changes of its own."""
import sys, os, io, json, base64, struct; DEST = os.path.abspath(sys.argv[1]); sys.argv = ['lava-face.py']
from lava import *; from PIL import Image, ImageDraw, ImageFont; from scipy.ndimage import binary_erosion; import digits
SQ = HERE + '/../square-digits/'; images = []; L = []; RIM, PAD = 22, 4; QX, QY, QW, QH = [x + X0 - PAD for x in PX], [y + Y0 - PAD for y in PY], DW + 2 * PAD, DH + 2 * PAD; HU = list(LOOKS); D = np.s_[Y0:Y0 + DH, X0:X0 + DW]
def pic(n, a, colours=0, soft=False):
    im = a if isinstance(a, Image.Image) else Image.fromarray((np.clip(a, 0, 1) * 255).round().astype('uint8'))
    if colours: im = im.quantize(colours, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE) if im.mode == 'RGBA' else im.quantize(palette=im.quantize(colours, kmeans=3), dither=Image.Dither.FLOYDSTEINBERG)
    b = io.BytesIO(); im.save(b, 'PNG', optimize=True); images.append(dict(name=n, width=im.width, height=im.height, url='data:image/png;base64,' + base64.b64encode(b.getvalue()).decode())); return n
def lay(kind, n, group=None, **p): L.append(dict(kind=kind, group=group, patch=dict(name=n, **p)))
def back(k): # one colour where the digits stand, darker towards the lower edge
    yy = np.mgrid[:514, :432][0]; return np.array(k['wall']) * (1 - .55 * np.clip((yy - 462) / 52, 0, 1) ** .8)[..., None] * np.ones((514, 432, 1))
def over(c, k): # glass: rim and depth inside, wall over all the rest of the canvas, glow that fades away
    a = np.pad(shape(c)[D], RIM); d = edt(a > .5) - edt(a <= .5); line = np.exp(-((d - 2.2) / 1.7) ** 2); r = np.clip(line + .55 * np.exp(-np.clip(d - 2, 0, None) / 5.5) * (d > 0), 0, 1) * a; w, h, rim = (np.array(k[n]) for n in ('wall', 'high', 'rim'))
    g = .50 * np.clip(G(a, 6) * 1.7, 0, 1) * np.clip((RIM - 1 + d) / 9, 0, 1); near = np.zeros_like(a); near[RIM - PAD:PAD - RIM, RIM - PAD:PAD - RIM] = 1; out = 1 - (1 - g) * (1 - near); col = (h * g[..., None] + w * ((1 - g) * near)[..., None]) / np.maximum(out, 1e-6)[..., None] # the wall lies under the glow
    A = r + out * (1 - a); C = (rim * r[..., None] + col * (out * (1 - a))[..., None]) / np.maximum(A, 1e-6)[..., None]; return np.dstack([C, np.clip(A, 0, 1)])
backs = [pic(f'back_{h}.png', back(LOOKS[n])) for h, n in enumerate(HU)]; plates, covers, O = {}, {}, {}
for h, n in enumerate(HU):
    for c in '0123456789': plates[h, c] = pic(f'digit_{h}_{c}.png', np.dstack([liquid(LOOKS[n]), shape(c)])[D]); O[h, c] = over(c, LOOKS[n]); covers[h, c] = pic(f'cover_{h}_{c}.png', O[h, c])
def rim(c): s = shape(c); q = s * (1 - G(binary_erosion(s > .5, iterations=4).astype(float), .6)); return np.dstack([np.broadcast_to(np.array([.86, .42, .16]), s.shape + (3,)), q])[D]
aod = [pic(f'aod_{c}.png', rim(c)) for c in '0123456789']
F = ImageFont.truetype(digits.paper.FONTS + 'Montserrat-Bold.ttf', 42); SPACE, GAP, TOP, FH = 1, 12, 459, 42; INK = (255, 232, 205)
def word(s, w=None, side='c', dim=1):
    x = [0]; [x.append(x[-1] + F.getlength(c) + SPACE) for c in s]; n = x[-1] - SPACE; w = w or round(n) + 2; k = tuple(int(v * dim) for v in INK); im = Image.new('RGBA', (w, FH), k + (0,)); d = ImageDraw.Draw(im); o = dict(r=w - n - 1, c=(w - n) / 2)[side]; [d.text((o + a, 36), c, k + (255,), font=F, anchor='ls') for c, a in zip(s, x)]; return im, n
DAYS = ['MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT', 'SUN']; wd = [word(s)[1] for s in DAYS]; WW = round(max(wd)) + 4; NW = round(max(F.getlength(c) for c in '0123456789')) + 2; row = np.mean(wd) + GAP + 2 * NW; DX = round(216 - row / 2 + np.mean(wd) + GAP); WX = DX - GAP - WW
dates = lambda t, dim: ([pic(f'{t}week_{i}.png', word(s, WW, 'r', dim)[0]) for i, s in enumerate(DAYS)], [pic(f'{t}day_{i}.png', word(str(i), NW, 'c', dim)[0]) for i in range(10)]); ND, AD = dates('', 1), dates('aod_', .55)
b = open(HERE + '/build/lava.glow', 'rb').read(); loop = b'LOOP' + b[4:]
def still(c): # for Dialcraft, which cannot read the movie: liquid, the wax after the waking, glass
    k = LOOKS[HU[0]]; v = wax(c, 1, SHOW + 40, balls(c, 1)); t = np.clip(v / .2, 0, 1)[..., None]; a = np.pad((liquid(k) * (1 - t) + ramp(v, k) * t)[D], ((RIM, RIM), (RIM, RIM), (0, 0))); m = np.pad(shape(c)[D], RIM)[..., None]; u = O[0, c]; A = u[..., 3:]; al = A + m * (1 - A); return np.dstack([(u[..., :3] * A + a * m * (1 - A)) / np.maximum(al, 1e-6), al])[RIM - PAD:PAD - RIM, RIM - PAD:PAD - RIM]
prev = [pic(f'preview_{c}__src.png', still(c)) for c in '0123456789']
lay('LOOP', 'Movie (played by the code)', 'gLive', loop='lava.loop', src='', x=0, y=0, w=432, h=514, show='aod'); lay('IMG', 'Wall', None, handle='back', src=backs[0], x=0, y=0, w=432, h=514, show='normal')
for i, c in enumerate('1009'): lay('IMG', f'Liquid {i + 1}', 'gDigits', handle=f'digit{i}', src=plates[0, c], x=PX[i] + X0, y=PY[i] + Y0, w=DW, h=DH, show='normal')
for n, part, j in (('Hour', 'hour', 0), ('Minute', 'minute', 2)):
    lay('IMG_TIME', f'{n} (preview only)', 'gLive', handle=part + 'Preview', part=part, images=prev, zero=1, space=QX[1] - QX[0] - QW, x=QX[j], y=QY[j], previewOnly=True, show='normal'); lay('IMG_TIME', f'{n} AOD', 'gAod', part=part, images=aod, zero=1, space=PX[1] - PX[0] - DW, x=PX[j] + X0, y=PY[j] + Y0, show='aod')
for i in range(4): lay('CANVAS', f'Wax {i + 1}', 'gLive', handle=f'glow{i}', x=QX[i], y=QY[i], w=QW, h=QH, show='normal')
for i, c in enumerate('1009'): lay('IMG', f'Glass {i + 1}', 'gDigits', handle=f'cover{i}', src=covers[0, c], x=QX[i] + PAD - RIM, y=QY[i] + PAD - RIM, w=DW + 2 * RIM, h=DH + 2 * RIM, show='normal')
for tag, (w, d), sh in ((' AOD', AD, 'aod'), ('', ND, 'normal')): g = 'gDateAod' if tag else 'gDate'; lay('IMG_WEEK', 'Weekday' + tag, g, images=w, x=WX, y=TOP, show=sh); lay('IMG_DATE', 'Day' + tag, g, part='day', images=d, zero=1, space=0, x=DX, y=TOP, show=sh)
data = dict(movie='lava.bin', hues=len(HU), x=QX, y=QY, w=QW, h=QH, dx=[PAD] * 4, dy=[PAD] * 4, mirror=1, pairs=1, stars=0, rim=RIM - PAD, round=LOOP, lead=[0] * 4, ways=[[0, 1, 2] if c in '012' else [0, 1] for c in '0123456789'])
code = open(SQ + 'lib/face-code.js').read()
for a, q in (("lgPlay.show(i, s[i], [i], 0, 0) && !all) lgPlay.places[i].jump = lgData.lead[i]; continue }", "lgPlay.show(i, s[i], lgData.ways[+s[i]], 0, 0)) lgPlay.places[i].wait = 0; continue }"), # any movie of this digit that no other place plays
             ("if (lgPlay) wait = lgPlay.step(); else wait = 250", "if (lgPlay) { wait = lgPlay.step(); if (lgCount === 1) lgLamps(true) } else wait = 250"), ("lgOn = true; lgCount = 0;", "lgLamps(!lgPlay); lgOn = true; lgCount = 0;"), # the liquid shows together with the first picture, never before it
             ("const lgStop = ", "const lgLamps = (on) => { for (let i = 0; i < 4; i++) W['digit' + i].setProperty(ui.prop.VISIBLE, on) }\nconst lgStop = ")): assert code.count(a) == 1, a; code = code.replace(a, q)
imports = open(HERE + '/../burning-timber/lib/face-imports.js').read().replace('createDrops, ', ''); imports = imports[:imports.index('function tfGlow')] + '\n' + open(SQ + 'lib/glow.js').read()
face = dict(images=images, layers=L, groups=dict(gDigits='Lamps', gLive='Living digits', gDate='Date', gAod='Digits AOD', gDateAod='Date AOD'), loop=base64.b64encode(loop).decode(), userImports=imports, userCode=code.replace('__DATA__', json.dumps(data, separators=(',', ':'))))
build = open(SQ + 'tools/face.py').read().split("build = '''")[1].split("'''")[0].replace('__MOVIE__', 'lava').replace('__FACE__', json.dumps(face)); B = HERE + '/build/face'; os.makedirs(B, exist_ok=True); os.makedirs(DEST, exist_ok=True)
base = dict(name='Lava Lamp', device='bip-max', language='en-US', description='Every digit is a lava lamp: the light comes up, wax climbs, stretches and melts together inside the glass, in other colours every time.', steps=[{'preset': 'bg'}, {'edit': 'Background', 'set': {'color': '#000000', 'show': 'both'}}, {'script': build}])
json.dump(dict(base, preview=B + '/still.png', previewAod=DEST + '/preview-aod.png', save=DEST, out=B + '/zeus', build=True), open(B + '/recipe.json', 'w')); run = dict(base, preview=B + '/app-running.png'); run['steps'] = base['steps'] + [{'script': "startCodeRun(); await new Promise((f) => setTimeout(f, 1500)); return 'running ' + String(!!codeRun)"}]; json.dump(run, open(B + '/recipe-run.json', 'w'))
kb = lambda t: sum(len(i['url']) for i in images if i['name'].startswith(t)) * 3 // 4096; print('walls', kb('back'), 'KB; glass', kb('cover'), 'KB; liquid', kb('digit_'), 'KB; movie', len(loop) // 1024, 'KB; date', WX, DX)
