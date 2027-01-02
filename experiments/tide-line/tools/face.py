"""recipe.json of Tide Pools: beach, water, fish (movie), digits of sand, date, code. face.py <folder of the project>"""
import sys, os, io, json, base64; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from sand import *; sys.path.insert(1, '../ink-windows/tools'); from replay import replay
FONTS = '../../assets/fonts/'; FONT = next(FONTS + f for f in ('Nunito-Black.ttf', 'Nunito-ExtraBold.ttf', 'Montserrat-ExtraBold.ttf', 'Montserrat-Black.ttf', 'Montserrat-Bold.ttf') if os.path.exists(FONTS + f)); images = []; L = []; WAVES = 48
def pic(name, a, few=0):
    im = a if isinstance(a, Image.Image) else Image.fromarray((np.clip(a, 0, 1) * 255).round().astype('uint8')); b = io.BytesIO(); im.save(b, 'PNG', optimize=True); images.append(dict(name=name, width=im.width, height=im.height, url='data:image/png;base64,' + base64.b64encode(b.getvalue()).decode())); return name
def lay(kind, name, group=None, **p): L.append(dict(kind=kind, group=group, patch=dict(name=name, **p)))
D = dig(); beach = BEACH.copy()
for x, y in POOL: beach[y:y + PH, x:x + PW] = C(.03, .50, .57)  # always under the digits; should a picture of the water be missing there is still water in the grooves
ground = pic('beach.png', beach); sand = [pic(f'sand_{i}.png', cover(d, i)) for i, d in enumerate(D)]; wave = [pic(f'water_{i}.png', w) for i, w in enumerate(water(WAVES))]
def rim(g): s = g > .5; return np.dstack([np.broadcast_to(C(.10, .62, .64), (DH, DW, 3)), G((s & ~binary_erosion(s, iterations=3)).astype(float), .6).clip(0, 1)])
aod = [pic(f'aod_{i}.png', rim(d['g'])[PY:PY + PH, PX:PX + PW]) for i, d in enumerate(D)]
# date: letters pressed into the sand
CAP, TOP = 30, 10; F = ImageFont.truetype(FONT, 100); F = ImageFont.truetype(FONT, round(4 * CAP * 100 / (F.getbbox('H', anchor='ls')[3] - F.getbbox('H', anchor='ls')[1]))); SPACE, GAP, FH = 2, 12, CAP + 10
def word(s, w=None, side='c', dim=False):
    x = [0]; [x.append(x[-1] + F.getlength(c) / 4 + SPACE) for c in s]; n = x[-1] - SPACE; w = w or round(n) + 2; im = Image.new('L', (w * 4, FH * 4)); d = ImageDraw.Draw(im); o = dict(r=w - n - 3, l=1, c=(w - n) / 2)[side]; [d.text(((o + q) * 4, (CAP + 4) * 4), c, 255, font=F, anchor='ls') for c, q in zip(s, x)]; m = np.asarray(im) / 255.; small = lambda v: np.asarray(Image.fromarray(v.astype('float32')).resize((w, FH), Image.BOX)).astype(float)
    if dim: return np.dstack([np.broadcast_to(C(.62, .45, .28), (FH, w, 3)), small(m)]), n
    r = np.random.default_rng(len(s) * 100 + sum(map(ord, s))); rough = G(r.normal(size=m.shape), 3.2); m = np.clip((G(m, 2.5) + rough / rough.std() * .09 - .5) * 5 + .5, 0, 1); a = small(m)
    wall = small(np.clip(m - np.roll(m, (9, 7), (0, 1)), 0, 1)); lit = small(np.clip(np.roll(m, (6, 5), (0, 1)) - m, 0, 1)) * .55; lit = lit * (1 - a); col = C(.47, .24, .10) * (1 - .45 * wall)[..., None] * (1 + r.normal(size=(FH, w)) * .06)[..., None]; al = a * .96 + lit
    return np.dstack([(col * (a * .96)[..., None] + C(1, .86, .62) * lit[..., None]) / np.maximum(al, 1e-6)[..., None], al]), n
DAYS = ['MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT', 'SUN']; wd = [word(s)[1] for s in DAYS]; WI = round(max(wd)) + 6; NW = round(max(F.getlength(c) / 4 for c in '0123456789')) + SPACE; row = np.mean(wd) + GAP + 2 * NW; DX = round(216 - row / 2 + np.mean(wd) + GAP); WX = DX - GAP - WI + 3
def dates(t, dim=False): return [pic(f'{t}week_{i}.png', word(s, WI, 'r', dim)[0]) for i, s in enumerate(DAYS)], [pic(f'{t}day_{i}.png', word(str(i), NW, 'c', dim)[0]) for i in range(10)]
ND, AD = dates(''), dates('aod_', True)
# what the preview of Dialcraft shows of the fish: 10:09, every picture
film = [replay('assets/fish.loop', k, lambda t: t >= 12) for k in ('a1', 'b0', 'a0', 'b9')]; frames = []
for t in range(len(film[0])):
    f = np.zeros((HH, WW, 4), 'uint8')
    for i, (x, y) in enumerate(POOL): f[y:y + PH, x:x + PW] = film[i][(t + (i > 1) * 40) % len(film[i])]
    frames.append(pic(f'preview_fish_{t}__src.png', Image.fromarray(f).quantize(32)))
lay('IMG', 'Beach', src=ground, x=0, y=0, w=WW, h=HH, show='normal')
for i, (x, y) in enumerate(POOL): lay('IMG', f'Water {i + 1}', 'gWater', handle=f'water{i}', src=wave[i * 12], x=x, y=y, w=PW, h=PH, show='normal')
lay('LOOP', 'Fish movie (played by the code)', 'gFish', loop='fish.loop', src='', x=0, y=0, w=432, h=514, show='aod')
lay('IMG_ANIM', 'Fish (preview only)', 'gFish', handle='fishPreview', frames=frames, fps=16, repeat=0, x=0, y=0, previewOnly=True, show='normal')
for i, (x, y) in enumerate(POOL): lay('CANVAS', f'Fish {i + 1}', 'gFish', handle=f'fish{i}', x=x, y=y, w=PW, h=PH, show='normal')
for n, part, y in (('Hour', 'hour', POOL[0][1]), ('Minute', 'minute', POOL[2][1])): lay('IMG_TIME', n + ' AOD', 'gAod', part=part, images=aod, zero=1, space=POOL[1][0] - POOL[0][0] - PW, x=POOL[0][0], y=y, show='aod')
for i, d in enumerate((1, 0, 0, 9)): lay('IMG', f'Digit {i + 1}', 'gDigits', handle=f'sand{i}', src=sand[d], x=AT[i][0], y=AT[i][1], w=DW, h=DH, show='normal')
for tag, (w, d), sh in ((' AOD', AD, 'aod'), ('', ND, 'normal')):
    g = 'gDateAod' if tag else 'gDate'; h = (lambda k: {}) if tag else (lambda k: dict(handle=k)); lay('IMG_WEEK', 'Weekday' + tag, g, images=w, x=WX, y=TOP, show=sh, **h('week')); lay('IMG_DATE', 'Day' + tag, g, part='day', images=d, zero=1, space=0, x=DX, y=TOP, show=sh, **h('day'))
I = lambda a: ['images/' + n for n in a]; V = dict(at=AT, pool=POOL, size=[PW, PH], sand=I(sand), water=I(wave), apart=12, week=dict(x=WX, y=TOP, week_en=I(ND[0]), week_tc=I(ND[0]), week_sc=I(ND[0])), day=dict(day_startX=DX, day_startY=TOP, day_zero=1, day_space=0, day_en_array=I(ND[1]), day_sc_array=I(ND[1]), day_tc_array=I(ND[1]), day_follow=0, day_is_character=False))
face = dict(images=images, layers=L, groups=dict(gWater='Water', gFish='Fish', gDigits='Digits', gDate='Date', gAod='Digits AOD', gDateAod='Date AOD'), loop=base64.b64encode(open('assets/fish.loop', 'rb').read()).decode(), userImports=open('lib/face-imports.js').read() + '\n' + open('../burning-timber/lib/digits.js').read().replace('export function', 'function'), userCode=open('lib/face-code.js').read().replace('__DATA__', json.dumps(V, separators=(',', ':'))))
build = '''const FACE = __FACE__; registerLoop('fish.loop', FACE.loop); for (const im of FACE.images) project.images.push(im);
for (const l of FACE.layers) { const e = newElement(l.kind, l.patch); e.id = 'el_' + l.patch.name.toLowerCase().replace(/[^a-z0-9]+/g, '_'); e.group = l.group; project.elements.push(e) }
project.groups = Object.assign(project.groups || {}, FACE.groups); project.userImports = FACE.userImports; project.userCode = FACE.userCode; await loadAllImages(); return project.elements.map((e) => e.name + ':' + e.kind).join(', ')'''
out = os.path.abspath(sys.argv[1]); os.makedirs(out, exist_ok=True); base = dict(name='Tide Pools', device='bip-max', language='en-US', description='Digits dug into the sand of a beach, full of clear moving water in which small fish swim.', steps=[{'preset': 'bg'}, {'edit': 'Background', 'set': {'color': '#f1a765', 'show': 'normal'}}, {'script': build.replace('__FACE__', json.dumps(face))}], preview=os.path.abspath('build/still.png'))
json.dump(dict(base, previewAod=out + '/preview-aod.png', save=out, out=os.path.abspath('build/zeus'), build=True), open('build/recipe.json', 'w'))
run = dict(base, preview=os.path.abspath('build/app-running.png')); run['steps'] = base['steps'] + [{'script': "startCodeRun(); await new Promise((f) => setTimeout(f, 1500)); return 'running ' + String(!!codeRun)"}]; json.dump(run, open('build/recipe-run.json', 'w'))
size = lambda p: sum(len(i['url']) * 3 // 4 for i in images if i['name'].startswith(p)) // 1024; print('pictures', len(images), 'KB: beach', size('beach'), 'sand', size('sand'), 'water', size('water'), 'date x', WX, DX, 'row', round(row), FONT)
