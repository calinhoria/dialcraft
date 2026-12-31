#!/usr/bin/env python3
"""Steel Chrono (Bip Max, 432 x 514): turns the GPT Image plates (art/plate-*.png) into the background pictures, draws the segment characters,
their unlit 'ghost' segments and the icons, decides every position and writes recipe.json (+ recipe-*.json, which only render previews of the other looks)."""
import base64, io, json, os, sys
sys.dont_write_bytecode = True
from segments import *
H = os.path.dirname(os.path.abspath(__file__)); SW, SH = 432, 514
KIND = {'': dict(ink=(22, 27, 25), alpha=.94, shadow=.36, shade=(34, 42, 30), ghost=(28, 35, 27), galpha=.085),
        '__t1': dict(ink=(196, 208, 184), alpha=.97, shadow=.55, shade=(0, 0, 0), ghost=(196, 208, 184), galpha=.060)}
images, themed, sizes = [], [], {}
def put(name, im, colours=None):
    b = io.BytesIO(); (im.quantize(256, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE) if colours and im.mode == 'RGBA' else im).save(b, 'PNG', optimize=True)
    images.append(dict(name=name, width=im.width, height=im.height, url='data:image/png;base64,' + base64.b64encode(b.getvalue()).decode())); sizes[name] = im.size
def pair(name, mask):
    for sfx, k in KIND.items(): put(f'lcd/{name}{sfx}.png', ink(mask, k['ink'], k['alpha'], k['shadow'], shade=k['shade']))
    themed.append(f'lcd/{name}.png'); return f'lcd/{name}.png'
# ---- the plates: LCD (x0, y0, x1, y1) in screen pixels
LCD = (36, 118, 392, 410)
def sdf(w, h, inset, rad):                                             # distance to a rounded rectangle (negative inside)
    yy, xx = np.mgrid[0:h, 0:w] + .5; qx, qy = abs(xx - w / 2) - (w / 2 - inset - rad), abs(yy - h / 2) - (h / 2 - inset - rad)
    return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - rad
def seamless(a):                                                      # no drawn bezel: the outer 5 px are pure black and the panel comes up softly behind them, along the screen's own corners
    return a * np.clip((-sdf(SW, SH, 0, 106) - 5) / 9, 0, 1)[..., None]
def soft(b, r):                                                       # gaussian blur in full precision
    k = np.exp(-.5 * (np.arange(-3 * r, 3 * r + 1) / r) ** 2); k /= k.sum(); n = 3 * r
    for ax in (0, 1): b = np.apply_along_axis(lambda v: np.convolve(np.pad(v, n, 'edge'), k, 'valid'), ax, b)
    return b
def relit(a):                                                          # no painted highlights (the watch's real glass makes its own): the display keeps its grain and the shadow of its lip, its light is made even
    x0, y0, x1, y1 = LCD; b = a[y0:y1, x0:x1].copy(); h, w = b.shape[:2]
    low = soft(b, 3); grain = b - low
    level = np.median(low[h // 4:-h // 4, w // 4:-w // 4], axis=(0, 1)); lum = low.mean(2) / level.mean()
    def lip(v, n=34):                                                # the shading from one edge to the other: kept near the edges, flat in the middle
        v = v / np.median(v[n:-n]); i = np.arange(len(v)); d = np.minimum(i, len(v) - 1 - i); t = np.clip((n - d) / 14, 0, 1); return np.minimum(v, 1) * t + (1 - t)
    shade = lip(np.median(lum[:, w // 4:-w // 4], axis=1))[:, None] * lip(np.median(lum[h // 4:-h // 4], axis=0))[None]
    m = Image.new('L', (w * 4, h * 4)); ImageDraw.Draw(m).rounded_rectangle([12, 12, w * 4 - 13, h * 4 - 13], 84, fill=255); m = np.array(m.resize((w, h), Image.LANCZOS).filter(ImageFilter.GaussianBlur(1.5))).astype(float)[..., None] / 255
    a[y0:y1, x0:x1] = b * (1 - m) + (level * shade[..., None] + grain) * m; return a
def ramp(v, a, b): return np.clip((v - a) / (b - a), 0, 1)
def plate(path, lift):
    """the generated plate at screen scale: lettering, display and lettering move closer together (it is taller than the screen), and the blue lines are printed again
    around the real screen's corners in the plate's own ink colour"""
    im = Image.open(H + '/art/' + path).convert('RGB'); raw = np.array(im).astype(float); k = SW / im.width; h = round(im.height * k); a = np.array(im.resize((SW, h), Image.LANCZOS)).astype(float)
    y = np.arange(h) / k * 1451 / im.height; out = np.zeros((SH, SW, 3))      # y: rows of the 1084 x 1451 original
    inside = np.clip((-sdf(SW, h, 0, 1) - 25) / 3, 0, 1); corner = np.clip((-sdf(SW, h, 25, 62)) / 4, 0, 1)
    if 'night' not in path: a *= np.where(((y < 325) | (y > 1125))[:, None], np.clip((a.max(2) - 40) / 45, 0, 1) * ~((y < 325)[:, None] & (np.arange(SW) / k > 868)[None]), 1)[..., None]      # the panel around the lettering is plain black: the window reflection beside the banner goes
    for a0, a1, b0, b1, dy in ((100, 125, 285, 312, -15), (285, 325, 1112, 1142, -26), (1120, 1142, 1320, 1340, -38)):
        part = a * (ramp(y, a0, a1) * (1 - ramp(y, b0, b1)))[:, None, None] * (inside * corner)[..., None]; out += np.roll(part, dy, axis=0)[:SH]
    day = 'night' not in path
    if day: relit(out)
    if lift != 1:                                                     # a little more light on the reflector so the characters read easily
        m = Image.new('L', (SW, SH)); ImageDraw.Draw(m).rounded_rectangle([LCD[0] + 3, LCD[1] + 5, LCD[2] - 3, LCD[3] - 3], 20, fill=255)
        out *= 1 + (lift - 1) * (np.array(m.filter(ImageFilter.GaussianBlur(5))).astype(float) / 255)[..., None]
    mid = slice(int(im.height * .4), int(im.height * .6)); s = im.width / 1084; blue = raw[mid, int(18 * s):int(26 * s)].mean((0, 1)); d = -sdf(SW, SH, 0, 106)
    tone = 1 + .05 * cloud(SW, SH, 3, 1.1) + .07 * cloud(SW, SH, 4, 40); wob = .05 * cloud(SW, SH, 9, 1)      # printed ink: slightly uneven, never a ruler-straight edge
    for i0, i1 in ((8, 12.4), (18.8, 21.8)):
        c = np.clip(d + wob - i0 + .5, 0, 1) * np.clip(i1 - d - wob + .5, 0, 1); out = out * (1 - c[..., None] * .92) + blue * (c * tone)[..., None]
    return Image.fromarray((out * np.clip((d - 5) / 2, 0, 1)[..., None]).clip(0, 255).astype(np.uint8))
P = lambda n: n if os.path.exists(H + '/art/' + n) else 'plate-day.png'
LIFT = 1.05
def same_dial(im):                                                    # the inverted style changes the display only: the dial around it is the normal picture, pixel for pixel
    base = plate('plate-day.png', LIFT); x0, y0, x1, y1 = (33, 112, 397, 412); m = Image.new('L', (SW * 4, SH * 4)); ImageDraw.Draw(m).rounded_rectangle([x0 * 4, y0 * 4, x1 * 4 - 1, y1 * 4 - 1], 88, fill=255)
    return Image.composite(im, base, m.resize((SW, SH), Image.LANCZOS))
put('lcd/plate.png', plate('plate-day.png', 1.05)); put('lcd/plate__t1.png', same_dial(plate(P('plate-inverted.png'), 1)))
GLOW = (33, 112, 397, 412)                                             # the backlight lights the display window only: the printed dial around it is never touched, so its colours stay the same
LIT = (35, 115, 394, 407)                                              # the display's visible opening inside its dark lip
def lit_colour(path, lift): return np.median(np.array(plate(path, lift).crop(LCD)).reshape(-1, 3), axis=0)
def glow(path, lift):
    """an illuminator panel shines the same everywhere: one flat colour over the whole display, no gradient, no bright middle, no dark edges"""
    w, h = GLOW[2] - GLOW[0], GLOW[3] - GLOW[1]; m = Image.new('L', (w * 4, h * 4)); x0, y0, x1, y1 = [v - GLOW[i % 2] for i, v in enumerate(LIT)]
    ImageDraw.Draw(m).rounded_rectangle([x0 * 4, y0 * 4, x1 * 4 - 1, y1 * 4 - 1], 84, fill=255)
    im = Image.new('RGBA', (w, h), tuple(int(round(v)) for v in lit_colour(path, lift)) + (255,)); im.putalpha(m.resize((w, h), Image.BOX)); return im
put('lcd/glow.png', glow(P('plate-night.png'), .78)); put('lcd/glow__t1.png', glow(P('plate-night-inverted.png'), 1)); put('lcd/blank.png', Image.new('RGBA', (GLOW[2] - GLOW[0], GLOW[3] - GLOW[1])))
themed += ['lcd/plate.png', 'lcd/glow.png']
# ---- character sets
BIG = Set(50, 108, 12, 1.7, 4.2, pad=(1, 1, 3, 4)); SEC = Set(27, 58, 7, 1.1, 2.6, pad=(1, 1, 3, 4)); TXT = Set(24, 42, 5.8, .9, 2, pad=(1, 1, 3, 4), fourteen=True)
DAY = Set(24, 42, 6, .9, 2, pad=(1, 1, 3, 4)); SML = Set(17.6, 36, 5, .9, 1.7, pad=(1, 1, 2, 4))
digits = lambda S, n: [pair(f'{n}{d}', S.mask(S.segs(str(d)))) for d in range(10)]
big, sec, day, sml = digits(BIG, 'big'), digits(SEC, 'sec'), digits(DAY, 'day'), digits(SML, 'sml')
GAP3 = 1
def word_mask(S, s):
    cells = [S.mask(S.segs(c) if c != '*' else S.ghost_segs()) for c in s]; o = Image.new('L', ((S.cw * len(s) + GAP3 * (len(s) - 1)) * SS, S.ch * SS))
    for i, c in enumerate(cells): o.paste(c, (i * (S.cw + GAP3) * SS, 0))
    return o
week = [pair(f'week{i + 1}', word_mask(TXT, s)) for i, s in enumerate('MO TU WE TH FR SA SU'.split())]
def colon_mask(S, w, d):
    im = Image.new('L', (w * SS, S.ch * SS)); dr = ImageDraw.Draw(im)
    for f in (.31, .69):
        x = (w - S.pad[2] + S.pad[0]) / 2 + S.lean * (.5 - f); y = S.pad[1] + S.h * f; dr.ellipse([(x - d / 2) * SS, (y - d / 2) * SS, (x + d / 2) * SS, (y + d / 2) * SS], fill=255)
    return im
COLW = 19; colon_m = colon_mask(BIG, COLW, 10); colon = pair('colon', colon_m)
o = Image.new('L', (3 * SML.cw * SS, SML.ch * SS)); [o.paste(SML.mask('g'), (i * SML.cw * SS, 0)) for i in range(3)]; dash = pair('noreading', o)
# ---- icons, in the same crystal
IH = SML.ch
def icon(w, draw):
    im = Image.new('L', (w * SS, 37 * SS)); draw(ImageDraw.Draw(im), lambda *p: [(x * SS, y * SS) for x, y in p]); return im.resize((round(w * IH / 37) * SS, IH * SS), Image.LANCZOS)
def heart(d, P):
    import math
    pts = []
    for i in range(120):
        t = i / 120 * 2 * math.pi; pts.append((11.5 + 16 * math.sin(t) ** 3 * .64, 16 - (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)) * .76))
    d.polygon(P(*pts), fill=255)
def shoe(d, P):                                                       # two footprints, one a step ahead
    for x, y in ((5.6, 10.5), (16, 1.5)):
        d.ellipse(P((x - 4.7, y), (x + 4.7, y + 14)), fill=255); d.rounded_rectangle(P((x - 3.8, y + 15.2), (x + 3.8, y + 22)), 3 * SS, fill=255)
def batt(level):
    def f(d, P):
        d.rounded_rectangle(P((1, 5), (19, 33)), 2.5 * SS, fill=255); d.rectangle(P((6.5, 1), (13.5, 5)), fill=255); d.rounded_rectangle(P((3.4, 7.4), (16.6, 30.6)), 1.2 * SS, fill=0)
        for i in range(level): d.rectangle(P((5.2, 25 - i * 5.3), (14.8, 28.8 - i * 5.3)), fill=255)
    return f
ic_heart, ic_step, ic_batt = icon(25, heart), icon(24, shoe), [icon(23, batt(n)) for n in (1, 2, 3, 4)]
IWH, IWS, IWB = [m.width // SS for m in (ic_heart, ic_step, ic_batt[0])]
I_h, I_s, I_b = pair('ic_heart', ic_heart), pair('ic_step', ic_step), [pair(f'ic_batt{i + 1}', m) for i, m in enumerate(ic_batt)]
# ---- positions (ink sits pad px inside its cell; rows are centred on the LCD by their ink)
CX = (LCD[0] + LCD[2]) / 2
def row(items, gap):                                                 # items: widths; returns each x, the ink of the whole row centred on CX
    tot = sum(items) + sum(gap); x = CX - (tot - 3 + 1) / 2; out = []
    for i, w in enumerate(items): out.append(round(x)); x += w + (gap[i] if i < len(gap) else 0)
    return out
W2 = 2 * TXT.cw + GAP3; SG = 1; IG = 4
free = (LCD[3] - LCD[1]) - 6 - TXT.h - BIG.h - SML.h; g = free / 4   # 6 px at the top belong to the lip's shadow
yD = round(LCD[1] + 6 + g - 1); yT = round(LCD[1] + 6 + 2 * g + TXT.h - 1); yS = round(LCD[1] + 6 + 3 * g + TXT.h + BIG.h - 1)
xH, xC, xMi, xSe = row([2 * BIG.cw + SG, COLW, 2 * BIG.cw + SG, 2 * SEC.cw + 1], [0, 0, 5]); ySe = yT + round(BIG.h - SEC.h)
RIGHT = xSe + 2 * SEC.cw + 1                                          # the top and bottom rows end where the seconds end and start where the hour starts
xD = RIGHT - W2; xW = xD - 14 - W2; yB = yD + TXT.h - SML.h; xB = xH; xS = xH; xHr = RIGHT - (IWH + IG + 3 * SML.cw)
# ---- ghosts: one picture behind everything, each unlit segment exactly where the lit one falls
def ghosts(sfx):
    k = KIND[sfx]; im = Image.new('RGBA', (LCD[2] - LCD[0], LCD[3] - LCD[1]))
    def lay(mask, x, y): im.alpha_composite(flat(mask, k['ghost'], k['galpha']), (x - LCD[0], y - LCD[1]))
    e = lambda S: S.mask(S.ghost_segs())
    lay(word_mask(TXT, '**'), xW, yD)
    for i in range(2): lay(e(DAY), xD + i * (DAY.cw + GAP3), yD); lay(e(BIG), xH + i * (BIG.cw + SG), yT); lay(e(BIG), xMi + i * (BIG.cw + SG), yT); lay(e(SEC), xSe + i * (SEC.cw + 1), ySe)
    for x, y, n in ((xB + IWB + IG, yB, 3), (xS + IWS + IG, yS, 5), (xHr + IWH + IG, yS, 3)):
        for i in range(n): lay(e(SML), x + i * SML.cw, y)
    lay(ic_batt[3], xB, yB); return im
for sfx in KIND: put(f'lcd/ghost{sfx}.png', ghosts(sfx))
themed.append('lcd/ghost.png')
# ---- night: light around the characters
def veil(path, alpha):                                               # night: the backlight shines around the characters, so black turns to deep teal (no window reflection in the dark)
    w, h = LCD[2] - LCD[0], LCD[3] - LCD[1]; im = Image.new('RGB', (w, h), tuple(int(round(v)) for v in lit_colour(path, .78 if path == 'plate-night.png' else 1)))
    m = Image.new('L', (w * 4, h * 4)); ImageDraw.Draw(m).rounded_rectangle([12, 12, w * 4 - 13, h * 4 - 13], 84, fill=round(255 * alpha)); im = im.convert('RGBA'); im.putalpha(m.resize((w, h), Image.LANCZOS)); return im
put('lcd/veil.png', veil(P('plate-night.png'), .20)); put('lcd/veil__t1.png', veil(P('plate-night-inverted.png'), .16)); themed.append('lcd/veil.png')
put('lcd/clear.png', Image.new('RGBA', (LCD[2] - LCD[0], LCD[3] - LCD[1])))
# ---- always-on: dim light characters on black, the plain time and a dimmer date
AOD, AOD2 = (150, 162, 138), (96, 105, 88)
abig = []; aday = []; aweek = []
for d in range(10): put(f'lcd/abig{d}.png', flat(BIG.mask(BIG.segs(str(d))), AOD)); abig.append(f'lcd/abig{d}.png')
for d in range(10): put(f'lcd/aday{d}.png', flat(DAY.mask(DAY.segs(str(d))), AOD2)); aday.append(f'lcd/aday{d}.png')
for i, s in enumerate('MO TU WE TH FR SA SU'.split()): put(f'lcd/aweek{i + 1}.png', flat(word_mask(TXT, s), AOD2)); aweek.append(f'lcd/aweek{i + 1}.png')
put('lcd/acolon.png', flat(colon_m, AOD))
CX = SW / 2; aH, aC, aM = row([2 * BIG.cw + SG, COLW, 2 * BIG.cw + SG], [0, 0]); aW, aD = row([W2, W2], [14])
ayT = round((SH - (BIG.h + 26 + TXT.h)) / 2); ayD = ayT + BIG.h + 26
# ---- layers, bottom to top
L = []
def lay(kind, name, group=None, **p): L.append(dict(kind=kind, group=group, patch=dict(dict(show='normal'), name=name, **p)))
lay('IMG', 'Watch front', src='lcd/plate.png', x=0, y=0, w=SW, h=SH)
lay('IMG', 'Night glow', src='lcd/blank.png', x=GLOW[0], y=GLOW[1], w=GLOW[2] - GLOW[0], h=GLOW[3] - GLOW[1], handle='nightglow')
lay('IMG', 'Ghost segments', src='lcd/ghost.png', x=LCD[0], y=LCD[1], w=LCD[2] - LCD[0], h=LCD[3] - LCD[1])
lay('IMG_WEEK', 'Weekday', 'gDate', images=week, x=xW, y=yD)
lay('IMG_DATE', 'Day', 'gDate', part='day', images=day, zero=1, space=GAP3, x=xD, y=yD)
lay('IMG_TIME', 'Seconds', 'gClock', part='second', images=sec, zero=1, space=1, x=xSe, y=ySe)
lay('IMG_TIME', 'Minute', 'gClock', part='minute', images=big, zero=1, space=SG, x=xMi, y=yT)
lay('IMG', 'Colon', 'gClock', src=colon, x=xC, y=yT, w=COLW, h=BIG.ch)
lay('IMG_TIME', 'Hour', 'gClock', part='hour', images=big, zero=1, space=SG, x=xH, y=yT)
def reading(name, group, typ, x, n, y=None, **p): lay('TEXT_IMG', name, group, dataType=typ, images=sml, hSpace=0, alignH='RIGHT', x=x, y=yS if y is None else y, w=n * SML.cw, **p)
lay('IMG_LEVEL', 'Battery icon', 'gBatt', dataType='BATTERY', images=I_b, x=xB, y=yB, w=IWB, h=IH); reading('Battery', 'gBatt', 'BATTERY', xB + IWB + IG, 3, yB)
lay('IMG', 'Steps icon', 'gStep', src=I_s, x=xS, y=yS, w=IWS, h=IH); reading('Steps', 'gStep', 'STEP', xS + IWS + IG, 5)
lay('IMG', 'Heart icon', 'gHeart', src=I_h, x=xHr, y=yS, w=IWH, h=IH); reading('Heart rate', 'gHeart', 'HEART', xHr + IWH + IG, 3, invalid=dash)
lay('IMG', 'Night light', src='lcd/clear.png', x=LCD[0], y=LCD[1], w=LCD[2] - LCD[0], h=LCD[3] - LCD[1], handle='crystal')
lay('TAP', 'Tap the time: normal / inverted', action='theme', x=LCD[0], y=yT - 6, w=LCD[2] - LCD[0], h=BIG.ch + 12)
lay('IMG_WEEK', 'Weekday AOD', 'gAod', images=aweek, x=aW, y=ayD, show='aod')
lay('IMG_DATE', 'Day AOD', 'gAod', part='day', images=aday, zero=1, space=GAP3, x=aD, y=ayD, show='aod')
lay('IMG_TIME', 'Minute AOD', 'gAod', part='minute', images=abig, zero=1, space=SG, x=aM, y=ayT, show='aod')
lay('IMG', 'Colon AOD', 'gAod', src='lcd/acolon.png', x=aC, y=ayT, w=COLW, h=BIG.ch, show='aod')
lay('IMG_TIME', 'Hour AOD', 'gAod', part='hour', images=abig, zero=1, space=SG, x=aH, y=ayT, show='aod')
groups = dict(gDate='Date', gClock='Clock', gBatt='Battery', gStep='Steps', gHeart='Heart rate', gAod='Always-on')
def recipe(look):                                                     # look: '' the face itself, or 'inverted' / 'night' / 'night-inverted' (preview only)
    by = {i['name']: i for i in images}; t = lambda n: n.replace('.png', '__t1.png') if 'inverted' in look and n in themed else n
    lit = {'lcd/blank.png': 'lcd/glow.png', 'lcd/clear.png': 'lcd/veil.png'} if 'night' in look else {}
    im = [dict(i, url=by[t(lit.get(i['name'], i['name']))]['url']) for i in images] if look else images
    face = dict(images=im, layers=L, groups=groups, themed=themed, userImports="import { Time as GlowTime } from '@zos/sensor'\nimport * as glowSensors from '@zos/sensor'", userCode=open(H + '/glow.js').read())
    if look: face.update(userImports='', userCode='')
    r = dict(name='Steel Chrono', device='bip-max', language='en-US',
             description='A photorealistic chrome digital watch front: time and seconds, weekday and day, battery, steps and heart rate. At night the display glows blue for 5 seconds when the watch wakes. Tap the time for the inverted (dark) display.',
             steps=[{'preset': 'bg'}, {'edit': 'Background', 'set': {'color': '#000000', 'show': 'both'}}, {'script': open(H + '/build.js').read().replace('__FACE__', json.dumps(face))}])
    r.update(dict(preview=f'preview-{look}.png') if look else dict(optimizePng='lossless', preview='preview.png', previewAod='preview-aod.png', save='project', out='out/steel-chrono')); return r
for look in ('', 'inverted', 'night', 'night-inverted'): json.dump(recipe(look), open(H + '/recipe' + ('-' + look if look else '') + '.json', 'w'))
print('pictures', len(images), 'KB', round(sum(len(i['url']) for i in images) * .75 / 1024)); print('row gap', round(g, 1), 'top', (xB, xW, xD, yB, yD), 'time', (xH, xC, xMi, xSe, yT, ySe), 'bottom', (xS, xHr, yS), 'cells', BIG.cw, SEC.cw, TXT.cw, DAY.cw, SML.cw)
