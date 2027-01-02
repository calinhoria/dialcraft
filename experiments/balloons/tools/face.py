"""face.py <folder of the project> -> build/face/recipe.json for tools/face-cli.js: party wall, still balloons (stand-ins), preview balloons, always-on outlines, date on the tablecloth, little pictures of the shows, movie, code"""
import sys, os; DEST = os.path.abspath(sys.argv[1]); sys.argv = ['balloons-face.py']
import json, base64; from balloon import *; import kit; from kit import pic, lay, L as LAYERS, images; from PIL import Image, ImageDraw, ImageFont; SQ = HERE + '/../square-digits/'; HN = list(HUES)
W8 = Image.fromarray((wall() * 255).round().clip(0, 255).astype('uint8')); back = pic('back.png', W8.quantize(palette=W8.quantize(256, method=Image.Quantize.MAXCOVERAGE, kmeans=4), dither=Image.Dither.FLOYDSTEINBERG)); NORMAL = ['yellow', 'pink', 'turquoise', 'orange']; PRT = [False, True, True, False]
still = {(p, c): pic(f'digit_p{p}_{c}.png', cut(c, p, NORMAL[p], PRT[p])[:CH if p < 2 else None], 128) for p, c in JOBS}
def box(c, p, hue, pr): x, y = LEFT[p] - X[p] - 4, TOP[p] - Y[p] - 4; return cut(c, p, hue, pr, False)[y:y + 200, x:x + 168]
prev = {k: [pic(f'preview_{k}_{c}__src.png', box(c, p, hue, pr)) for c in '0123456789'] for k, p, hue, pr in (('hour', 0, 'yellow', True), ('minute', 2, 'turquoise', False))}
def rim(c, k): s = Skin(c); m = s.at(1.)[0]; m = np.pad(cv2.resize(m, (PW, PH), interpolation=cv2.INTER_AREA), 4)[PY:PY + 200, PX:PX + 168]; q = np.clip(m - cv2.erode(cv2.GaussianBlur(m, (0, 0), .6), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))), 0, 1); return np.dstack([np.broadcast_to(np.array(k), m.shape + (3,)), q])
aod = {k: [pic(f'aod_{k}_{c}.png', rim(c, col)) for c in '0123456789'] for k, col in (('hour', (.86, .42, .62)), ('minute', (.30, .66, .72)))}
F = ImageFont.truetype(digits.paper.FONTS + 'Montserrat-Bold.ttf', 25); SPACE, GAP, TOPY, FH = 2, 9, 474, 30
def word(s, w=None, side='c', ink=(255, 244, 232)):
    x = [0]; [x.append(x[-1] + F.getlength(c) + SPACE) for c in s]; n = x[-1] - SPACE; w = w or round(n) + 2; im = Image.new('RGBA', (w, FH), ink + (0,)); d = ImageDraw.Draw(im); o = dict(r=w - n - 1, c=(w - n) / 2)[side]; [d.text((o + a, 24), c, ink + (255,), font=F, anchor='ls') for c, a in zip(s, x)]; return im, n
DAYS = ['MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT', 'SUN']; wd = [word(s)[1] for s in DAYS]; WW = round(max(wd)) + 4; NW = round(max(F.getlength(c) for c in '0123456789')) + 2; row = np.mean(wd) + GAP + 2 * NW; DX = round(214 - row / 2 + np.mean(wd) + GAP); WX = DX - GAP - WW
dates = {t: ([pic(f'{t}week_{i}.png', word(s, WW, 'r', k)[0]) for i, s in enumerate(DAYS)], [pic(f'{t}day_{i}.png', word(str(i), NW, 'c', k)[0]) for i in range(10)]) for t, k in (('', (255, 244, 232)), ('aod_', (150, 140, 134)))}
# ---- the small shows
big = lambda w, h: (np.mgrid[:h * 4, :w * 4].astype('float32') + .5)[::-1] / 4; small = lambda a, w, h: cv2.resize(a.astype('float32'), (w, h), interpolation=cv2.INTER_AREA)
def rgba(k, m, w, h): a = small(m, w, h); c = small(np.broadcast_to(k, m.shape + (3,)) * m[..., None], w, h); return np.dstack([c / np.maximum(a, 1e-4)[..., None], a])
CONF = ['pink', 'turquoise', 'yellow', 'royal', 'lime', 'orange']; MINI = ['orange', 'lilac', 'lime', 'pink', 'yellow']
for i, h in enumerate(CONF):
    for f in range(3): x, y = big(14, 14); t = [.3, 1.2, 2.3][f]; u, v = (x - 7) * np.cos(t) + (y - 7) * np.sin(t), -(x - 7) * np.sin(t) + (y - 7) * np.cos(t); m = ((np.abs(u) < 5.2) & (np.abs(v) < [3.6, 1.5, 2.8][f])) if i % 2 else ((u / 5) ** 2 + (v / [5, 1.8, 3.6][f]) ** 2 < 1); pic(f'confetti_{i}_{f}.png', rgba(np.array(HUES[h]) * [1, .8, .92][f], m, 14, 14))
for i, h in enumerate(MINI): # a round balloon with a curled ribbon
    x, y = big(34, 76); ny = (y - 19) / np.where(y > 19, 20, 18); nx = (x - 17) / (15.5 * np.where(y > 19, 1 - .22 * np.clip((y - 19) / 20, 0, 1) ** 2, 1)); r2 = nx ** 2 + ny ** 2; m = (r2 < 1) | ((y > 37) & (y < 42) & (np.abs(x - 17) < 1 + (y - 37) * .6)); z = np.sqrt((1 - r2).clip(0, 1)); rgb = ramp(np.where(r2 < 1, light(nx * .95, ny * .95, 0), .35), HUES[h]); t = (y - 42) / 34; rib = (y >= 41) & (np.abs(x - 17 - 4.5 * np.sin(t * 11) * np.clip(t * 3, 0, 1)) < 1.1); rgb = np.where(rib[..., None], np.array(HUES[h]) * .8, rgb); pic(f'mini_{i}.png', rgba(rgb, m | rib, 34, 76))
for i, k in enumerate((.35, .7, 1.)): v, u = np.mgrid[-13:14, -13:14].astype('float32'); s = np.exp(-np.abs(u) / (.7 + k * .6) - np.abs(v) / (4.2 * k + .1)) + np.exp(-np.abs(v) / (.7 + k * .6) - np.abs(u) / (4.2 * k + .1)) + .8 * np.exp(-(u ** 2 + v ** 2) / (5 * k)); pic(f'star_{i}.png', np.dstack([np.ones((27, 27, 3)), np.clip(s * 1.2, 0, 1) * (np.hypot(u, v) < 13)]))
spots = {}
for c in '0123456789':
    s = Skin(c); cov, nx, ny = s.at(1.); t = light(nx, ny, 0) * (s.sd > 9); sp = []; o = cv2.resize(t, (PW, PH), interpolation=cv2.INTER_AREA)
    for _ in range(9): y, x = np.unravel_index(o.argmax(), o.shape); sp += [int(x) - PX, int(y) - PY]; yy, xx = np.mgrid[:PH, :PW]; o = np.where(np.hypot(yy - y, xx - x) < 22, 0, o)
    spots[c] = sp
# ---- layers, from the bottom to the top
b = open(HERE + '/build/balloons.bin', 'rb').read(); loop = b'LOOP' + b[4:]
lay('LOOP', 'Movie (played by the code)', 'gLive', loop='balloons.loop', src='', x=0, y=0, w=432, h=514, show='aod'); lay('IMG', 'Party wall', None, handle='back', src=back, x=0, y=0, w=432, h=514, show='normal')
sh = np.zeros((514 * 2, 432 * 2), 'float32'); [cv2.line(sh, (round(TIE[i % 2][0] * 2), TIE[0][1] * 2), (round((LEFT[i] + 80) * 2) if i > 1 else TIE[i][0] * 2, (TOP[i] + DH + (36 if i < 2 else 8)) * 2), 1., 4, cv2.LINE_AA) for i in range(4)]; lay('IMG', 'Strings (preview only)', 'gLive', src=pic('strings__src.png', rgba(STRING, np.repeat(np.repeat(sh, 2, 0), 2, 1), 432, 514)), x=0, y=0, w=432, h=514, previewOnly=True, show='normal')
for i, c in enumerate('1009'): lay('IMG', f'Digit {i + 1}', 'gDigits', handle=f'digit{i}', src=still[i, c], x=X[i], y=Y[i], w=CW, h=CH if i < 2 else H[i], show='normal')
for n, part, j in (('Hour', 'hour', 0), ('Minute', 'minute', 2)):
    o = dict(part=part, zero=1, space=LEFT[1] - LEFT[0] - 168, x=LEFT[j] - 4, y=TOP[j] - 4); lay('IMG_TIME', f'{n} (preview only)', 'gLive', handle=part + 'Preview', images=prev[part], previewOnly=True, show='normal', **o); lay('IMG_TIME', f'{n} AOD', 'gAod', images=aod[part], show='aod', **o)
for i in range(4): lay('CANVAS', f'Balloon {i + 1}', 'gLive', handle=f'sky{i}', x=X[i], y=Y[i], w=CW, h=H[i], show='normal')
for tag, k, show in ((' AOD', 'aod_', 'aod'), ('', '', 'normal')): g = 'gDateAod' if tag else 'gDate'; lay('IMG_WEEK', 'Weekday' + tag, g, images=dates[k][0], x=WX, y=TOPY, show=show); lay('IMG_DATE', 'Day' + tag, g, part='day', images=dates[k][1], zero=1, space=0, x=DX, y=TOPY, show=show)
data = dict(x=X, y=Y, w=CW, h=H, left=LEFT, top=TOP, hues=len(HN), red=HN.index('red'), pink=HN.index('pink'), fx=10, party=32, confetti=len(CONF), minis=len(MINI), gifts=[TIE[0][0] - 7, TIE[0][1] - 10, TIE[1][0] - 7], spots=spots, prints=[True] * 4)
imports = open(HERE + '/../burning-timber/lib/face-imports.js').read().replace('createDrops, ', ''); imports = imports[:imports.index('function tfGlow')] + '\n' + open(HERE + '/lib/balloons.js').read()
face = dict(images=images, layers=LAYERS, groups=dict(gDigits='Balloons standing still', gLive='Living balloons', gDate='Date', gAod='Digits AOD', gDateAod='Date AOD'), loop=base64.b64encode(loop).decode(), userImports=imports, userCode=open(HERE + '/lib/face-code.js').read().replace('__DATA__', json.dumps(data, separators=(',', ':'))))
build = open(SQ + 'tools/face.py').read().split("build = '''")[1].split("'''")[0].replace('__MOVIE__', 'balloons').replace('__FACE__', json.dumps(face)); B = HERE + '/build/face'; os.makedirs(B, exist_ok=True); os.makedirs(DEST, exist_ok=True)
base = dict(name='Balloon Digits', device='bip-max', language='en-US', description='Party balloons come up from below, fill and float as the time, on strings tied to two gifts: other colours, dots and stars at every waking.', steps=[{'preset': 'bg'}, {'edit': 'Background', 'set': {'color': '#000000', 'show': 'both'}}, {'script': build}])
json.dump(dict(base, preview=B + '/still.png', previewAod=DEST + '/preview-aod.png', save=DEST, out=B + '/zeus', build=True), open(B + '/recipe.json', 'w')); run = dict(base, preview=B + '/app-running.png'); run['steps'] = base['steps'] + [{'script': "startCodeRun(); await new Promise((f) => setTimeout(f, 1500)); return 'running ' + String(!!codeRun)"}]; json.dump(run, open(B + '/recipe-run.json', 'w'))
kb = lambda t: sum(len(i['url']) for i in images if i['name'].startswith(t)) * 3 // 4096; print('wall', kb('back'), 'KB; still balloons', kb('digit_'), 'KB; movie', len(loop) // 1024, 'KB; everything', sum(len(i['url']) for i in images if '__src' not in i['name']) * 3 // 4096 + len(loop) // 1024, 'KB; date', WX, DX)
