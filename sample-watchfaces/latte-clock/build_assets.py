#!/usr/bin/env python3
"""Latte Clock assets. art/swirl-coffee.png = the user's reference latte with the digits removed (GPT Image edit); art/foam-digits-sheet.png =
ten hand-poured foam digits on crema (GPT Image, the reference as style). Cuts ten equal cells (ink centred), a dim copy for always-on, a foam
colon taken from the digit's own stroke, and the 390 x 450 scene. Run: python3 build_assets.py"""
import json, os
import numpy as np
from PIL import Image, ImageFilter, ImageDraw, ImageChops
D = os.path.dirname(os.path.abspath(__file__)) + '/'; B = D + 'build/'
W, H = 390, 450
DH, TARGET_W = 140, 62.0
# ---- the scene: the swirl coffee, cropped to the screen's shape
im = Image.open(D + 'art/swirl-coffee.png').convert('RGB'); w, h = im.size; ch = int(w * H / W); t = (h - ch) // 2
scene = im.crop((0, t, w, t + ch)).resize((W, H), Image.LANCZOS); scene.save(B + 'scene.png')
# ---- key the foam by brightness (feathered edges kept) and cut the ten digits
sh = np.asarray(Image.open(D + 'art/foam-digits-sheet.png').convert('RGB')).astype(float)
L = .299 * sh[..., 0] + .587 * sh[..., 1] + .114 * sh[..., 2]
bg = np.median(sh[L < np.percentile(L, 40)], axis=0); hi = np.percentile(L, 94); lo = max(np.percentile(L, 70), L[L < np.percentile(L, 50)].mean() + 55)
a = np.clip((L - lo) / max(1, hi - lo), 0, 1); a = a * a * (3 - 2 * a); al = a[..., None]
fg = np.clip((sh - bg * (1 - al)) / np.maximum(al, .05), 0, 255)
sheet = Image.fromarray(np.dstack([fg, a * 255]).astype('uint8'), 'RGBA'); mask = a > .35
def runs(v, minlen):
    on = v > 0; out = []; s = None
    for i, x in enumerate(on):
        if x and s is None: s = i
        if not x and s is not None:
            if i - s >= minlen: out.append((s, i))
            s = None
    if s is not None and len(on) - s >= minlen: out.append((s, len(on)))
    return out
digs = []; mh, mw = mask.shape
for (y0, y1) in runs(np.convolve(mask.sum(1), np.ones(15), 'same') > 25, int(mh * .05)):
    band = mask[y0:y1]
    for (x0, x1) in runs(np.convolve(band.sum(0), np.ones(15), 'same') > 20, int(mw * .02)):
        sub = mask[y0:y1, x0:x1]; ys = np.where(sub.any(1))[0]; xs = np.where(sub.any(0))[0]; pad = 12
        digs.append(sheet.crop((max(0, x0 + xs[0] - pad), max(0, y0 + ys[0] - pad), min(mw, x0 + xs[-1] + 1 + pad), min(mh, y0 + ys[-1] + 1 + pad))))
assert len(digs) == 10, len(digs)
raw = [d.resize((int(d.width * DH / d.height), DH), Image.LANCZOS) for d in digs]
avg = sum(r.width for r in raw) / 10; XS = min(1.0, TARGET_W / avg)
cells = [r.resize((max(20, int(r.width * XS)), DH), Image.LANCZOS) for r in raw]
CW = max(c.width for c in cells) + 6
def centre(c, W_, H_):                                           # equal cell, the digit's ink centred on both axes (a digit set must be one cell size)
    bb = c.split()[3].point(lambda v: 255 if v > 40 else 0).getbbox(); ink = c.crop(bb); o = Image.new('RGBA', (W_, H_), (0, 0, 0, 0)); o.paste(ink, ((W_ - ink.width) // 2, (H_ - ink.height) // 2), ink); return o
eq = [centre(c, CW, DH) for c in cells]
def dim(c, k=.5):                                                # always-on: the same foam at half brightness, a little greyer
    r = np.asarray(c).astype(float); r[..., :3] = r[..., :3] * k * np.array([1, .97, .92]); return Image.fromarray(np.clip(r, 0, 255).astype('uint8'), 'RGBA')
for i, c in enumerate(eq): c.save(B + f'd{i}.png'); dim(c).save(B + f'dim{i}.png')
# ---- colon: a foam disc textured from the stem of the 1
one = eq[1]; a1 = np.asarray(one.split()[3]).astype(np.uint8); core = Image.fromarray(a1).filter(ImageFilter.MinFilter(15)); ca = np.asarray(core).astype(float)
cy_, cx_ = np.unravel_index(np.argmax(ca + np.arange(ca.shape[0])[:, None] * 0.0), ca.shape); R_ = 17
cx_ = int(np.clip(cx_, R_, CW - R_)); cy_ = int(np.clip(cy_ + 12, R_, DH - R_))
patch = one.crop((cx_ - R_, cy_ - R_, cx_ + R_, cy_ + R_)).convert('RGB'); S = 2 * R_
disc = Image.new('L', (S, S), 0); ImageDraw.Draw(disc).ellipse([2, 2, S - 3, S - 3], fill=255); disc = disc.filter(ImageFilter.GaussianBlur(1.6))
dot = Image.new('RGBA', (S + 8, S + 8), (0, 0, 0, 0)); dot.paste(patch, (4, 4)); aa = Image.new('L', (S + 8, S + 8), 0); aa.paste(disc, (4, 4)); dot.putalpha(aa)
col = Image.new('RGBA', (S + 8, DH), (0, 0, 0, 0))                           # two foam dots, one above the other, at a third and two thirds of the digit height
for f in (.31, .69): col.alpha_composite(dot, (0, int(DH * f - dot.height / 2)))
col.save(B + 'colon.png'); dim(col).save(B + 'colon-dim.png')
json.dump({'CW': CW, 'DH': DH}, open(B + 'geometry.json', 'w'))
print('digits', len(eq), 'cell', CW, 'x', DH, 'colon', col.size)
