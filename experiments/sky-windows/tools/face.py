"""recipe.json of Sky Windows: card, date, still skies, clouds (movie), digit windows, code. face.py <folder of the project>"""
import sys, os, io, json, base64; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(1, HERE + '/../../ink-windows/tools'); os.chdir(HERE + '/..')
import numpy as np; from PIL import Image, ImageDraw, ImageFont; from scipy.ndimage import gaussian_filter as G; import moods; from moods import CARD; from paper import mask, CW, CH, XS, YS, FONTS
images = []; L = []
def pic(name, a): im = a if isinstance(a, Image.Image) else Image.fromarray(np.clip(a, 0, 255).round().astype('uint8')); b = io.BytesIO(); im.save(b, 'PNG', optimize=True); images.append(dict(name=name, width=im.width, height=im.height, url='data:image/png;base64,' + base64.b64encode(b.getvalue()).decode())); return name
def lay(kind, name, group=None, **p): L.append(dict(kind=kind, group=group, patch=dict(name=name, **p)))
flat = lambda c, a: np.dstack([np.broadcast_to(np.array(c, float), a.shape + (3,)), a * 255])
def window(d): m = mask(d); sh = np.clip(1 - np.roll(G(m, 3), (2, 1), (0, 1)), 0, 1) * .4; return 1 - m * (1 - sh) # a soft shade of the card inside the edge
def outline(d): m = mask(d); return np.clip(m - np.clip((G(m, 2.6) - .78) / .18, 0, 1), 0, 1)
piece = [pic(f'window_{d}.png', flat(CARD, window(d))) for d in '0123456789']; aod = [pic(f'aod_{d}.png', flat((0, 0, 0), np.ones((CH, CW)))[..., :3] + outline(d)[..., None] * np.array([92, 142, 204])) for d in '0123456789']
card = pic('card.png', np.broadcast_to(np.array(CARD, float), (514, 432, 3)))
# skies: two parts (upper and lower row), and where there are stars four different ones
r = np.random.default_rng(8); STARS = []; sky = []
for _ in range(4):
    s = []
    while len(s) < 44:
        a, b = int(r.integers(8, 196)), int(r.integers(8, 166))
        if all(np.hypot(a - p[0], b - p[1]) > 13 for p in s): s.append((a, b, int(r.choice(3, p=[.5, .32, .18]))))
    STARS.append(s)
for k, m in enumerate(moods.SKIES):
    g = moods.gradient(m); row = []
    for i in range(4):
        y = YS[i // 2] - 26; p = np.repeat(g[y:y + CH, None], CW, 1); s = moods.STARRY.get(k)
        if s:
            for a, b, z in STARS[i]: n = 2 + (z == 2); q = p[a:a + n, b:b + n]; q[:] = q + (np.array([255, 255, 255]) - q) * s * (.45, .75, 1)[z]
        row.append(pic(f'sky_{k}_{i}.png', p) if s or i % 2 == 0 else row[i - 1])
    sky.append(row)
# date
F = ImageFont.truetype(FONTS + 'Montserrat-Bold.ttf', 43); SPACE, GAP, FH = 3, 13, 36; cap = -F.getbbox('H', anchor='ls')[1]; INK = (248, 232, 208)
def word(s, w=None, side='c', col=INK):
    x = [0]; [x.append(x[-1] + F.getlength(c) + SPACE) for c in s]; n = x[-1] - SPACE; w = w or round(n) + 2; im = Image.new('L', (w, FH)); d = ImageDraw.Draw(im); o = dict(r=w - n - 1, c=(w - n) / 2)[side]; [d.text((o + a, FH - 3), c, 255, font=F, anchor='ls') for c, a in zip(s, x)]; return flat(col, np.asarray(im) / 255.), n
DAYS = ['MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT', 'SUN']; wd = [word(s)[1] for s in DAYS]; WI = round(max(wd)) + 3; NW = round(max(F.getlength(c) for c in '0123456789')) + 1; right = np.mean([(NW + F.getlength(str(n % 10))) / 2 for n in range(1, 32)]); DX = round(216 - (NW + right - GAP - np.mean(wd)) / 2); DY = round((227 + 287) / 2 + cap / 2) - FH + 3
def dates(t, col): return [pic(f'{t}week_{i}.png', word(s, WI, 'r', col)[0]) for i, s in enumerate(DAYS)], [pic(f'{t}day_{i}.png', word(str(i), NW, 'c', col)[0]) for i in range(10)]
# the preview of Dialcraft cannot read the movie: the whole round in two sets of colours, one for warm hours. Never exported.
S = np.load('build/shown.npy'); WARM = [(moods.H(5, 45), moods.H(8, 10)), (moods.H(17, 35), moods.H(20, 20))]; film = {}
for tone, m, veil in (('cool', moods.H(12, 30), .92), ('warm', moods.H(18, 40), .9)):
    t = np.dstack([np.rint(moods.table(moods.mixed(m, 2)) / 17)[None] * 17, np.where(np.arange(16) > 3, 255 * veil, 0)[None]])[0].round().astype('uint8'); t[:4] = 0; P = []
    for n in range(S.shape[1]):
        f = np.zeros((462, 352), 'uint8'); [f.__setitem__(np.s_[YS[i // 2] - 26:YS[i // 2] - 26 + CH, XS[i % 2] - 40:XS[i % 2] - 40 + CW], S[i][n] // 17) for i in range(4)]
        im = Image.fromarray(f, 'P'); im.putpalette(t[:, :3].tobytes()); im.info['transparency'] = bytes(t[:, 3]); P.append(pic(f'preview_{tone}_{n}__src.png', im))
    film[tone] = P
lay('IMG', 'Card', 'gCard', src=card, x=0, y=0, w=432, h=514, show='normal')
for i in range(4): lay('IMG', f'Sky {i + 1}', 'gSky', handle=f'sky{i}', src=sky[6][i], x=XS[i % 2], y=YS[i // 2], w=CW, h=CH, show='normal')
lay('LOOP', 'Cloud movie (played by the code)', 'gClouds', loop='clouds.loop', src='', x=0, y=0, w=432, h=514, show='aod')
for tone in ('cool', 'warm'): lay('IMG_ANIM', f'Clouds, {tone} (preview only)', 'gClouds', handle='clouds' + tone.title(), frames=film[tone], fps=15, repeat=0, x=40, y=26, previewOnly=True, show='normal', visible=tone == 'cool')
for i in range(4): lay('CANVAS', f'Clouds {i + 1}', 'gClouds', handle=f'cloud{i}', x=XS[i % 2], y=YS[i // 2], w=CW, h=CH, show='normal')
for tag, pics, show in ((' AOD', aod, 'aod'), ('', piece, 'normal')):
    for n, part, y0 in (('Hour', 'hour', YS[0]), ('Minute', 'minute', YS[1])): lay('IMG_TIME', n + tag, 'gAod' if tag else 'gClock', part=part, images=pics, zero=1, space=0, x=XS[0], y=y0, show=show, **({} if tag else dict(handle=part)))
ND = dates('', INK)
for tag, (w, d), show in ((' AOD', dates('aod_', (120, 118, 116)), 'aod'), ('', ND, 'normal')):
    g = 'gDateAod' if tag else 'gDate'; h = (lambda k: {}) if tag else (lambda k: dict(handle=k)); lay('IMG_WEEK', 'Weekday' + tag, g, images=w, x=DX - GAP - WI + 1, y=DY, show=show, **h('week')); lay('IMG_DATE', 'Day' + tag, g, part='day', images=d, zero=1, space=0, x=DX, y=DY, show=show, **h('day'))
digits = {k: {k + '_startX': XS[0], k + '_startY': y0, k + '_zero': 1, k + '_space': 0, k + '_array': ['images/' + n for n in piece], k + '_follow': 0} for k, y0 in zip(('hour', 'minute'), YS)}
IM = lambda a: ['images/' + n for n in a]; WK, DY_ = ND
V = dict(date=dict(left=[GAP + w for w in wd], right=[NW + (NW + F.getlength(c)) / 2 for c in '0123456789'], back=GAP + WI - 1, week=dict(y=DY, week_en=IM(WK), week_tc=IM(WK), week_sc=IM(WK)), day=dict(day_startY=DY, day_zero=1, day_space=0, day_en_array=IM(DY_), day_sc_array=IM(DY_), day_tc_array=IM(DY_), day_follow=0, day_is_character=False)), keys=[[k[0], moods.table(k[2]).round().astype(int).ravel().tolist()] for k in moods.KEYS], change=moods.SWITCH, sky=[['images/' + n for n in s] for s in sky], stars=json.load(open('build/stars.json')), chance=.24, glow=[0xffffff, 0xcceeff, 0x99bbff, 0x7799ff], warm=WARM, digits=digits)
face = dict(images=images, layers=L, groups=dict(gCard='Card', gSky='Sky', gClouds='Clouds', gClock='Digit windows', gDate='Date', gAod='Clock AOD', gDateAod='Date AOD'), loop=base64.b64encode(open('assets/clouds.loop', 'rb').read()).decode(), userImports=open('lib/face-imports.js').read() + '\n' + open('lib/clouds.js').read(), userCode=open('lib/face-code.js').read().replace('__DATA__', json.dumps(V, separators=(',', ':'))))
build = '''const FACE = __FACE__; registerLoop('clouds.loop', FACE.loop); for (const im of FACE.images) project.images.push(im);
for (const l of FACE.layers) { const e = newElement(l.kind, l.patch); e.id = 'el_' + l.patch.name.toLowerCase().replace(/[^a-z0-9]+/g, '_'); e.group = l.group; project.elements.push(e) }
project.groups = Object.assign(project.groups || {}, FACE.groups); project.userImports = FACE.userImports; project.userCode = FACE.userCode; const t0 = performance.now(); await loadAllImages(); return 'pictures loaded in ' + Math.round(performance.now() - t0) + ' ms, layers ' + project.elements.length'''
out = os.path.abspath(sys.argv[1]); base = dict(name='Sky Windows', device='bip-max', language='en-US', description='The time is cut out of a dark card, and real clouds drift behind it under the sky of the hour.', steps=[{'script': build.replace('__FACE__', json.dumps(face))}], preview=os.path.abspath('build/still.png'))
json.dump(dict(base, previewAod=os.path.abspath("build/still-aod.png"), save=out, out=os.path.abspath('build/zeus'), build=True), open('build/recipe.json', 'w'))
watch = '''startCodeRun(); let n = 0, was = -1, gaps = [], last = performance.now(); const an = project.elements.find((e) => e.kind === 'IMG_ANIM' && e.visible !== false), end = last + 5000; const own = drawElement; const t0 = last; let cost = 0, draws = 0; const old = render; render = function () { const a = performance.now(); old(); cost += performance.now() - a; draws++ };
while (performance.now() < end) { await new Promise((f) => setTimeout(f, 4)); const f = Math.floor(animTick * an.fps / 30) % an.frames.length; if (f !== was) { const now = performance.now(); if (was >= 0) gaps.push(now - last); last = now; was = f; n++ } } render = old;
gaps.sort((a, b) => a - b); return 'running ' + !!codeRun + ' ' + an.name + ': ' + (n / 5).toFixed(1) + ' pictures a second, longest gap ' + Math.round(gaps[gaps.length - 1]) + ' ms, a drawing ' + (cost / draws).toFixed(1) + ' ms' '''
json.dump(dict(base, preview=os.path.abspath('build/app-running.png'), steps=base['steps'] + [{'script': watch}]), open('build/recipe-run.json', 'w'))
ink = lambda n: (lambda a: int(a.sum()))(np.asarray(Image.open(io.BytesIO(base64.b64decode(next(i for i in images if i['name'] == n)['url'].split(',')[1]))).convert('RGB')).max(-1) > 24)
print('date: capitals', cap, 'high, from y', DY + FH - 3 - cap, 'to', DY + FH - 3, '| x', round(DX - GAP - np.mean(wd)), 'to', round(DX + NW + right), '| skies', len(SKY_ := {n for s in sky for n in s}), '| preview pictures', 2 * S.shape[1], round(sum(len(i['url']) for i in images if '__src' in i['name']) * .75 / 1024), 'KB')
