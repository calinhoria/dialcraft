"""recipe.json of Dark Forest: still forest, card with the digits, date, movies, code. face.py <folder of the project>"""
import sys, os, io, json, base64, pickle; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); os.chdir(HERE + '/..')
import numpy as np; from PIL import Image, ImageDraw, ImageFont; from art import *; from paper import XS, YS, FONTS
images = []; L = []; SOLID = np.array([170, 152, 238.])
def pic(name, a, few=0):
    im = a if isinstance(a, Image.Image) else Image.fromarray(np.clip(a, 0, 255).round().astype('uint8')); im = im.quantize(few, dither=0) if few else im
    b = io.BytesIO(); im.save(b, 'PNG', optimize=True); images.append(dict(name=name, width=im.width, height=im.height, url='data:image/png;base64,' + base64.b64encode(b.getvalue()).decode())); return name
def lay(kind, name, group=None, **p): L.append(dict(kind=kind, group=group, patch=dict(name=name, **p)))
flat_ = lambda c, a: np.dstack([np.broadcast_to(np.array(c, float), a.shape + (3,)), a * 255])
def window(c, see): d = dist(c); out = np.clip(.5 - d, 0, 1); rim = np.clip(d + .5, 0, 1) * np.clip(2.5 - d, 0, 1) * see; a = out + rim; return np.dstack([SOLID * (rim / np.maximum(a, 1e-6))[..., None], a * 255])
def outline(c): d = dist(c); return np.clip(d + .5, 0, 1) * np.clip(2.3 - d, 0, 1)
piece = [pic(f'window_{c}.png', window(c, 1)) for c in '0123456789']; [pic(f'glass_{c}.png', window(c, .38)) for c in '0123456789']; aod = [pic(f'aod_{c}.png', outline(c)[..., None] * np.array([112, 98, 168.])) for c in '0123456789']
scene = {n: pic(f'scene_{n}.png', board(f), 0 if n == 'night' else 128) for n, f in STILLS.items()}; [pic(f'trees_{i}.png', flat_(INK, NEAR[i])) for i in range(4)]
# date
F = ImageFont.truetype(FONTS + 'Montserrat-Bold.ttf', 43); SPACE, GAP, FH = 3, 13, 36; cap = -F.getbbox('H', anchor='ls')[1]; VIOLET = (176, 164, 214)
def word(s, w=None, side='c', col=VIOLET):
    x = [0]; [x.append(x[-1] + F.getlength(c) + SPACE) for c in s]; n = x[-1] - SPACE; w = w or round(n) + 2; im = Image.new('L', (w, FH)); d = ImageDraw.Draw(im); o = dict(r=w - n - 1, c=(w - n) / 2)[side]; [d.text((o + a, FH - 3), c, 255, font=F, anchor='ls') for c, a in zip(s, x)]; return flat_(col, np.asarray(im) / 255.), n
DAYS = ['MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT', 'SUN']; wd = [word(s)[1] for s in DAYS]; WI = round(max(wd)) + 3; NW = round(max(F.getlength(c) for c in '0123456789')) + 1; right = np.mean([(NW + F.getlength(str(n % 10))) / 2 for n in range(1, 32)]); DX = round(216 - (NW + right - GAP - np.mean(wd)) / 2); DY = round((227 + 287) / 2 + cap / 2) - FH + 3
def dates(t, col): return [pic(f'{t}week_{i}.png', word(s, WI, 'r', col)[0]) for i, s in enumerate(DAYS)], [pic(f'{t}day_{i}.png', word(str(i), NW, 'c', col)[0]) for i in range(10)]
# ---- the preview of Dialcraft cannot read the movies: the same events for 10:09, behind the card, and the claw in front of it. Never exported.
R = pickle.load(open('build/movies.pkl', 'rb')); SPOT = json.load(open('build/spots.json')); T, N = '1009', 246; cv = [np.zeros((CH, CW, 4), 'uint8') for _ in range(4)]; run = [None] * 4; names = {}; film, claws = [], []
sp = [SPOT[f'{i}{c}'] for i, c in enumerate(T)]; e = lambda i, n, j=0: (i, n, *sp[i]['eyes'][n][j]); g = sp[2]['fig']['beast']; d9 = next((k for k in sp[3]['claws'] if k[0] == 'd'), sp[3]['claws'][0]); ALL = (0, 1, 2, 3); HEAD = round(head('beast_far') - CY)
# three of the shows of the face, one after the other: the hunt, the watchers, the claws
far = lambda i=2: (i, 'beast_far', g[0], g[1]); near = (2, 'beast_near', g[4], g[5]); bolt = (1, sp[1]['bolt'][0], sp[1]['bolt'][1], 0)
CUE = {9: [bolt], 10: [far()], **{19 + 5 * j: [(i, 'run' + T[i], 0, 0)] for j, i in enumerate((1, 3, 2, 0))}, 43: [(2, 'stare', g[0], g[1] + HEAD)], 57: [near], 86: [e(0, 'y15')], 90: [e(1, 'y15')], 94: [e(2, 'y15')], 98: [e(3, 'r14')], 123: [bolt], 124: [far()], 160: [(3, 'claw_' + d9[0], *d9[1:])], 198: [near]}
ENDS = {14: ALL, 65: ALL, 123: ALL, 128: ALL, 206: (2,)}
SKY = {4: 'far1', 6: 'far2', 7: 'night', 180: 'far1', 182: 'far2', 183: 'night'}
for k in (10, 124): SKY.update({k: 'lit', k + 4: 'glow2', k + 6: 'glow3', k + 8: 'night'})
for k in (57, 198): SKY.update({k: 'weak', k + 8: 'glow1', k + 10: 'glow2', k + 12: 'glow3', k + 14: 'night'})
now = 'night'; B = {n: np.asarray(board(f)) for n, f in STILLS.items()}; TREES = np.zeros((462, 352, 1))
for i in range(4): TREES[(i // 2) * 256:(i // 2) * 256 + CH, (i % 2) * 176:(i % 2) * 176 + CW] = NEAR[i][..., None]
claw_box = None; blank = Image.new('P', (80, 80)); blank.putpalette([0, 0, 0]); blank.info['transparency'] = 0; cx, cy = XS[1] + CX + d9[1] - 40, YS[1] + CY + d9[2] - 40
for k in range(N):
    now = SKY.get(k, now)
    for i in ENDS.get(k, ()): run[i] = None; cv[i].fill(0)
    for i, n, dx, dy in CUE.get(k, []): run[i] = [n, 0, dx, dy]; cv[i][:] = 0
    for i in range(4):
        r = run[i]
        if not r: continue
        if r[1] >= len(R[r[0]]):
            if r[0][0] != 'b': run[i] = None; cv[i][:] = 0
            continue
        for x, y, x2, y2, c in R[r[0]][r[1]]: a, b, x2, y2 = max(0, x + r[2]), max(0, y + r[3]), min(CW, x2 + r[2]), min(CH, y2 + r[3]); cv[i][b:max(b, y2), a:max(a, x2)] = 0 if c is None else (*c, 255)
        r[1] += 1
    o = np.zeros((462, 352, 4), 'uint8'); [o.__setitem__(np.s_[(i // 2) * 256:(i // 2) * 256 + CH, (i % 2) * 176:(i % 2) * 176 + CW], cv[i]) for i in range(4)]; hand = bool(run[3]) and run[3][0].startswith('claw'); h = o[cy - 26:cy + 54, cx - 40:cx + 40].copy()
    if hand: o[256:, 176:] = 0
    key = now.encode() + o.tobytes(); hk = h.tobytes() if hand else b''
    if key not in names: p = np.where(o[..., 3:] > 0, o[..., :3] * (1 - TREES) + INK * TREES, B[now]); names[key] = pic(f'preview_scene_{k}__src.png', p, 64)
    if hk not in names: names[hk] = pic(f'preview_claw_{k}__src.png', h if hand else blank)
    film.append(names[key]); claws.append(names[hk])
lay('IMG', 'Forest', 'gForest', handle='scene', src=scene['night'], x=XS[0], y=YS[0], w=352, h=462, show='normal')
lay('LOOP', 'Movies (played by the code)', 'gForest', loop='dark.loop', src='', x=0, y=0, w=432, h=514, show='aod')
lay('IMG_ANIM', 'Events behind the digits (preview only)', 'gForest', handle='filmScene', frames=film, fps=15, repeat=0, x=XS[0], y=YS[0], previewOnly=True, show='normal')
for tag, pics, show in ((' AOD', aod, 'aod'), ('', piece, 'normal')):
    for n, part, y0 in (('Minute', 'minute', YS[1]), ('Hour', 'hour', YS[0])): lay('IMG_TIME', n + tag, 'gAod' if tag else 'gClock', part=part, images=pics, zero=1, space=0, x=XS[0], y=y0, show=show)
lay('IMG_ANIM', 'Claw (preview only)', 'gClock', handle='filmClaw', frames=claws, fps=15, repeat=0, x=cx, y=cy, previewOnly=True, show='normal')
ND = dates('', VIOLET)
for tag, (w, d), show in ((' AOD', dates('aod_', (118, 118, 120)), 'aod'), ('', ND, 'normal')):
    grp = 'gDateAod' if tag else 'gDate'; h = (lambda k: {}) if tag else (lambda k: dict(handle=k)); lay('IMG_WEEK', 'Weekday' + tag, grp, images=w, x=DX - GAP - WI + 1, y=DY, show=show, **h('week')); lay('IMG_DATE', 'Day' + tag, grp, part='day', images=d, zero=1, space=0, x=DX, y=DY, show=show, **h('day'))
IM = lambda a: ['images/' + n for n in a]; WK, DY_ = ND; spots = {}
for k, s in SPOT.items(): b, t = s['fig']['beast'], s['fig']['tall']; spots[k] = dict(eyes=[[n, *p] for n, v in s['eyes'].items() if n not in ('pd', 'pu', 'pr', 'pl') for p in v], peek=[[n, *p] for n, v in s['eyes'].items() if n in ('pd', 'pu', 'pr', 'pl') for p in v], claws=s['claws'], fig=dict(beast=[b[0], b[1], b[4], b[5]], tall=[t[0], t[1], t[4], t[5]], who=s['fig']['who']), bolt=s['bolt'])
V_ = dict(date=dict(left=[GAP + w for w in wd], right=[NW + (NW + F.getlength(c)) / 2 for c in '0123456789'], back=GAP + WI - 1, week=dict(y=DY, week_en=IM(WK), week_tc=IM(WK), week_sc=IM(WK)), day=dict(day_startY=DY, day_zero=1, day_space=0, day_en_array=IM(DY_), day_sc_array=IM(DY_), day_tc_array=IM(DY_), day_follow=0, day_is_character=False)), head=HEAD, spots=spots)
face = dict(images=images, layers=L, groups=dict(gForest='Forest', gClock='Clock', gDate='Date', gAod='Clock AOD', gDateAod='Date AOD'), loop=base64.b64encode(open('assets/dark.loop', 'rb').read()).decode(), userImports=open('lib/face-imports.js').read(), userCode=open('lib/face-code.js').read().replace('__DATA__', json.dumps(V_, separators=(',', ':'), default=int)))
build = '''const FACE = __FACE__; registerLoop('dark.loop', FACE.loop); for (const im of FACE.images) project.images.push(im);
for (const l of FACE.layers) { const e = newElement(l.kind, l.patch); e.id = 'el_' + l.patch.name.toLowerCase().replace(/[^a-z0-9]+/g, '_'); e.group = l.group; project.elements.push(e) }
project.groups = Object.assign(project.groups || {}, FACE.groups); project.userImports = FACE.userImports; project.userCode = FACE.userCode; const t0 = performance.now(); await loadAllImages(); return 'pictures loaded in ' + Math.round(performance.now() - t0) + ' ms, layers ' + project.elements.length'''
out = os.path.abspath(sys.argv[1]); base = dict(name='Dark Forest', device='bip-max', language='en-US', description='The digits are windows into a forest at night. Every time you look, something else happens in there, and it is over within five seconds.', steps=[{'script': build.replace('__FACE__', json.dumps(face))}], preview=os.path.abspath('build/still.png'))
json.dump(dict(base, previewAod=os.path.abspath('build/still-aod.png'), save=out, out=os.path.abspath('build/zeus'), build=True), open('build/recipe.json', 'w'))
watch = '''__RUN__; let n = 0, was = -1, gaps = [], last = performance.now(); const an = project.elements.find((e) => e.kind === 'IMG_ANIM' && e.visible !== false), end = last + 5000; let cost = 0, draws = 0; const old = render; render = function () { const a = performance.now(); old(); cost += performance.now() - a; draws++ };
while (performance.now() < end) { await new Promise((f) => setTimeout(f, 4)); const f = Math.floor(animTick * an.fps / 30) % an.frames.length; if (f !== was) { const now = performance.now(); if (was >= 0) gaps.push(now - last); last = now; was = f; n++ } } render = old;
gaps.sort((a, b) => a - b); return 'running ' + !!codeRun + ' ' + an.name + ': ' + (n / 5).toFixed(1) + ' pictures a second, longest gap ' + Math.round(gaps[gaps.length - 1]) + ' ms, a drawing ' + (cost / draws).toFixed(1) + ' ms' '''
for tag, r in (('run', 'startCodeRun()'), ('plain', '0')): json.dump(dict(base, preview=os.path.abspath(f'build/app-{tag}.png'), steps=base['steps'] + [{'script': watch.replace('__RUN__', r)}]), open(f'build/recipe-{tag}.json', 'w'))
lin = lambda v: np.where(np.asarray(v) / 255 <= .04045, np.asarray(v) / 255 / 12.92, ((np.asarray(v) / 255 + .055) / 1.055) ** 2.4); con = lambda c: round(float((lin(c) @ np.array([.2126, .7152, .0722]) + .05) / .05), 2)
print('contrast with the black card: line', con(SOLID), '| forest at night, mean', con(B['night'][:206].reshape(-1, 3).mean(0)), 'brightest', con((51, 34, 102)), '| lit', con(B['lit'][:206].reshape(-1, 3).mean(0)), '| date', con(VIOLET), '| always-on line', con((112, 98, 168)))
k = lambda p: round(sum(len(i['url']) for i in images if p(i['name'])) * .75 / 1024); print('date: capitals', cap, 'high, from y', DY + FH - 3 - cap, 'to', DY + FH - 3, '| preview pictures', sum('__src' in i['name'] for i in images), k(lambda n: '__src' in n), 'KB | pictures of the face', sum('__src' not in i['name'] for i in images), k(lambda n: '__src' not in n), 'KB, scenes', k(lambda n: n.startswith('scene')))
