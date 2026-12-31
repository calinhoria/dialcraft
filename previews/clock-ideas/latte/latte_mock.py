#!/usr/bin/env python3
"""Latte art clock mock: foam digits (keyed from the Nano Banana sheet) revealed along their own centre line, as if poured."""
import sys, math, json
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops
sys.path.insert(0, '/private/tmp/claude-501/-Users-calinbelut--claude-spares-spare-XWgKkN/9f62a36f-1a72-4b37-82af-4978ede90f8a/scratchpad/hw')
from trace import thin, trace, smooth
H0 = '/Volumes/Projects/Projects/dialcraft/previews/clock-ideas/latte/'
W, H = 390, 450
# ---- 1. key the magenta sheet: alpha = 1 - (min(R,B)-G)/244, un-mix the magenta from soft edges
sh = np.asarray(Image.open(H0 + 'foam-sheet.jpg').convert('RGB')).astype(float)
R, G, B = sh[..., 0], sh[..., 1], sh[..., 2]
a = np.clip(1 - (np.minimum(R, B) - G) / 244.0, 0, 1); a = np.where(a < 0.04, 0, a)
al = a[..., None]; bg = np.array([255, 0, 255.]); rgb = np.where(al > 0.02, (sh - bg * (1 - al)) / np.maximum(al, 0.02), sh); rgb = np.clip(rgb, 0, 255)
rgba = np.dstack([rgb, a * 255]).astype('uint8'); sheet = Image.fromarray(rgba, 'RGBA')
mask = (a > 0.25)
# ---- 2. cut ten digits: rows by horizontal gaps, digits by vertical gaps
def runs(v, minlen=10):
    on = v > 0; out = []; s = None
    for i, x in enumerate(on):
        if x and s is None: s = i
        if not x and s is not None:
            if i - s >= minlen: out.append((s, i))
            s = None
    if s is not None: out.append((s, len(on)))
    return out
digits = []
for (y0, y1) in runs(mask.sum(1), 40):
    band = mask[y0:y1]
    for (x0, x1) in runs(band.sum(0), 40):
        sub = mask[y0:y1, x0:x1]; ys = np.where(sub.any(1))[0]; xs = np.where(sub.any(0))[0]
        box = (x0 + xs[0], y0 + ys[0], x0 + xs[-1] + 1, y0 + ys[-1] + 1); digits.append(sheet.crop(box))
print('digits cut', len(digits), [d.size for d in digits])
assert len(digits) == 10
# ---- 3. one height for all, squeeze width a little; trace each centre line
DH, XS = 150, 0.68
cells = []; paths = []
for d in digits:
    w = int(d.width * DH / d.height * XS); im = d.resize((w, DH), Image.LANCZOS); cells.append(im)
    m = (np.asarray(im.split()[3]) > 128).astype(np.uint8); sk = thin(m); pl = trace(sk)
    ps = []
    for p in pl:
        q = smooth(p, 3); ps.append([(float(x), float(y)) for y, x in q])
    paths.append(ps)
print('digit widths', [c.width for c in cells], 'paths', [len(p) for p in paths])
def resample(pl, step):
    out = [pl[0]]; acc = 0.0
    for (a0, b0), (c0, d0) in zip(pl, pl[1:]):
        L = math.hypot(c0 - a0, d0 - b0)
        while acc + L >= step:
            t = (step - acc) / L if L else 0; a0, b0 = a0 + (c0 - a0) * t, b0 + (d0 - b0) * t; out.append((a0, b0)); L = math.hypot(c0 - a0, d0 - b0); acc = 0.0
        acc += L
    return out
# ---- 4. the scene
def load(p):
    im = Image.open(p).convert('RGB'); w, h = im.size; ch = int(w * H / W); t = (h - ch) // 2
    return im.crop((0, t, w, t + ch)).resize((W, H), Image.LANCZOS)
crema = load(H0 + 'crema.jpg')
TXT = (243, 232, 214)
fontp = '/private/tmp/claude-501/-Users-calinbelut--claude-spares-spare-XWgKkN/9f62a36f-1a72-4b37-82af-4978ede90f8a/scratchpad/hw/fonts/patrick-hand-400.ttf'
def layout(text, top=150, gap=8):
    widths = [cells[int(c)].width for c in text if c != ':']; tw = sum(widths) + gap * (len(text) - 1) + 22
    x = (W - tw) / 2; boxes = []; i = 0
    for c in text:
        if c == ':': boxes.append((':', x + 11, top)); x += 22 + gap; continue
        boxes.append((c, x, top)); x += cells[int(c)].width + gap
    return boxes
def colon(cx, top):
    # a foam dot: foam texture from the digit 0's body, a tan rim like the digits have, a small highlight
    S = 64; im = Image.new('RGBA', (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse([16, 16, 48, 48], fill=(214, 176, 128, 255)); d.ellipse([19, 19, 45, 45], fill=(251, 247, 240, 255))
    d.ellipse([24, 22, 33, 29], fill=(255, 255, 255, 255))
    return im.filter(ImageFilter.GaussianBlur(0.9))
def frames_for(text='1009'.replace('', '')):
    text = '10:09'; boxes = layout(text)
    under = crema.convert('RGBA')
    drop = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    for c, x, y in boxes:   # soft shadow under foam so it sits on the crema
        if c == ':': continue
        im = cells[int(c)]; sh = Image.new('RGBA', im.size, (20, 8, 0, 0)); sh.putalpha(im.split()[3].point(lambda v: int(v * .45)).filter(ImageFilter.GaussianBlur(5)))
        drop.alpha_composite(sh, (int(x + 3), int(y + 5)))
    under.alpha_composite(drop)
    placed = []
    for c, x, y in boxes:
        if c == ':':
            for yy in (y + 50, y + 105): under.alpha_composite(colon(x, yy), (int(x - 30), int(yy - 30))); 
            continue
        under.alpha_composite(cells[int(c)], (int(x), int(y)))
    # reveal order: digit by digit, each along its centre line
    seq = []
    for c, x, y in boxes:
        if c == ':': continue
        for pl in paths[int(c)]:
            seq.append([(x + px, y + py) for px, py in resample(pl, 3.0)])
    # cover = the crema; the colon is already poured
    mask = Image.new('L', (W, H), 0); md = ImageDraw.Draw(mask)
    for c, x, y in boxes:
        if c == ':': md.rectangle([x - 20, y, x + 20, y + 150], fill=255)
    return crema.convert('RGBA'), under, mask, md, seq
cov, under, mask, md, seq = frames_for()
RB = 26
flat = [p for s in seq for p in s]
out = []; step = 4; f = 0; total = len(flat)
fnt = ImageFont.truetype(fontp, 36); fsm = ImageFont.truetype(fontp, 32)
def with_text(im, tipxy=None):
    im = im.convert('RGBA'); d = ImageDraw.Draw(im)
    s = 'TUE 1'; w = d.textlength(s, font=fnt); d.text(((W - w) / 2, 52), s, font=fnt, fill=TXT)
    r = '8670      86      75%'; w = d.textlength(r, font=fsm); d.text(((W - w) / 2, 368), r, font=fsm, fill=TXT)
    if tipxy:   # the stream where the milk meets the coffee: a soft bright spot with a ring
        x, y = tipxy; g = Image.new('RGBA', (W, H), (0, 0, 0, 0)); gd = ImageDraw.Draw(g)
        gd.ellipse([x - 20, y - 20, x + 20, y + 20], fill=(255, 250, 240, 70)); gd.ellipse([x - 9, y - 9, x + 9, y + 9], fill=(255, 252, 245, 200))
        im.alpha_composite(g.filter(ImageFilter.GaussianBlur(2)))
    return im
while f < total + step * 8:
    n = min(total, f)
    for (x, y) in flat[max(0, n - step):n]: md.ellipse([x - RB, y - RB, x + RB, y + RB], fill=255)
    frame = Image.composite(under, cov, mask)
    out.append(with_text(frame, flat[min(n, total - 1)] if n < total else None).convert('RGB')); f += step
out += [out[-1]] * 14
out[-1].save(H0 + 'latte-final.png')
sc = 0.62
sm = [o.resize((int(W * sc), int(H * sc)), Image.LANCZOS).quantize(colors=128, dither=Image.Dither.NONE).convert('RGB') for o in out]
sm[0].save(H0 + 'latte-mock.gif', save_all=True, append_images=sm[1:], duration=50, loop=0, optimize=True)
print('frames', len(out))
