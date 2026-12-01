#!/usr/bin/env python3
"""Fogged Glass assets: clear scene, fog with the digit cells cut out, one fog tile per digit cell, resampled hand-written
digit paths (Patrick Hand centre lines), soft headlight sprites in 3 sizes, and the exact still preview. Run: python3 build_assets.py"""
import json, math, os
from PIL import Image, ImageDraw, ImageFilter, ImageChops
D = os.path.dirname(os.path.abspath(__file__)) + '/'; B = D + 'build/'
W, H = 390, 450
FOGA = float(os.environ.get('FOGA', '0.86'))            # fog opacity (the scene and the lights show faintly through it)
HG, XS, R, TOP = 158, 0.66, 10, 146                      # digit height, width squeeze, finger radius, digit top
CW, CH = 88, 178; CY = TOP - 10                         # one digit cell (canvas)
CX = [7, 95, 207, 295]; COLON = 195                     # cell lefts; colon centre
STEP = 3.5
def load(p):
    im = Image.open(p).convert('RGB'); w, h = im.size; ch = int(w * H / W); t = (h - ch) // 2
    return im.crop((0, t, w, t + ch)).resize((W, H), Image.LANCZOS)
clear = load(D + 'art/night2-clear.jpg'); fog = load(D + 'art/night3-fog.jpg')
# no added gradient: the wipes show the natural scene; the contrast comes from the fog picture itself (art/night3-fog.jpg)
clear.save(B + 'clear.png')
# ---- digit paths (cell-local), resampled to one point every STEP px
FP = json.load(open(B + 'patrick-hand-400.json'))
def resample(pl, step):
    out = [pl[0]]; acc = 0.0
    for (a, b), (c, d) in zip(pl, pl[1:]):
        L = math.hypot(c - a, d - b)
        while acc + L >= step:
            t = (step - acc) / L if L else 0; a, b = a + (c - a) * t, b + (d - b) * t; out.append((a, b)); L = math.hypot(c - a, d - b); acc = 0.0
        acc += L
    if math.hypot(out[-1][0] - pl[-1][0], out[-1][1] - pl[-1][1]) > 0.5: out.append(pl[-1])
    return out
PATHS = {}
for c in '0123456789':
    g = FP[c]; gw = g['w'] * HG * XS; gx = (CW - gw) / 2
    # cell-local pixels (the digit centred in its cell), one point every STEP px, whole numbers for the watch
    PATHS[c] = [[[int(round(x)), int(round(y))] for x, y in resample([(gx + x * HG * XS, 10 + y * HG) for x, y in pl], STEP)] for pl in g['paths']]
json.dump(PATHS, open(B + 'paths.json', 'w'), separators=(',', ':'))
json.dump({'CX': CX, 'CY': CY, 'CW': CW, 'CH': CH, 'TOP': TOP, 'FA': int(255 * FOGA)}, open(B + 'geometry.json', 'w'))
# ---- fog with windows: alpha FOGA everywhere, 0 inside the digit cells and soft wiped dots for the colon
alpha = Image.new('L', (W, H), int(255 * FOGA)); ad = ImageDraw.Draw(alpha)
for x in CX: ad.rectangle([x, CY, x + CW - 1, CY + CH - 1], fill=0)
dots = Image.new('L', (W, H), 0); dd = ImageDraw.Draw(dots)
for yy, rx, ry in ((.30, 11, 12), (.68, 11, 13)):
    cy = TOP + HG * yy; dd.ellipse([COLON - rx, cy - ry, COLON + rx, cy + ry], fill=255)
dots = dots.filter(ImageFilter.GaussianBlur(1.3))
alpha = ImageChops.multiply(alpha, ImageChops.invert(dots))
# a thin darker wet rim around the colon dots so both read the same whatever is behind them
ring = ImageChops.subtract(dots.filter(ImageFilter.GaussianBlur(2.4)).point(lambda v: min(255, int(v * 1.6))), dots.point(lambda v: 255 if v > 200 else 0))
fogrgb = ImageChops.multiply(fog, Image.merge('RGB', [ImageChops.invert(ring.point(lambda v: int(v * .55)))] * 3))
fogwin = fogrgb.convert('RGBA'); fogwin.putalpha(alpha); fogwin.save(B + 'fogwin.png')
for i, x in enumerate(CX): fog.crop((x, CY, x + CW, CY + CH)).save(B + f'tile{i}.png')
# ---- headlight sprites (soft pair of lamps + glare), 3 sizes each
def glow(col, w, h, sep, r, streak, peak):
    S = 4; Wd, Hd = w * S, h * S
    cx, cy = Wd / 2, Hd / 2
    st = Image.new('L', (Wd, Hd), 0); ImageDraw.Draw(st).ellipse([cx - Wd * .48, cy - Hd * .05, cx + Wd * .48, cy + Hd * .05], fill=120)
    st = st.filter(ImageFilter.GaussianBlur(Hd * .05))
    lamps = Image.new('L', (Wd, Hd), 0); d = ImageDraw.Draw(lamps)
    for sx in ([-sep, sep] if sep else [0]): d.ellipse([cx + sx * S - r * S, cy - r * S, cx + sx * S + r * S, cy + r * S], fill=255)
    halo = lamps.filter(ImageFilter.GaussianBlur(r * S * 1.1)).point(lambda v: min(255, int(v * 1.5)))
    core = lamps.filter(ImageFilter.GaussianBlur(r * S * .45))
    a = ImageChops.add(ImageChops.add(halo.point(lambda v: int(v * .75)), core.point(lambda v: int(v * .5))), st.point(lambda v: int(v * streak)))
    a = a.point(lambda v: int(min(255, v) * peak))
    rgb = Image.new('RGBA', (Wd, Hd), col + (255,)); rgb.putalpha(a)
    wc = Image.new('RGBA', (Wd, Hd), (255, 250, 235, 255)); wc.putalpha(core.point(lambda v: int(v * .8 * peak))); rgb.alpha_composite(wc)
    return rgb.resize((w, h), Image.LANCZOS)
KINDS = {'cool': ((150, 230, 255), 150, 52, 18, 7, .9, .7), 'amber': ((255, 190, 100), 150, 52, 18, 7, .9, .7), 'red': ((255, 70, 60), 120, 44, 14, 6, .6, .6)}
SIZES = [('s', .30, .55), ('m', .65, .80), ('l', 1.15, 1.0)]       # name, scale, opacity
SPR = {}
for kn, (col, w, h, sep, r, st, pk) in KINDS.items():
    base = glow(col, w, h, sep, r, st, pk)
    for sn, k, op in SIZES:
        im = base.resize((max(6, int(w * k)), max(4, int(h * k))), Image.LANCZOS); im.putalpha(im.split()[3].point(lambda v, op=op: int(v * op)))
        im.save(B + f'hl-{kn}-{sn}.png'); SPR[(kn, sn)] = im
# ---- the still (10:09, lights frozen on the road): the same composition the watch builds
VX, VY = 235, 251
lanes = [(-0.62, 'cool', +1), (-0.28, 'amber', +1), (0.42, 'red', -1), (1.0, 'red', -1)]
import random; random.seed(7)
CARS = [dict(lane=random.randrange(4), ph=round(random.random(), 3), per=round(random.uniform(7, 11), 1)) for _ in range(7)]
json.dump({'cars': CARS, 'lanes': [[s, k, d] for s, k, d in lanes], 'vp': [VX, VY]}, open(B + 'cars.json', 'w'))
def place(c, t):
    sl, kn, dr = lanes[c['lane']]; ph = (t / c['per'] + c['ph']) % 1.0
    z = 1.0 - ph * .88 if dr > 0 else .12 + ph * .88; u = .12 / z
    y = VY + u * (H - VY + 30); x = VX + sl * (y - VY); sn = 's' if u < .38 else 'm' if u < .7 else 'l'
    return kn, sn, x, y
def render_still(t=6.0, text='1009'):
    base = clear.convert('RGBA')
    for c in CARS:
        kn, sn, x, y = place(c, t); sp = SPR[(kn, sn)]
        if -sp.width < x < W and -sp.height < y < H: base.alpha_composite(sp, (int(x - sp.width / 2), int(y - sp.height / 2))) if 0 <= x - sp.width / 2 < W - sp.width and 0 <= y - sp.height / 2 < H - sp.height else None
    mask = Image.new('L', (W, H), 0); md = ImageDraw.Draw(mask)
    def stamp(x, y):
        for dy in range(-R, R + 1, 2):
            hw = int(math.sqrt(max(0, R * R - dy * dy))); md.rectangle([x - hw, y + dy - 1, x + hw, y + dy], fill=255)
    for i, ch in enumerate(text):
        for pl in PATHS[ch]:
            for x, y in resample([tuple(p) for p in pl], 1.0): stamp(CX[i] + x, CY + y)
    # fog on top: opaque tiles / windows with alpha FOGA, holes where wiped
    fa = Image.new('L', (W, H), int(255 * FOGA)); fa.paste(0, (0, 0), mask); fa = ImageChops.multiply(fa, ImageChops.invert(dots))
    fg = fogrgb.convert('RGBA'); fg.putalpha(fa); base.alpha_composite(fg); return base.convert('RGB')
render_still().save(B + 'still.png'); render_still().save(D + 'concepts/build-still.png')
print('assets ok', {c: sum(len(p) for p in v) for c, v in PATHS.items()})
