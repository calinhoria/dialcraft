#!/usr/bin/env python3
"""Toy train parallax mock: 5 depth layers (edits of meadow.png), smoke puffs cut from the train layer and re-launched as rising sprites,
wheels rotated about their hubs, a simulated tilt sweeping the layers by different small amounts. Usage: python3 mock.py [tin|wood] [debug]"""
import sys, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
D = '/Volumes/Projects/Projects/dialcraft/previews/toy-train/layers/'
THEME = sys.argv[1] if len(sys.argv) > 1 else 'tin'; DEBUG = 'debug' in sys.argv
W0, H0 = 1024, 1536
def keyed(path):
    a = np.asarray(Image.open(path).convert('RGB')).astype(np.float32); R, G, B = a[..., 0], a[..., 1], a[..., 2]
    al = np.clip(1 - (np.minimum(R, B) - G) / 200.0, 0, 1); al = np.where(al < .08, 0, np.where(al > .96, 1, al)); al3 = al[..., None]
    rgb = np.clip(np.where(al3 > .02, (a - np.array([255., 0, 255.]) * (1 - al3)) / np.maximum(al3, .02), a), 0, 255)
    return np.dstack([rgb, al * 255]).astype(np.uint8)
def to_img(a): return Image.fromarray(a, 'RGBA')
far = Image.open(D + 'far.png').convert('RGBA'); mid = to_img(keyed(D + 'mid.png')); fence_a = keyed(D + 'fence.png'); front = to_img(keyed(D + 'front.png'))
trainf = D + ('train.png' if THEME == 'tin' else 'train-wood.png'); train_a = keyed(trainf)
# ---- fence layer: the lawn strip behind the train has holes where the train was: fill them (push-pull) so shifting never shows a hole
Y0L, Y1L = 700, 1536
al = fence_a[..., 3] > 128; rgb = fence_a[..., :3].astype(np.float32)
sub = slice(Y0L, Y1L); unk = ~al[sub]; known = al[sub].astype(np.float32); col = rgb[sub] * known[..., None]
for it in range(6):
    r = 2 ** (it + 3)
    cs = np.asarray(Image.fromarray(np.clip(col, 0, 255).astype('uint8')).filter(ImageFilter.GaussianBlur(r)), np.float32); ks = np.asarray(Image.fromarray((known * 255).astype('uint8')).filter(ImageFilter.GaussianBlur(r)), np.float32) / 255
    new = cs / np.maximum(ks[..., None], 1e-3); m = (unk & (known < .5) & (ks > .02))[..., None]
    col = np.where(m, new * 1.0, col); known = np.where(m[..., 0], 1.0, known)
rng = np.random.default_rng(3); gr = np.asarray(Image.fromarray((rng.random((Y1L - Y0L, W0)) * 255).astype('uint8')).filter(ImageFilter.GaussianBlur(1.2)), np.float32); gr = (gr - gr.mean()) / (gr.std() + 1e-3) * 7
col = col + gr[..., None] * np.array([.6, 1.0, .35])
rgb[sub] = np.where(unk[..., None], col, rgb[sub]); fence_a[sub, 3] = 255; fence_a[..., :3] = np.clip(rgb, 0, 255).astype(np.uint8)
fence = to_img(fence_a)
# ---- train layer: cut the smoke puffs out, make rotating wheels
puff_src = to_img(train_a.copy())
def circ_cut(img, cx, cy, r):
    box = (int(cx - r), int(cy - r), int(cx + r), int(cy + r)); c = img.crop(box); m = Image.new('L', c.size, 0); ImageDraw.Draw(m).ellipse([1, 1, c.width - 2, c.height - 2], fill=255)
    m = m.filter(ImageFilter.GaussianBlur(2)); a = ImageChops_mul(c.split()[3], m); c.putalpha(a); return c
def ImageChops_mul(a, b):
    from PIL import ImageChops; return ImageChops.multiply(a, b)
PUFFS = [circ_cut(puff_src, 950, 642, 30), circ_cut(puff_src, 921, 603, 42), circ_cut(puff_src, 876, 556, 70)]
train_a2 = train_a.copy(); train_a2[:668, 770:, 3] = 0                                  # the original puffs are removed from the layer
train = to_img(train_a2)
WH = [(65, 907, 22), (118, 907, 22), (215, 907, 22), (268, 907, 22), (361, 907, 22), (457, 907, 22), (512, 907, 22), (608, 907, 22), (662, 907, 22), (787, 875, 52), (870, 905, 28), (929, 898, 28)]
if THEME == 'wood':
    WH = [(65, 907, 22), (118, 907, 22), (215, 907, 22), (268, 907, 22), (361, 907, 22), (457, 907, 22), (512, 907, 22), (608, 907, 22), (662, 907, 22), (787, 875, 52), (870, 905, 28), (929, 898, 28)]
WSP = [circ_cut(train, x, y, r) for x, y, r in WH]
def drop_rod(sp):                                          # the light grey connecting rod is erased from the turning wheel; the fixed rod of the layer shows instead
    a = np.asarray(sp).astype(int); g = (a[..., 0] > 170) & (a[..., 1] > 170) & (a[..., 2] > 160) & (np.abs(a[..., 0] - a[..., 2]) < 45)
    m = Image.fromarray((g * 255).astype('uint8')).filter(ImageFilter.MaxFilter(5)); al = sp.split()[3]; from PIL import ImageChops; sp.putalpha(ImageChops.subtract(al, m)); return sp
def mark(sp):                                              # wooden wheels are plain discs: a thin dark stripe from the hub to the rim makes the turning visible
    d = ImageDraw.Draw(sp); cx, cy = sp.width / 2, sp.height / 2; r = sp.width / 2
    d.line([cx + r * .42, cy, cx + r * .92, cy], fill=(110, 62, 25, 255), width=max(2, int(r / 9))); return sp
if THEME == 'tin': WSP = [drop_rod(sp) if r > 25 else sp for sp, (x, y, r) in zip(WSP, WH)]
else: WSP = [mark(sp) for sp in WSP]
# ---- compose
SC = 390 / 1024.0; CROP_Y = 130; VH = int(450 / SC)               # the screen is a 13:15 window onto the 2:3 picture
AMP = [3.0, 6.0, 10.0, 4.0, 16.0]                               # screen pixels at full tilt, far to near
LAYERS = [(far, 0, 0), (mid, 0, 0), (fence, 0, 0), (train, 0, 0), (front, 0, 0)]
def off(k, tx, ty): return int(tx * AMP[k] / SC), int(ty * AMP[k] * .35 / SC)
def shifted(img, k, tx, ty, over=1.05):
    w, h = img.size; big = img.resize((int(w * over), int(h * over)), Image.BICUBIC); ox = (big.width - w) // 2; oy = (big.height - h) // 2
    out = Image.new('RGBA', (w, h), (0, 0, 0, 0)); dx, dy = off(k, tx, ty); out.paste(big, (-ox + dx, -oy + dy), big); return out
def frame(t, dbg=False):
    tilt = math.sin(2 * math.pi * t / 6.0); tiltY = math.sin(2 * math.pi * t / 6.0 * 0.5 + 1.0) * 0.5
    base = Image.new('RGBA', (W0, H0), (0, 0, 0, 255)); smoke_done = False
    for k, (img, fx, fy) in enumerate(LAYERS):
        L = shifted(img, k, tilt, tiltY)
        if img is train:
            L = L.copy()
            ang = -t * 220.0                                      # degrees per second (the wheels roll forward)
            for (x, y, r), sp in zip(WH, WSP):
                rot = sp.rotate((ang * (52.0 / r) * 0.45 if r > 40 else ang) if THEME == 'tin' else ang * (22.0 / r), resample=Image.BICUBIC); rot = rot.resize((int(rot.width * 1.05), int(rot.height * 1.05)), Image.BICUBIC)
                if r > 40:                                         # keep the connecting rod where it is
                    keep = train.crop((int(x), int(y - 16), int(x + 110), int(y + 12)))
                dx, dy = off(k, tilt, tiltY); ox_ = (int(W0 * 1.05) - W0) // 2; oy_ = (int(H0 * 1.05) - H0) // 2; bx = int(1.05 * (x - r)) - ox_ + dx; by = int(1.05 * (y - r)) - oy_ + dy
                L.alpha_composite(rot, (bx, by))
            for i in range(5):                                    # smoke: each puff is born small at the chimney, rises, drifts left, grows and fades
                p = ((t / 3.0) + i / 5.0) % 1.0; spr = PUFFS[i % 3]
                sc = 1.05 * (.55 + 1.35 * p); w = int(spr.width * sc); h = int(spr.height * sc); s2 = spr.resize((max(4, w), max(4, h)), Image.BICUBIC)
                a = s2.split()[3].point(lambda v, f=min(1.0, p * 7) * min(1.0, (1 - p) * 2.2): int(v * f)); s2.putalpha(a)
                dx, dy = off(k, tilt, tiltY); cx = 1.05 * (952 - 120 * p + math.sin(p * 5 + i) * 12) - (int(W0 * 1.05) - W0) // 2 + dx; cy = 1.05 * (664 - 330 * p) - (int(H0 * 1.05) - H0) // 2 + dy
                L.alpha_composite(s2, (int(cx - w / 2), int(cy - h / 2)))
        base.alpha_composite(L)
    out = base.crop((0, CROP_Y, W0, CROP_Y + VH)).resize((390, 450), Image.LANCZOS)
    return out.convert('RGB')
if DEBUG:
    f = frame(0.0); f.save(D + f'../mock-debug-{THEME}.png'); Image.fromarray(np.asarray(Image.open(D + 'train.png').convert('RGB'))).crop((0, 800, 1024, 960)).save(D + f'../wheels-{THEME}.png')
    # draw the wheel circles on the full-res train layer for measuring
    d = Image.open(trainf).convert('RGB'); dd = ImageDraw.Draw(d)
    for x, y, r in WH: dd.ellipse([x - r, y - r, x + r, y + r], outline=(0, 255, 0), width=3)
    d.crop((0, 780, 1024, 980)).save(D + f'../wheels-{THEME}.png'); sys.exit()
N = 96; fr = [frame(i / 16.0) for i in range(N)]
fr[0].save(D + f'../toy-train-{THEME}.gif', save_all=True, append_images=fr[1:], duration=62, loop=0, optimize=True)
fr[0].save(D + f'../toy-train-{THEME}-still.png'); print('frames', N)
