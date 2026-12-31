#!/usr/bin/env python3
"""Toy Train assets (Pillow + numpy only). art/*.png are GPT Image generations (style reference: previews/toy-train/meadow.png).
Cuts: sky, 5 tiling strips (2 pictures of 390 px each), toy pools per layer (sprites on one canvas size per layer), the two trains (no track,
no digits), 12 wheel discs per theme, 4 smoke pictures, the track (drawn from a sampled sleeper + rail), ten digits in equal cells.
Run: python3 build_assets.py   -> build/*.png + build/geometry.json"""
import json, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops
D = os.path.dirname(os.path.abspath(__file__)) + '/'; A = D + 'art/'; B = D + 'build/'
W, H = 390, 450
S = W / 1024.0                                             # the train pictures are 1024 wide: scale so the whole train spans the screen
def keyed(path):
    a = np.asarray(Image.open(path).convert('RGB')).astype(np.float32); R, G, Bc = a[..., 0], a[..., 1], a[..., 2]
    al = np.clip(1 - (np.minimum(R, Bc) - G) / 200.0, 0, 1); al = np.where(al < .08, 0, np.where(al > .96, 1, al)); al3 = al[..., None]
    rgb = np.clip(np.where(al3 > .02, (a - np.array([255., 0, 255.]) * (1 - al3)) / np.maximum(al3, .02), a), 0, 255)
    return Image.fromarray(np.dstack([rgb, al * 255]).astype(np.uint8), 'RGBA')
def bbox_a(im, thr=40):
    return im.split()[3].point(lambda v: 255 if v > thr else 0).getbbox()
def trim(im): bb = bbox_a(im); return im.crop(bb) if bb else im
geo = {}
# ---- sky: 390 x 450 from the 1024 x 1536 painting
sk = Image.open(A + 'sky.png').convert('RGB'); sk = sk.resize((W, int(sk.height * W / sk.width)), Image.LANCZOS); sky_img = sk.crop((0, 0, W, H)).convert('RGB')
# a lawn under everything (y >= 308): the bottom colours of the fence strip's lawn, darker towards the bottom, so no sky shows below the track
_f = keyed(A + 'strip-fence.png'); _f = trim(_f); _a = np.asarray(_f).astype(np.float32); _ok = _a[..., 3] > 200; _c = _a[int(_a.shape[0] * .85):, :, :3][_ok[int(_a.shape[0] * .85):]].mean(axis=0)
lawn = Image.new('RGB', (W, H - 308)); ld = ImageDraw.Draw(lawn)
for y in range(H - 308): k = 1 - 0.30 * y / (H - 308); ld.line([0, y, W, y], fill=tuple(int(v * k) for v in _c))
_m = keyed(A + 'strip-mid.png'); _m = trim(_m); _b = np.asarray(_m).astype(np.float32); _mo = _b[..., 3] > 200; _mc = _b[int(_b.shape[0] * .8):, :, :3][_mo[int(_b.shape[0] * .8):]].mean(axis=0)
ImageDraw.Draw(sky_img).rectangle([0, 214, W, 308], fill=tuple(int(v) for v in _mc))          # behind the hills: the colour of the mid hills' foot
sky_img.paste(lawn, (0, 308)); sky_img.save(B + 'sky.png')
# ---- tiling strips: crop to content, scale so ONE period is 780 px, cross-fade the seam, cut into two 390 px pictures
def strip(name, band_h, bottom_y):
    # scale to 780 wide, keep the LEFT half as picture A and its mirror image as picture B: the loop A|B is seamless by construction (no cross-fade ghost)
    im = keyed(A + f'strip-{name}.png'); im = trim(im)
    h = int(round(im.height * 780.0 / im.width)); im = im.resize((780, h), Image.LANCZOS)
    if band_h: im = im.resize((780, band_h), Image.LANCZOS); h = band_h
    a = im.crop((0, 0, W, h)); b = a.transpose(Image.FLIP_LEFT_RIGHT)
    for k, pic in enumerate((a, b)):
        c = Image.new('RGBA', (W, h), (0, 0, 0, 0)); c.paste(pic, (0, 0)); c.save(B + f'strip-{name}-{k}.png')
    geo['strip-' + name] = {'h': h, 'y': bottom_y - h}
    print('strip', name, 780, h)
strip('far', 0, 218); strip('mid', 0, 268); strip('fence', 0, 316); strip('front', 96, 450)
# ---- toy pools: cut the sheets on the grid, trim, scale to the layer's height, one canvas per layer (bottom-centred)
def pool(name, cols, n, target_h, maxw, keepy=False):
    im = keyed(A + f'toys-{name}.png'); cw, ch = im.width // cols, im.height // 3; spr = []
    for i in range(n):
        r, c = divmod(i, cols); cell = im.crop((c * cw, r * ch, (c + 1) * cw, (r + 1) * ch)); t = trim(cell)
        if t.width < 20: continue
        k = min(target_h / t.height, maxw / t.width); spr.append(t.resize((max(8, int(t.width * k)), max(8, int(t.height * k))), Image.LANCZOS))
    cw2 = max(s.width for s in spr); ch2 = max(s.height for s in spr); files = []
    for j, s in enumerate(spr):
        c = Image.new('RGBA', (cw2, ch2), (0, 0, 0, 0)); c.paste(s, ((cw2 - s.width) // 2, ch2 - s.height), s); c.save(B + f'toy-{name}-{j}.png'); files.append(f'toy-{name}-{j}.png')
    geo['toys-' + name] = {'w': cw2, 'h': ch2, 'n': len(files)}; print('pool', name, len(files), cw2, ch2)
pool('sky', 4, 8, 44, 90); pool('far', 4, 8, 78, 80); pool('mid', 4, 9, 118, 100); pool('fence', 4, 10, 66, 90); pool('front', 4, 10, 72, 78)
# ---- the trains: keep y 505..930 (above the rails), no track; the track is drawn separately
TY0, TY1 = 505, 931
for th in ('tin', 'wood'):
    t = keyed(A + f'train-{th}.png'); a = np.asarray(t).copy(); a[TY1:, :, 3] = 0; t = Image.fromarray(a, 'RGBA').crop((0, TY0, 1024, TY1))
    a = np.asarray(t).copy(); a[:168, 770:, 3] = 0 if False else a[:168, 770:, 3]; t = Image.fromarray(a, 'RGBA')
    geo['train-' + th] = {}
    # smoke puffs are cut away from the body (animated separately): erase the chimney smoke region above the chimney top
    a = np.asarray(t).copy(); a[:150, 740:1010, 3] = 0; t0 = Image.fromarray(a, 'RGBA')
    t0 = t0.resize((W, int(round(t0.height * S))), Image.LANCZOS); t0.save(B + f'train-{th}.png'); geo['train-' + th] = {'w': t0.width, 'h': t0.height}
    # wheel discs (cut from the full-resolution layer, kept as the static look underneath and as rotating sprites on top)
    WH = [(65, 907, 22), (118, 907, 22), (215, 907, 22), (268, 907, 22), (361, 907, 22), (457, 907, 22), (512, 907, 22), (608, 907, 22), (662, 907, 22), (787, 875, 52), (870, 905, 28), (929, 898, 28)]
    full = keyed(A + f'train-{th}.png')
    PERIOD = [45] * 9 + [30, 45, 45]                         # degrees after which the wheel looks the same again (8 spokes; the big driving wheel has 12)
    for i, (x, y, r) in enumerate(WH):
        c = full.crop((x - r, y - r, x + r, y + r)); m = Image.new('L', c.size, 0); ImageDraw.Draw(m).ellipse([1, 1, c.width - 2, c.height - 2], fill=255); m = m.filter(ImageFilter.GaussianBlur(1.2))
        c.putalpha(ImageChops.multiply(c.split()[3], m)); d = max(8, 2 * int(round(r * S))); c = c.resize((d, d), Image.LANCZOS)
        per = PERIOD[i]
        if th == 'tin' and i >= 9:                             # the connecting rod stays in the train layer: take its light grey out of the turning discs
            _a = np.asarray(c).astype(int); _g = (_a[..., 0] > 170) & (_a[..., 1] > 170) & (_a[..., 2] > 160) & (np.abs(_a[..., 0] - _a[..., 2]) < 45)
            _m = Image.fromarray((_g * 255).astype('uint8')).filter(ImageFilter.MaxFilter(3)); c.putalpha(ImageChops.subtract(c.split()[3], _m))
        if th == 'wood':                                       # wooden wheels are plain discs: four dark grooves make the turning visible (period 90)
            cd = ImageDraw.Draw(c); cx = cy = d / 2
            for k in range(4):
                import math
                a = math.radians(k * 90 + 20); cd.line([cx + math.cos(a) * d * .16, cy + math.sin(a) * d * .16, cx + math.cos(a) * d * .46, cy + math.sin(a) * d * .46], fill=(120, 70, 28, 255), width=max(1, int(d / 14)))
            per = 90
        c.save(B + f'wheel-{th}-{i}.png')                      # one picture per wheel: the watch turns it natively (pivot at its centre)
    geo['wheels'] = [[round((x) * S, 1), round((y - TY0) * S, 1), max(8, 2 * int(round(r * S)))] for x, y, r in WH]
    # smoke: the three puffs cut from the tin picture only (same for both themes)
    if th == 'tin':
        P = [(876, 556, 50), (921, 603, 36), (951, 644, 28)]
        big = full.crop((826, 506, 926, 606)); big = trim(big)
        _m = Image.new('L', big.size, 0); ImageDraw.Draw(_m).ellipse([3, 3, big.width - 4, big.height - 4], fill=255); _m = _m.filter(ImageFilter.GaussianBlur(big.width * .08))
        big.putalpha(ImageChops.multiply(big.split()[3], _m))                                  # a soft round puff (the cut-out had straight edges)
        sizes = [(14, 1.0), (24, 1.0), (34, .85), (44, .5)]
        for k, (d, al) in enumerate(sizes):
            s = big.resize((d, d), Image.LANCZOS); a2 = s.split()[3].point(lambda v, al=al: int(v * al)); s.putalpha(a2); c = Image.new('RGBA', (46, 46), (0, 0, 0, 0)); c.paste(s, ((46 - d) // 2, (46 - d) // 2), s); c.save(B + f'smoke-{k}.png')
# ---- the track: rail + sleepers drawn at a 780/20 = 39 px period, two pictures of 390 px
tin = Image.open(A + 'src-train-tin.png').convert('RGB')
sleeper = tin.crop((6 * 2, 935, 55 * 2, 966)).convert('RGBA')                        # one sleeper (two blocks) sampled from the picture
sleeper = keyed_sl = sleeper
sl = np.asarray(sleeper).astype(np.float32); R, G, Bc = sl[..., 0], sl[..., 1], sl[..., 2]
al = np.clip(1 - (np.minimum(R, Bc) - G) / 200.0, 0, 1); al = np.where(al < .5, 0, 1.0); sleeper.putalpha(Image.fromarray((al * 255).astype('uint8')))
sleeper = trim(sleeper); sw = 30; sh = 14; sleeper = sleeper.resize((sw, sh), Image.LANCZOS)
rail_col = np.asarray(tin.crop((622, 924, 626, 940))).mean(axis=1).astype(int)       # the rail's vertical colour ramp
TRH = 12; track = Image.new('RGBA', (780, TRH + sh - 4), (0, 0, 0, 0)); td = ImageDraw.Draw(track)
for k in range(20): track.alpha_composite(sleeper, (k * 39 + (39 - sw) // 2, TRH - 5))
for y in range(8):                                                                    # an 8 px steel rail on top of the sleepers
    col = tuple(int(v) for v in rail_col[min(len(rail_col) - 1, y * 2)]) + (255,); td.line([0, TRH - 8 + y, 780, TRH - 8 + y], fill=col)
for k in (0, 1):
    pic = Image.new('RGBA', (W, track.height), (0, 0, 0, 0)); pic.paste(track.crop((k * W, 0, k * W + W, track.height)), (0, 0)); pic.save(B + f'track-{k}.png')
geo['track'] = {'h': track.height, 'period': 39}
# ---- digits: key, cut with projections, equal cells
sheet = keyed(A + 'digits.png'); al = np.asarray(sheet.split()[3]) > 90
def runs(v, minlen):
    on = v > 0; out = []; s = None
    for i, x in enumerate(on):
        if x and s is None: s = i
        if not x and s is not None:
            if i - s >= minlen: out.append((s, i))
            s = None
    if s is not None and len(on) - s >= minlen: out.append((s, len(on)))
    return out
dg = []
for (y0, y1) in runs(np.convolve(al.sum(1), np.ones(9), 'same') > 12, 60):
    band = al[y0:y1]
    for (x0, x1) in runs(np.convolve(band.sum(0), np.ones(9), 'same') > 12, 40):
        sub = al[y0:y1, x0:x1]; ys = np.where(sub.any(1))[0]; xs = np.where(sub.any(0))[0]; dg.append(sheet.crop((x0 + xs[0] - 4, y0 + ys[0] - 4, x0 + xs[-1] + 5, y0 + ys[-1] + 5)))
assert len(dg) == 10, len(dg)
DHP = 62; raw = [d.resize((int(d.width * DHP / d.height), DHP), Image.LANCZOS) for d in dg]; CW = max(r.width for r in raw) + 2
def eq(c, k=1.0):
    o = Image.new('RGBA', (CW, DHP), (0, 0, 0, 0)); o.paste(c, ((CW - c.width) // 2, 0), c)
    if k != 1.0: a = np.asarray(o).astype(np.float32); a[..., :3] = a[..., :3] * k; o = Image.fromarray(np.clip(a, 0, 255).astype('uint8'), 'RGBA')
    return o
for i, c in enumerate(raw): eq(c).save(B + f'd{i}.png'); eq(c, .45).save(B + f'dim{i}.png')
col = Image.new('RGBA', (16, DHP), (0, 0, 0, 0)); cd = ImageDraw.Draw(col)
for yy in (.30, .72): cd.ellipse([2, int(DHP * yy) - 6, 14, int(DHP * yy) + 6], fill=(250, 240, 222, 255), outline=(235, 215, 190, 255))
col.save(B + 'colon.png'); col2 = col.copy(); a = np.asarray(col2).astype(np.float32); a[..., :3] *= .45; Image.fromarray(a.astype('uint8'), 'RGBA').save(B + 'colon-dim.png')
geo['digits'] = {'w': CW, 'h': DHP}
json.dump(geo, open(B + 'geometry.json', 'w'), indent=1); print('geometry', {k: v for k, v in geo.items() if k in ('train-tin', 'digits', 'track')})

# ---- diagnostic discs (DIAG=1 node gen.js): a big blue disc with an arrow and a gold pin, to see exactly how a turning picture behaves on the watch
dg = Image.new('RGBA', (70, 70), (0, 0, 0, 0)); dd = ImageDraw.Draw(dg)
dd.ellipse([1, 1, 68, 68], fill=(70, 120, 230, 255), outline=(20, 30, 80, 255), width=2)
dd.polygon([(35, 8), (47, 30), (39, 30), (39, 60), (31, 60), (31, 30), (23, 30)], fill=(255, 255, 255, 255))
dd.ellipse([29, 8, 41, 20], fill=(255, 214, 0, 255), outline=(60, 30, 0, 255)); dg.save(B + 'diag.png')
