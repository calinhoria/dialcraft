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

# ---- the barista: hand + jug sprite, keyed from magenta
SPR = sys.argv[4] if len(sys.argv) > 4 else D + 'barista.png'
sp = np.asarray(Image.open(SPR).convert('RGB')).astype(float)
R_, G_, B_ = sp[..., 0], sp[..., 1], sp[..., 2]
ka = np.clip(1 - (np.minimum(R_, B_) - G_) / 200.0, 0, 1); ka = np.where(ka < .06, 0, ka)
kal = ka[..., None]; unm = np.clip((sp - np.array([255., 0, 255.]) * (1 - kal)) / np.maximum(kal, .05), 0, 255)
bar = Image.fromarray(np.dstack([unm, ka * 255]).astype('uint8'), 'RGBA'); bb = bar.getbbox(); bar = bar.crop(bb)
SH = 640; bar = bar.resize((int(bar.width * SH / bar.height), SH), Image.LANCZOS)
print('barista sprite', bar.size)
def tip_of(im):                         # top-most opaque pixel row, centre of its run = the spout tip
    a = np.asarray(im.split()[3]); ys = np.where((a > 128).any(1))[0]; y = ys[0]; xs = np.where(a[y + 2] > 128)[0]; return int(xs.mean()), int(y + 2)
# milk stream + foam at the tip (drawn each frame, it wiggles with the jug)
def foam_tip(frame, x, y, t):
    g = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(g)
    for k, (r, al) in enumerate([(36, 55), (25, 125), (15, 240)]):
        d.ellipse([x - r, y - r * .8, x + r, y + r * .8], fill=foamcol + (al,))
    for q in range(5):                        # a few bubbles/ripples round the tip
        ang = t * .6 + q * 1.3; rx = x + math.cos(ang) * 32; ry = y + math.sin(ang) * 22; d.ellipse([rx - 4, ry - 4, rx + 4, ry + 4], fill=foamcol + (150,))
    frame.alpha_composite(g.filter(ImageFilter.GaussianBlur(1.3)))
def place_barista(frame, tx, ty, ang):
    im = bar.rotate(ang, resample=Image.BICUBIC, expand=True, center=(bar.width / 2, bar.height * .85))
    cx, cy = tip_of(im); frame.alpha_composite(im, (int(tx - cx), int(ty - cy)))
# ---- timeline: enter from the bottom -> pour top to bottom with a wiggle -> leave out the bottom
Y0, Y1 = TOP + 14, TOP + DH + 34; CXm = W / 2 + 6; FR = 10
IN, POUR, OUT = 14, 46, 12; frames = []
xs_ = np.arange(W); yy = np.arange(H)[:, None]
def tip_state(k):
    if k < IN:                      # rising from below the screen to the first line
        e = k / (IN - 1); e = 1 - (1 - e) ** 3; return CXm, H + 120 - (H + 120 - Y0) * e, 0.0, 0.0
    if k < IN + POUR:
        t = (k - IN) / (POUR - 1); t = t * t * (3 - 2 * t); ty = Y0 + (Y1 - Y0) * t
        wig = math.sin((k - IN) * 0.62) * 22 * (0.55 + 0.45 * math.sin(t * 3.1))           # barista wiggle, left-right
        return CXm + wig, ty, -wig * 0.45, t
    e = (k - IN - POUR) / (OUT - 1); e = e * e; return CXm, Y1 + (H + 140 - Y1) * e, 0.0, 1.0
total = IN + POUR + OUT
LEAD = 20                                             # the milk lands this far ahead of the spout tip (up the screen)
def stream(frame, tx, ty, t):
    # a thin curved milk stream from the spout tip to the contact point, with foam where it lands
    cx_, cy_ = tx + math.sin(t * .35) * 3, ty - LEAD
    g = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(g)
    pts = []
    for q in range(13):
        u = q / 12.0; pts.append((tx + (cx_ - tx) * u + math.sin(u * 3.0 + t * .5) * 2.2 * u, ty + (cy_ - ty) * u))
    d.line(pts, fill=foamcol + (210,), width=6); d.line(pts, fill=(255, 252, 245, 255), width=2)
    frame.alpha_composite(g.filter(ImageFilter.GaussianBlur(.8)))
    foam_tip(frame, cx_, cy_, t)
for k in range(total):
    tx, ty, ang, t = tip_state(k)
    cy_ = ty - LEAD                                    # contact point: the digits appear behind it
    if k < IN + 1: m = np.zeros((H, W))
    elif k < IN + POUR:
        wav = 3 * np.sin(xs_ / 9.0 + k * .3)
        m = np.clip(((cy_ + wav[None, :]) - yy) / FR + .5, 0, 1) * ((yy >= Y0 - 30) & (yy <= Y1 + 14))
    else: m = np.broadcast_to(np.where((yy >= Y0 - 30) & (yy <= Y1 + 14), 1.0, 0.0), (H, W))
    frame = Image.composite(poured, base, Image.fromarray((m * 255).astype('uint8'))).convert('RGBA')
    if IN <= k < IN + POUR: stream(frame, tx, ty, k)
    place_barista(frame, tx, ty, ang)
    frames.append(label(frame).convert('RGB'))
frames += [label(poured).convert('RGB')] * 20
frames[-1].save(D + f'latte-final-{TAG}.png')
sc = .62; sm = [o.resize((int(W * sc), int(H * sc)), Image.LANCZOS).quantize(colors=128, dither=Image.Dither.NONE).convert('RGB') for o in frames]
sm[0].save(D + f'latte-mock-{TAG}.gif', save_all=True, append_images=sm[1:], duration=55, loop=0, optimize=True)
w, h = sm[0].size; pick = [6, 16, 26, 36, 46, 56]; sheetim = Image.new('RGB', (w * 3, h * 2))
for k2, i in enumerate(pick): sheetim.paste(sm[min(i, len(sm) - 1)], ((k2 % 3) * w, (k2 // 3) * h))
sheetim.save(D + f'latte-frames-{TAG}.png'); print('frames', len(frames))
