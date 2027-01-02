"""recipe.json of Clay Time: backdrop, balls (movie), digits, date, code. face.py <folder of the project>"""
import sys, os, io, json, base64; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import numpy as np
from PIL import Image, ImageDraw, ImageFont; from scipy.ndimage import gaussian_filter as G, label, distance_transform_edt as EDT, binary_erosion; import clay; sys.path.insert(1, '../ink-windows/tools'); from replay import replay
FONTS = '../../assets/fonts/'; FONT = next(FONTS + f for f in ('Montserrat-ExtraBold.ttf', 'Montserrat-Black.ttf', 'Montserrat-Bold.ttf') if os.path.exists(FONTS + f)); images = []; L = []
def pic(name, a): im = a if isinstance(a, Image.Image) else Image.fromarray((np.clip(a, 0, 1) * 255).round().astype('uint8')); b = io.BytesIO(); im.save(b, 'PNG'); images.append(dict(name=name, width=im.width, height=im.height, url='data:image/png;base64,' + base64.b64encode(b.getvalue()).decode())); return name
def lay(kind, name, group=None, **p): L.append(dict(kind=kind, group=group, patch=dict(name=name, **p)))
# the ten digits of ten.png as brightness ranks: the colour belongs to the place
TALL, DW, DH, FOOT = 173, 200, 200, 182; a = np.asarray(Image.open('art/ten.png').convert('RGB')) / 255.; blue = a[..., 2] - a[..., 0]; l = a @ clay.L3; mid = (a[3, 3, 2] - a[3, 3, 0] + np.percentile(blue, 95)) / 2; lab, k = label(G((blue > mid).astype(float), 1) > .5); n = np.bincount(lab.ravel()); ids = sorted([i for i in range(1, k + 1) if n[i] > 9000], key=lambda i: (np.argwhere(lab == i).mean(0)[0] > a.shape[0] / 2, np.argwhere(lab == i).mean(0)[1])); assert len(ids) == 10; D = []
for i in ids:
    m = lab == i; y, x = np.nonzero(m); P = 14; c = np.s_[y.min() - P:y.max() + P, x.min() - P:x.max() + P]; al = np.clip(G(m.astype(float), 1.6) * 3 - 1.5, 0, 1)[c]; v = l[c]; ins = al > .98; s = np.sort(v[ins])[::50]; r = np.interp(v, s, np.linspace(0, 1, len(s))); near = EDT(~ins, return_indices=True)[1]; r = r[near[0], near[1]]; z = TALL / (y.max() - y.min()); size = (round(al.shape[1] * z), round(al.shape[0] * z)); q = lambda v: np.asarray(Image.fromarray(v.astype('float32')).resize(size, Image.LANCZOS)).clip(0, 1).astype(float)
    R, A = np.full((DH, DW), .5), np.zeros((DH, DW)); h, w = size[1], size[0]; x0 = (DW - w) // 2; y0 = FOOT - h + round(P * z); hh = min(h, DH - y0); R[y0:y0 + hh, x0:x0 + w] = q(r)[:hh]; A[y0:y0 + hh, x0:x0 + w] = q(al)[:hh]; D.append((R, A))
def straight(c, al): return np.dstack([c / np.maximum(al, 1e-6)[..., None], al])
def soft(rgb, a, far=(7, 5), s=4): w = np.clip(G(np.roll(a, far, (0, 1)), s) * .8, 0, 1); return straight(clay.SH * (w * (1 - a))[..., None] + rgb * a[..., None], 1 - (1 - w) * (1 - a))
AT = [(clay.CX[i] - DW // 2, clay.BASE[i] - FOOT) for i in range(4)]; src = [[pic(f'clay_{i}_{d}.png', soft(clay.paint(R, i), A)) for d, (R, A) in enumerate(D)] for i in range(4)]
def rim(d, i): R, A = D[d]; s = A > .5; e = G((s & ~binary_erosion(s, iterations=5)).astype(float), .7); return np.dstack([clay.paint(np.full((DH, DW), .62), i) * .75, e])
aod = {'hour': [pic(f'aod_h{d}.png', rim(d, 1)) for d in range(10)], 'minute': [pic(f'aod_m{d}.png', rim(d, 2)) for d in range(10)]}
# date: rounded letters of cream clay
F = ImageFont.truetype(FONT, 30 * 4); SPACE, GAP, TOP, FH = 3, 11, 449, 38
def word(s, w=None, side='c', dim=False):
    x = [0]; [x.append(x[-1] + F.getlength(c) / 4 + SPACE) for c in s]; n = x[-1] - SPACE; w = w or round(n) + 2; im = Image.new('L', (w * 4, FH * 4)); d = ImageDraw.Draw(im); o = dict(r=w - n - 3, l=1, c=(w - n) / 2)[side]; [d.text(((o + q) * 4, 30 * 4), c, 255, font=F, anchor='ls') for c, q in zip(s, x)]
    m = np.asarray(im) / 255.; m = np.clip((G(m, 6) - .42) * 6 + .5, 0, 1); a = np.asarray(Image.fromarray(m.astype('float32')).resize((w, FH), Image.LANCZOS)).clip(0, 1).astype(float)
    if dim: return np.dstack([np.broadcast_to(np.array([.55, .50, .47]), (FH, w, 3)), a]), n
    d = EDT(m > .5) / 4; hgt = np.sqrt(np.clip(1 - (1 - np.clip(d / 3.4, 0, 1)) ** 2, 0, 1)); gy, gx = np.gradient(G(hgt, 3)); lit = np.asarray(Image.fromarray((np.clip(.93 - 1.6 * (gx + gy) * -1 * .9, .72, 1)).astype('float32')).resize((w, FH), Image.BOX)); return soft(np.array([1, .965, .91]) * lit[..., None], a, (2, 2), 1.3), n
DAYS = ['MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT', 'SUN']; wd = [word(s)[1] for s in DAYS]; WW = round(max(wd)) + 6; NW = round(max(F.getlength(c) / 4 for c in '0123456789')) + SPACE; row = np.mean(wd) + GAP + 2 * NW; DX = round(216 - row / 2 + np.mean(wd) + GAP); WX = DX - GAP - WW + 3
def dates(t, dim=False): return [pic(f'{t}week_{i}.png', word(s, WW, 'r', dim)[0]) for i, s in enumerate(DAYS)], [pic(f'{t}day_{i}.png', word(str(i), NW, 'c', dim)[0]) for i in range(10)]
ND, AD = dates(''), dates('aod_', True)
# the movie, and what the preview of Dialcraft shows of it
film = [replay('assets/peek.loop', str(i), lambda t: t >= 12) for i in range(4)]; frames = []
for t in range(len(film[0])): f = np.concatenate([np.concatenate([film[0][t], film[1][t]], 1), np.concatenate([film[2][t], film[3][t]], 1)]); frames.append(pic(f'preview_ball_{t}__src.png', Image.fromarray(f).quantize(48)))
lay('LOOP', 'Ball movie (played by the code)', 'gBalls', loop='peek.loop', src='', x=0, y=0, w=432, h=514, show='aod')
lay('IMG_ANIM', 'Balls (preview only)', 'gBalls', handle='ballPreview', frames=frames, fps=16, repeat=0, x=0, y=0, previewOnly=True, show='normal')
for i in range(4): lay('CANVAS', f'Balls {i + 1}', 'gBalls', handle=f'ball{i}', x=i % 2 * 216, y=i // 2 * 240, w=216, h=240, show='normal')
for n, part, y in (('Hour', 'hour', AT[0][1]), ('Minute', 'minute', AT[2][1])): lay('IMG_TIME', n + ' AOD', 'gAod', part=part, images=aod[part], zero=1, space=AT[1][0] - AT[0][0] - DW, x=AT[0][0], y=y, show='aod')
for i, d in enumerate((1, 0, 0, 9)): lay('IMG', f'Digit {i + 1}', 'gDigits', handle=f'digit{i}', src=src[i][d], x=AT[i][0], y=AT[i][1], w=DW, h=DH, show='normal')
for tag, (w, d), sh in ((' AOD', AD, 'aod'), ('', ND, 'normal')):
    g = 'gDateAod' if tag else 'gDate'; h = (lambda k: {}) if tag else (lambda k: dict(handle=k)); lay('IMG_WEEK', 'Weekday' + tag, g, images=w, x=WX, y=TOP, show=sh, **h('week')); lay('IMG_DATE', 'Day' + tag, g, part='day', images=d, zero=1, space=0, x=DX, y=TOP, show=sh, **h('day'))
I = lambda a: ['images/' + n for n in a]; V = dict(at=AT, src=[I(s) for s in src], week=dict(x=WX, y=TOP, week_en=I(ND[0]), week_tc=I(ND[0]), week_sc=I(ND[0])), day=dict(day_startX=DX, day_startY=TOP, day_zero=1, day_space=0, day_en_array=I(ND[1]), day_sc_array=I(ND[1]), day_tc_array=I(ND[1]), day_follow=0, day_is_character=False))
face = dict(images=images, layers=L, groups=dict(gBalls='Clay balls', gDigits='Digits', gDate='Date', gAod='Digits AOD', gDateAod='Date AOD'), loop=base64.b64encode(open('assets/peek.loop', 'rb').read()).decode(), userImports=open('lib/face-imports.js').read() + '\n' + open('../burning-timber/lib/digits.js').read().replace('export function', 'function'), userCode=open('lib/face-code.js').read().replace('__DATA__', json.dumps(V, separators=(',', ':'))))
build = '''const FACE = __FACE__; registerLoop('peek.loop', FACE.loop); for (const im of FACE.images) project.images.push(im);
for (const l of FACE.layers) { const e = newElement(l.kind, l.patch); e.id = 'el_' + l.patch.name.toLowerCase().replace(/[^a-z0-9]+/g, '_'); e.group = l.group; project.elements.push(e) }
project.groups = Object.assign(project.groups || {}, FACE.groups); project.userImports = FACE.userImports; project.userCode = FACE.userCode; await loadAllImages(); return project.elements.map((e) => e.name + ':' + e.kind).join(', ')'''
out = os.path.abspath(sys.argv[1]); os.makedirs(out, exist_ok=True); base = dict(name='Clay Time', device='bip-max', language='en-US', description='Fat clay digits, and little clay balls with big eyes that live behind them.', steps=[{'preset': 'bg'}, {'edit': 'Background', 'set': {'color': '#ee88dd', 'show': 'normal'}}, {'script': build.replace('__FACE__', json.dumps(face))}], preview=os.path.abspath('build/still.png'))
json.dump(dict(base, previewAod=out + '/preview-aod.png', save=out, out=os.path.abspath('build/zeus'), build=True), open('build/recipe.json', 'w'))
run = dict(base, preview=os.path.abspath('build/app-running.png')); run['steps'] = base['steps'] + [{'script': "startCodeRun(); await new Promise((f) => setTimeout(f, 1500)); return 'running ' + String(!!codeRun)"}]; json.dump(run, open('build/recipe-run.json', 'w')); print('pictures', len(images), 'date', WX, DX, 'row', round(row))
