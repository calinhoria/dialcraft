#!/usr/bin/env python3
"""Latte art clock mock v3. Base = the user's reference photo with the digits removed; foam digits (a new set) laid on it;
one POUR layer: a cover that is the same base photo, wiped open top to bottom across all four digits at once."""
import sys, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
D = '/Volumes/Projects/Projects/dialcraft/previews/clock-ideas/latte/'
W, H = 390, 450
BASE, SHEET, TAG = (sys.argv + [None] * 4)[1:4]
BASE = BASE or D + 'base-clean.png'; SHEET = SHEET or D + 'foam-sheet3.png'; TAG = TAG or 'v3'
fontp = '/private/tmp/claude-501/-Users-calinbelut--claude-spares-spare-XWgKkN/9f62a36f-1a72-4b37-82af-4978ede90f8a/scratchpad/hw/fonts/patrick-hand-400.ttf'
def load(p):
    im = Image.open(p).convert('RGB'); w, h = im.size; ch = int(w * H / W)
    if ch <= h: t = (h - ch) // 2; im = im.crop((0, t, w, t + ch))
    else: cw = int(h * W / H); l = (w - cw) // 2; im = im.crop((l, 0, l + cw, h))
    return im.resize((W, H), Image.LANCZOS)
base = load(BASE).convert('RGBA')
# ---- key the foam digits: bright against the crema, edges stay soft
sh = np.asarray(Image.open(SHEET).convert('RGB')).astype(float)
L = .299 * sh[..., 0] + .587 * sh[..., 1] + .114 * sh[..., 2]
bg = np.median(sh[L < np.percentile(L, 40)], axis=0)
hi = np.percentile(L, 94); lo = max(np.percentile(L, 70), L[L < np.percentile(L, 50)].mean() + 55)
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
        sub = mask[y0:y1, x0:x1]; ys = np.where(sub.any(1))[0]; xs = np.where(sub.any(0))[0]; pad = 14
        digs.append(sheet.crop((max(0, x0 + xs[0] - pad), max(0, y0 + ys[0] - pad), min(mw, x0 + xs[-1] + 1 + pad), min(mh, y0 + ys[-1] + 1 + pad))))
print('digits cut', len(digs), [d.size for d in digs]); assert len(digs) == 10
DH = 150
raw = [d.resize((int(d.width * DH / d.height), DH), Image.LANCZOS) for d in digs]
avg = sum(r.width for r in raw) / 10; XS = min(1.0, 76.0 / avg); print('avg w', round(avg), 'XS', round(XS, 2))
cells = [r.resize((max(20, int(r.width * XS)), DH), Image.LANCZOS) for r in raw]
foamcol = tuple(int(v) for v in np.median(np.asarray(cells[0])[..., :3][np.asarray(cells[0])[..., 3] > 230], axis=0))
TOP, GAP = 138, 8; text = '10:09'
tw = sum(cells[int(c)].width if c != ':' else 28 for c in text) + GAP * (len(text) - 1); x = (W - tw) / 2; boxes = []
for c in text:
    if c == ':': boxes.append((':', x, TOP)); x += 28 + GAP
    else: boxes.append((c, x, TOP)); x += cells[int(c)].width + GAP
# ---- the poured scene: base + foam digits (a soft shadow, then the foam)
poured = base.copy(); sd = Image.new('RGBA', (W, H), (0, 0, 0, 0))
for c, x0, y0 in boxes:
    if c == ':': continue
    s = Image.new('RGBA', cells[int(c)].size, (20, 8, 0, 0)); s.putalpha(cells[int(c)].split()[3].point(lambda v: int(v * .30)).filter(ImageFilter.GaussianBlur(4))); sd.alpha_composite(s, (int(x0 + 2), int(y0 + 4)))
poured.alpha_composite(sd)
for c, x0, y0 in boxes:
    if c == ':':
        for yy in (TOP + DH * .32, TOP + DH * .72):
            d = Image.new('RGBA', (72, 72), (0, 0, 0, 0)); dd = ImageDraw.Draw(d); dd.ellipse([16, 16, 56, 56], fill=foamcol + (80,)); dd.ellipse([22, 22, 50, 50], fill=foamcol + (255,)); d = d.filter(ImageFilter.GaussianBlur(2.4))
            poured.alpha_composite(d, (int(x0 + 14 - 36), int(yy - 36)))
        continue
    poured.alpha_composite(cells[int(c)], (int(x0), int(y0)))
fnt = ImageFont.truetype(fontp, 36); fsm = ImageFont.truetype(fontp, 32); TXT = (246, 236, 220)
def label(im):
    im = im.convert('RGBA'); d = ImageDraw.Draw(im)
    s = 'TUE 1'; w = d.textlength(s, font=fnt); d.text(((W - w) / 2, 52), s, font=fnt, fill=TXT)
    r = '8670      86      75%'; w = d.textlength(r, font=fsm); d.text(((W - w) / 2, 372), r, font=fsm, fill=TXT); return im
# ---- POUR: one front moving down through ALL digits at once; edge wavy and soft, a thin bright stream line at the front.
y0, y1 = TOP - 14, TOP + DH + 14; FR = 14; out = []; N = 34
xs_ = np.arange(W)
for k in range(N + 12):
    t = min(1.0, k / N); t = t * t * (3 - 2 * t)                 # ease in and out
    front = y0 + (y1 - y0 + 2 * FR) * t - FR
    wav = 5 * np.sin(xs_ / 11.0 + k * .25) + 3 * np.sin(xs_ / 5.3 - k * .4)
    yy = np.arange(H)[:, None]; edge = front + wav[None, :]
    m = np.clip((edge - yy) / FR + .5, 0, 1)                     # 1 above the front = poured, 0 below = still covered
    m = m * ((yy >= y0 - 2) & (yy <= y1 + 2)) + (yy < y0 - 2) * 0.0 + (yy > y1 + 2) * 0.0
    if t >= 1.0: m = np.where((yy >= y0 - 2) & (yy <= y1 + 2), 1.0, m)
    mk = Image.fromarray((m * 255).astype('uint8'))
    frame = Image.composite(poured, base, mk)
    if 0 < t < 1:                                                 # the milk stream meets the crema: a thin soft light band at the front
        glow = Image.new('RGBA', (W, H), (0, 0, 0, 0)); gd = ImageDraw.Draw(glow)
        for xx in range(0, W, 3):
            yv = front + wav[xx]; gd.line([xx, yv - 1, xx, yv + 2], fill=(255, 244, 226, 90))
        frame = frame.convert('RGBA'); frame.alpha_composite(glow.filter(ImageFilter.GaussianBlur(1.6)))
    out.append(label(frame).convert('RGB'))
out += [out[-1]] * 18
out[-1].save(D + f'latte-final-{TAG}.png')
sc = .62; sm = [o.resize((int(W * sc), int(H * sc)), Image.LANCZOS).quantize(colors=128, dither=Image.Dither.NONE).convert('RGB') for o in out]
sm[0].save(D + f'latte-mock-{TAG}.gif', save_all=True, append_images=sm[1:], duration=55, loop=0, optimize=True)
w, h = sm[0].size; pick = [2, 10, 16, 22, 28, 40]; sheetim = Image.new('RGB', (w * 3, h * 2))
for k, i in enumerate(pick): sheetim.paste(sm[min(i, len(sm) - 1)], ((k % 3) * w, (k // 3) * h))
sheetim.save(D + f'latte-frames-{TAG}.png'); print('frames', len(out))
