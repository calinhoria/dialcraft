#!/usr/bin/env python3
"""Latte art clock mock v2: hand-poured foam digits keyed out by brightness (feathered edges kept), poured top to bottom over a swirl-rich crema."""
import sys, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
sys.path.insert(0, '/private/tmp/claude-501/-Users-calinbelut--claude-spares-spare-XWgKkN/9f62a36f-1a72-4b37-82af-4978ede90f8a/scratchpad/hw')
from trace import thin, trace
D = '/Volumes/Projects/Projects/dialcraft/previews/clock-ideas/latte/'
W, H = 390, 450
SHEET = sys.argv[1] if len(sys.argv) > 1 else D + 'foam-sheet2.png'; CREMA = sys.argv[2] if len(sys.argv) > 2 else D + 'crema2.png'; TAG = sys.argv[3] if len(sys.argv) > 3 else 'v2'
# ---- key the foam by brightness against the crema colour
im = Image.open(SHEET).convert('RGB'); sh = np.asarray(im).astype(float)
L = 0.299 * sh[..., 0] + 0.587 * sh[..., 1] + 0.114 * sh[..., 2]
bgc = np.median(sh[L < np.percentile(L, 40)], axis=0); print('crema colour', bgc.astype(int))
L0, L1 = 128.0, 205.0                       # foam is ~220, the caramel halo ~140, crema ~60
a = np.clip((L - L0) / (L1 - L0), 0, 1)
a = a * a * (3 - 2 * a); al = a[..., None]
fg = np.clip((sh - bgc * (1 - al)) / np.maximum(al, 0.05), 0, 255)
rgba = np.dstack([fg, a * 255]).astype('uint8'); sheet = Image.fromarray(rgba, 'RGBA'); mask = a > 0.35
# ---- cut: 3 rows, digits by gaps
def runs(v, minlen):
    on = v > 0; out = []; s = None
    for i, x in enumerate(on):
        if x and s is None: s = i
        if not x and s is not None:
            if i - s >= minlen: out.append((s, i))
            s = None
    if s is not None and len(on) - s >= minlen: out.append((s, len(on)))
    return out
mh = mask.shape[0]; digits = []
# smooth projections so thin wisps do not split a digit
rowp = np.convolve(mask.sum(1), np.ones(15), 'same')
for (y0, y1) in runs(rowp > 25, int(mh * 0.05)):
    band = mask[y0:y1]; colp = np.convolve(band.sum(0), np.ones(15), 'same')
    for (x0, x1) in runs(colp > 20, int(mask.shape[1] * 0.02)):
        sub = mask[y0:y1, x0:x1]; ys = np.where(sub.any(1))[0]; xs = np.where(sub.any(0))[0]
        pad = 14; box = (max(0, x0 + xs[0] - pad), max(0, y0 + ys[0] - pad), min(mask.shape[1], x0 + xs[-1] + 1 + pad), min(mh, y0 + ys[-1] + 1 + pad)); digits.append(sheet.crop(box))
print('digits cut', len(digits), [d.size for d in digits]); assert len(digits) == 10, 'expected 10 digits'
DH = 132
raw = [d.resize((int(d.width * DH / d.height), DH), Image.LANCZOS) for d in digits]
avg = sum(r.width for r in raw) / 10; XS = min(1.0, 72.0 / avg); print('avg width', avg, 'XS', XS)
def thick(im):
    a = im.split()[3].filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(0.8)); out = im.copy(); out.putalpha(a)
    rgb = np.asarray(out.convert('RGB')).astype(float) * 1.12 + 6; out = Image.fromarray(np.clip(rgb, 0, 255).astype('uint8')).convert('RGBA'); out.putalpha(a); return out
cells = [thick(r.resize((max(20, int(r.width * XS)), DH), Image.LANCZOS)) for r in raw]
paths = []; RBs = []
for c in cells:
    m = (np.asarray(c.split()[3]) > 150).astype(np.uint8); sk = thin(m); pl = trace(sk)
    pts = [(float(x), float(y)) for p in pl for (y, x) in p]
    thick = m.sum() / max(1, len(pts)); RBs.append(thick * 0.5 + 12); paths.append(pts)
print('widths', [c.width for c in cells], 'stroke', [round(r * 2 - 24) for r in RBs])
def load(p):
    im = Image.open(p).convert('RGB'); w, h = im.size; ch = int(w * H / W); t = (h - ch) // 2
    return im.crop((0, t, w, t + ch)).resize((W, H), Image.LANCZOS)
cr = np.asarray(load(CREMA).convert('RGB')).astype(float) / 255.0
lum = (cr * np.array([.3, .59, .11])).sum(2, keepdims=True)
tone = np.array([0.50, 0.27, 0.11])                                  # whites become deep caramel, browns stay dark
cr = cr * 0.62 * (1 - lum) + tone * lum ** 1.0 * 1.15
yy, xx = np.mgrid[0:H, 0:W]; vig = 1 - 0.75 * (((xx - W / 2) / (W * .62)) ** 2 + ((yy - H / 2) / (H * .62)) ** 2); cr = cr * np.clip(vig, .22, 1)[..., None]
crema = Image.fromarray(np.clip(cr * 255, 0, 255).astype('uint8')).convert('RGBA'); crema.convert('RGB').save(D + 'crema2-toned.png')
TXT = (243, 232, 214); fontp = '/private/tmp/claude-501/-Users-calinbelut--claude-spares-spare-XWgKkN/9f62a36f-1a72-4b37-82af-4978ede90f8a/scratchpad/hw/fonts/patrick-hand-400.ttf'
TOP, GAP = 145, 10; text = '10:09'
tw = sum(cells[int(c)].width if c != ':' else 26 for c in text) + GAP * (len(text) - 1); x = (W - tw) / 2; boxes = []
for c in text:
    if c == ':': boxes.append((':', x, TOP)); x += 26 + GAP
    else: boxes.append((c, x, TOP)); x += cells[int(c)].width + GAP
foamcol = tuple(int(v) for v in np.median(np.asarray(cells[0])[..., :3][np.asarray(cells[0])[..., 3] > 230], axis=0)); print('foam colour', foamcol)
under = crema.copy(); drop = Image.new('RGBA', (W, H), (0, 0, 0, 0))
for c, x0, y0 in boxes:
    if c == ':': continue
    s = Image.new('RGBA', cells[int(c)].size, (15, 6, 0, 0)); s.putalpha(cells[int(c)].split()[3].point(lambda v: int(v * .35)).filter(ImageFilter.GaussianBlur(5))); drop.alpha_composite(s, (int(x0 + 3), int(y0 + 5)))
under.alpha_composite(drop)
for c, x0, y0 in boxes:
    if c == ':':
        for yy in (TOP + DH * .30, TOP + DH * .72):
            d = Image.new('RGBA', (64, 64), (0, 0, 0, 0)); dd = ImageDraw.Draw(d); dd.ellipse([18, 18, 46, 46], fill=foamcol + (70,)); dd.ellipse([23, 23, 41, 41], fill=foamcol + (255,)); d = d.filter(ImageFilter.GaussianBlur(2.2))
            under.alpha_composite(d, (int(x0 + 13 - 32), int(yy - 32)))
        continue
    under.alpha_composite(cells[int(c)], (int(x0), int(y0)))
# reveal: left to right digit by digit, each poured TOP TO BOTTOM along its own centre line
seq = []
for c, x0, y0 in boxes:
    if c == ':': continue
    i = int(c); pts = sorted(paths[i], key=lambda p: (p[1], p[0])); seq += [(x0 + px, y0 + py, RBs[i]) for px, py in pts[::2]]
mask = Image.new('L', (W, H), 0); md = ImageDraw.Draw(mask)
for c, x0, y0 in boxes:
    if c == ':': md.rectangle([x0 - 14, TOP - 6, x0 + 40, TOP + DH + 6], fill=255)
fnt = ImageFont.truetype(fontp, 36); fsm = ImageFont.truetype(fontp, 32)
def label(imr):
    im = imr.convert('RGBA'); d = ImageDraw.Draw(im)
    s = 'TUE 1'; w = d.textlength(s, font=fnt); d.text(((W - w) / 2, 52), s, font=fnt, fill=TXT)
    r = '8670      86      75%'; w = d.textlength(r, font=fsm); d.text(((W - w) / 2, 372), r, font=fsm, fill=TXT); return im
out = []; step = 5; f = 0; total = len(seq)
while f < total + step * 8:
    n = min(total, f)
    for (x0, y0, rb) in seq[max(0, n - step):n]: md.ellipse([x0 - rb, y0 - rb, x0 + rb, y0 + rb], fill=255)
    out.append(label(Image.composite(under, crema, mask)).convert('RGB')); f += step
out += [out[-1]] * 14; out[-1].save(D + f'latte-final-{TAG}.png')
sc = 0.62; sm = [o.resize((int(W * sc), int(H * sc)), Image.LANCZOS).quantize(colors=128, dither=Image.Dither.NONE).convert('RGB') for o in out]
sm[0].save(D + f'latte-mock-{TAG}.gif', save_all=True, append_images=sm[1:], duration=50, loop=0, optimize=True); print('frames', len(out))
