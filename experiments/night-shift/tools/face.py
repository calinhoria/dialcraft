"""recipe.json of the Village face: houses, sign, always-on picture, people, code. face.py <folder of the project>"""
import sys, os, io, json, base64; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import numpy as np
from PIL import Image, ImageDraw, ImageFont; from scipy.ndimage import gaussian_filter as G, binary_erosion; import night, village; from village import CW, CH
X, Y = [40, 216], [4, 266]; images = []; L = []; FONT = '../../assets/fonts/Montserrat-Bold.ttf'
if not os.path.exists(FONT): sys.path.insert(0, '../ink-windows/tools'); import paper; FONT = paper.FONTS + 'Montserrat-Bold.ttf'
def pic(name, a): im = a if isinstance(a, Image.Image) else Image.fromarray((np.clip(a, 0, 1) * 255).round().astype('uint8')); b = io.BytesIO(); im.save(b, 'PNG'); images.append(dict(name=name, width=im.width, height=im.height, url='data:image/png;base64,' + base64.b64encode(b.getvalue()).decode())); return name
def lay(kind, name, group=None, **p): L.append(dict(kind=kind, group=group, patch=dict(name=name, **p)))
def over(q, s, x, y): # premultiplied picture with its foot at x, y
    h, w = s.shape[:2]; a, b = y - h, round(x - w / 2); z = q[max(0, a):y, max(0, b):b + w]; s = s[max(0, -a):, max(0, -b):][:z.shape[0], :z.shape[1]]; z[:] = z * (1 - s[..., 3:]) + s
def plain(s): return np.dstack([np.where(s[..., 3:] > .01, s[..., :3] / np.maximum(s[..., 3:], .01), 0), s[..., 3]]) # premultiplied -> normal
# people
ROWS = ['walk', 'climb', 'dance', 'cat', 'cello']; S = dict(zip(ROWS, night.sprites([48, 46, 54, 23, 50]))); sheet = {}
for k, row in S.items():
    w, h = max(s.shape[1] for s in row), max(s.shape[0] for s in row); r, l = [], []
    for i, s in enumerate(row):
        c = np.zeros((h, w, 4)); x = (w - s.shape[1]) // 2; c[h - s.shape[0]:, x:x + s.shape[1]] = s; r.append('images/' + pic(f'{k}_{i}.png', plain(c)))
        if k in ('walk', 'cat', 'climb'): l.append('images/' + pic(f'{k}_l{i}.png', plain(c[:, ::-1])))
    sheet[k] = dict(r=r, l=l, w=w, h=h)
# houses
big, aod, show, digits = [], [], [], {}
WHITE, SHADE = (238, 238, 255), (170, 187, 238)
for v, c in enumerate(village.cells()):
    p = c['pic']; big.append(pic(f'house_{v}.png', p)); caps, cx = village.caps(c, v); rooms = village.rooms(c, v); folk = village.folk(c, v); digits[str(v)] = dict(folk=folk, rooms=rooms, caps=caps, chimney=cx, top=c['top'])
    area = [sum(r[k + 2] * r[k + 3] for k in range(0, len(r), 4)) for r in rooms]; lit = np.zeros((CH, CW)); r = rooms[int(np.argmin(area))]
    for k in range(0, len(r), 4): lit[r[k + 1]:r[k + 1] + r[k + 3], r[k]:r[k] + r[k + 2]] = 1
    inner = np.zeros((CH, CW)); 
    for r in rooms:
        for k in range(0, len(r), 4): inner[r[k + 1]:r[k + 1] + r[k + 3], r[k]:r[k] + r[k + 2]] = 1
    lum = G((p[..., 0] + p[..., 1] * 1.5) * lit, 3); ly, lx = np.unravel_index(lum.argmax(), lum.shape); yy, xx = np.mgrid[:CH, :CW]; glow = np.exp(-((xx - lx) ** 2 + (yy - ly - 8) ** 2) / 24 ** 2); solid = p[..., 3] > .5; edge = G((solid & ~binary_erosion(solid, iterations=3)).astype(float), .6); gain = np.clip(.5 * edge + .8 * G(lit, 1) * glow, 0, 1)[..., None]; aod.append(pic(f'aod_{v}.png', p[..., :3] * p[..., 3:] * gain)) # always-on: dim walls, one lamp left on
    q = np.zeros((CH, CW, 4)) # only for the preview in Dialcraft while the code is not running: people at home, snow on the roof
    for l in caps[:6]:
        for k in range(0, len(l), 4): q[l[k + 1], l[k]:l[k] + l[k + 2]] = [*(np.array([WHITE, SHADE][l[k + 3]]) / 255), 1]
    q *= 1 - p[..., 3:]
    for j, f in enumerate(folk):
        if f[0] in ('walk', 'cat'): over(q, S[f[0]][1][:, ::-1] if j % 2 else S[f[0]][1], round(f[1] + (f[2] - f[1]) * (.3 if j % 2 else .7)), f[3])
        elif f[0] == 'climb': over(q, S['climb'][2], f[1], round((f[2] + f[3]) / 2))
        else: over(q, S[f[0]][1], f[1], f[2])
    show.append(pic(f'preview_home_{v}__src.png', plain(q)))
# sign: weekday and day, each in the middle of its own half
F = ImageFont.truetype(FONT, 23); SW, SH, LW = 124, 27, 74; SX, SY = 216 - SW // 2, 238
def text(s, w, col): im = Image.new('RGBA', (w, SH), col + (0,)); d = ImageDraw.Draw(im); n = sum(F.getlength(c) for c in s) + 1.5 * (len(s) - 1); x = (w - n) / 2; [(d.text((x + sum(F.getlength(a) + 1.5 for a in s[:i]), 22), c, col + (255,), font=F, anchor='ls')) for i, c in enumerate(s)]; return im
def board(line): k = 4; im = Image.new('RGBA', (SW * k, SH * k), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.rounded_rectangle((3, 3, SW * k - 4, SH * k - 4), 8 * k, fill=(18, 10, 30, 255) if line[0] > 150 else (0, 0, 0, 255), outline=line + (255,), width=6); d.line((LW * k, 5 * k, LW * k, (SH - 5) * k), fill=line + (255,), width=5); return im.resize((SW, SH), Image.LANCZOS)
DAYS = ['MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT', 'SUN']; DW = 17; DX = SX + LW + (SW - LW) // 2 - DW - 1
def sign(tag, line, col): return pic(f'{tag}sign.png', board(line)), [pic(f'{tag}week_{i}.png', text(s, LW, col)) for i, s in enumerate(DAYS)], [pic(f'{tag}day_{i}.png', text(str(i), DW, col)) for i in range(10)]
NS, AS = sign('', (255, 112, 96), (255, 214, 150)), sign('aod_', (96, 46, 40), (130, 108, 78))
flakes = Image.new('RGBA', (432, 514), (0, 0, 0, 0)); d = ImageDraw.Draw(flakes); R = np.random.default_rng(4); [d.rectangle((x, y, x + i % 3, y + i % 3), fill=[(119, 136, 187), (170, 187, 238), (221, 238, 255)][i % 3] + (255,)) for i in range(34) for x, y in [(int(R.integers(2, 428)), int(R.integers(2, 508)))]]
lay('IMG', 'Snowflakes (preview only)', 'gHouses', src=pic('preview_flakes__src.png', flakes), x=0, y=0, w=432, h=514, previewOnly=True, show='normal')
lay('CANVAS', 'Sky: snow and smoke', 'gHouses', handle='sky', x=0, y=0, w=432, h=514, show='normal'); lay('CANVAS', 'Snow on the roofs', 'gHouses', handle='caps', x=0, y=0, w=432, h=514, show='normal')
for tag, pics, sh in ((' AOD', aod, 'aod'), ('', big, 'normal')):
    for n, part, y in (('Hour', 'hour', Y[0]), ('Minute', 'minute', Y[1])): lay('IMG_TIME', n + tag, 'gAod' if tag else 'gHouses', part=part, images=pics, zero=1, space=0, x=X[0], y=y, show=sh, **({} if tag else dict(handle=part)))
for n, part, y in (('Hour', 'hour', Y[0]), ('Minute', 'minute', Y[1])): lay('IMG_TIME', f'{n} people (preview only)', 'gHouses', part=part, images=show, zero=1, space=0, x=X[0], y=y, previewOnly=True, show='normal')
for tag, (b, w, dd), sh in ((' AOD', AS, 'aod'), ('', NS, 'normal')):
    g = 'gSignAod' if tag else 'gSign'; h = (lambda k: {}) if tag else (lambda k: dict(handle=k)); lay('IMG', 'Sign' + tag, g, src=b, x=SX, y=SY, w=SW, h=SH, show=sh, **h('sign')); lay('IMG_WEEK', 'Weekday' + tag, g, images=w, x=SX, y=SY, show=sh, **h('week')); lay('IMG_DATE', 'Day' + tag, g, part='day', images=dd, zero=1, space=0, x=DX, y=SY, show=sh, **h('day'))
I = lambda a: ['images/' + n for n in a]
time = lambda k, y: [k, 'IMG_TIME', {k + '_startX': X[0], k + '_startY': y, k + '_zero': 1, k + '_space': 0, k + '_array': I(big), k + '_follow': 0}]
V = dict(X=X, Y=Y, digits=digits, sheet=sheet, climb=[1, 2, 4, 5, 4, 2], smoke=[0x8899bb, 0x556688, 0x333366, 0x111144], white=[0xeeeeff, 0xaabbee], front=[time('hour', Y[0]), time('minute', Y[1]), ['sign', 'IMG', dict(x=SX, y=SY, src='images/' + NS[0])], ['week', 'IMG_WEEK', dict(x=SX, y=SY, week_en=I(NS[1]), week_tc=I(NS[1]), week_sc=I(NS[1]))],
    ['day', 'IMG_DATE', dict(day_startX=DX, day_startY=SY, day_zero=1, day_space=0, day_en_array=I(NS[2]), day_sc_array=I(NS[2]), day_tc_array=I(NS[2]), day_follow=0, day_is_character=False)]])
json.dump(V, open('build/data.json', 'w'))
face = dict(images=images, layers=L, groups=dict(gHouses='Houses', gSign='Sign', gAod='Houses AOD', gSignAod='Sign AOD'), userImports=open('lib/face-imports.js').read(), userCode=open('lib/face-code.js').read().replace('__DATA__', json.dumps(V, separators=(',', ':'), default=int)))
build = '''const FACE = __FACE__; for (const im of FACE.images) project.images.push(im);
for (const l of FACE.layers) { const e = newElement(l.kind, l.patch); e.id = 'el_' + l.patch.name.toLowerCase().replace(/[^a-z0-9]+/g, '_'); e.group = l.group; project.elements.push(e) }
project.groups = Object.assign(project.groups || {}, FACE.groups); project.userImports = FACE.userImports; project.userCode = FACE.userCode; await loadAllImages(); return project.elements.map((e) => e.name + ':' + e.kind).join(', ')'''
out = os.path.abspath(sys.argv[1]); os.makedirs(out, exist_ok=True); base = dict(name='Village', device='bip-max', language='en-US', description='Four little houses in the snow are the time, and people live in them.', steps=[{'preset': 'bg'}, {'edit': 'Background', 'set': {'color': '#000222', 'show': 'normal'}}, {'script': build.replace('__FACE__', json.dumps(face, default=int))}], preview=os.path.abspath('build/still.png'))
json.dump(dict(base, previewAod=out + '/preview-aod.png', save=out, out=os.path.abspath('build/zeus'), build=True), open('build/recipe.json', 'w'))
run = dict(base, preview=os.path.abspath('build/app-running.png')); run['steps'] = base['steps'] + [{'script': "startCodeRun(); await new Promise((f) => setTimeout(f, 7000)); return 'running ' + String(!!codeRun)"}]; json.dump(run, open('build/recipe-run.json', 'w')); print('pictures', len(images), 'code', len(face['userCode']) // 1024, 'KB', {k: (s['w'], s['h']) for k, s in sheet.items()})
