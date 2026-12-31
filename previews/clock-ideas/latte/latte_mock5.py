#!/usr/bin/env python3
"""Latte clock v5. Plain coffee (no milk, no clock) -> a giant jug covers the WHOLE screen -> the clock is swapped behind it -> the jug
retreats downwards pouring: the stream lands just above the spout and the swirls + digits appear behind the contact line.
Then, a minute later, the same again (10:09 -> 10:10): the jug covers everything, the digits change behind it, and it retreats."""
import sys, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
src = open(sys.argv[0].replace('latte_mock5.py', 'latte_mock5_head.py')).read()
sys.argv = [sys.argv[0]] + sys.argv[1:]
ns1 = {'__name__': 'h1', 'sys': sys, 'math': math}; exec(compile(src, 'head1', 'exec'), ns1)
ns2 = {'__name__': 'h2', 'sys': sys, 'math': math}; exec(compile(src.replace("text = '10:09'", "text = '10:10'"), 'head2', 'exec'), ns2)
D = ns1['D']; W, H = ns1['W'], ns1['H']; label = ns1['label']; foamcol = ns1['foamcol']
def lab(img): return label(img).convert('RGBA')
plain = lab(ns1['load'](ns1['PLAIN']).convert('RGBA')); P1 = lab(ns1['poured']); P2 = lab(ns2['poured'])
# ---- the giant jug
sp = np.asarray(Image.open(ns1['SPR']).convert('RGB')).astype(float); R_, G_, B_ = sp[..., 0], sp[..., 1], sp[..., 2]
ka = np.clip(1 - (np.minimum(R_, B_) - G_) / 200.0, 0, 1); ka = np.where(ka < .06, 0, ka); kal = ka[..., None]
unm = np.clip((sp - np.array([255., 0, 255.]) * (1 - kal)) / np.maximum(kal, .05), 0, 255)
bar = Image.fromarray(np.dstack([unm, ka * 255]).astype('uint8'), 'RGBA'); bar = bar.crop(bar.getbbox())
BODY = 500                                              # target width of the jug body on screen (the screen is 390 wide) so it covers everything, even while wiggling
bw = bar.width; bar = bar.resize((BODY, int(bar.height * BODY / bw)), Image.LANCZOS); from PIL import ImageChops
al = bar.split()[3]; top = 330
reg = al.crop((0, 0, bar.width, top)).filter(ImageFilter.MinFilter(41)).filter(ImageFilter.MaxFilter(41))      # opening: the point is cut off and rounded
rest = al.crop((0, top, bar.width, bar.height)); al2 = Image.new('L', al.size, 0); al2.paste(reg, (0, 0)); al2.paste(rest, (0, top))
al2 = ImageChops.darker(al, al2).filter(ImageFilter.GaussianBlur(1.1)); bar.putalpha(al2)
print('jug sprite', bar.size)
def tip_of(im):
    a = np.asarray(im.split()[3]); ys = np.where((a > 128).any(1))[0]; y = ys[0]; xs = np.where(a[y + 3] > 128)[0]; return int(xs.mean()), int(y + 3)
cache = {}
def jug(frame, tx, ty, ang):
    a = round(ang * 2) / 2
    if a not in cache:
        im = bar.rotate(a, resample=Image.BICUBIC, expand=True, center=(bar.width / 2, bar.height * .33)); sh = Image.new('RGBA', im.size, (12, 5, 0, 0)); sh.putalpha(im.split()[3].point(lambda v: int(v * .55)).filter(ImageFilter.GaussianBlur(16)))
        cache[a] = (im, sh) + tip_of(im)
    im, sh, cx, cy = cache[a]
    if not (tx - cx > -im.width and ty - cy < H): return
    frame.alpha_composite(sh, (int(tx - cx + 18), int(ty - cy + 26))); frame.alpha_composite(im, (int(tx - cx), int(ty - cy)))
def foam(frame, x, y, t, vx=0.0):
    # thick, creamy foam that spreads SIDEWAYS: wide overlapping bands, smeared back along the swing, with a glossy rim and a few bubbles
    g = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(g)
    sm = max(-1.0, min(1.0, vx / 8.0))
    for q in range(10):                                        # smear: bands trailing opposite to the motion
        u = q / 9.0; cx_ = x - sm * u * 70; r = 34 - 14 * u; al = int(165 * (1 - u) ** 1.2)
        d.ellipse([cx_ - r * 2.6, y - r * .62 + u * 4, cx_ + r * 2.6, y + r * .62 + u * 4], fill=foamcol + (al,))
    for r, al in [(40, 75), (31, 140), (22, 220), (13, 252)]: d.ellipse([x - r * 2.5, y - r * .62, x + r * 2.5, y + r * .62], fill=foamcol + (al,))
    d.ellipse([x - 34, y - 9, x + 34, y - 2], fill=(255, 252, 246, 150))                       # creamy highlight along the top edge
    for q in range(10):
        ang = t * .4 + q * 1.3; rx = x + math.cos(ang) * (20 + (q % 4) * 13) * 1.9; ry = y + math.sin(ang) * 9; b = 2 + (q % 3)
        d.ellipse([rx - b, ry - b, rx + b, ry + b], fill=(255, 250, 240, 190))
    frame.alpha_composite(g.filter(ImageFilter.GaussianBlur(1.8)))
def lip_foam(frame, tx, ty, t):
    # a thin wet foam film on the spout lip
    g = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(g)
    d.ellipse([tx - 15, ty - 4, tx + 15, ty + 17], fill=foamcol + (200,)); d.ellipse([tx - 9, ty - 1, tx + 9, ty + 10], fill=(255, 252, 245, 235))
    frame.alpha_composite(g.filter(ImageFilter.GaussianBlur(1.2)))
LEAD = 26
def stream(frame, tx, ty, t, vx=0.0):
    cx_, cy_ = tx + math.sin(t * .35) * 3, ty - LEAD; g = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(g); pts = []
    for q in range(14):
        u = q / 13.0; pts.append((tx + (cx_ - tx) * u + math.sin(u * 3.0 + t * .5) * 2.4 * u, ty + (cy_ - ty) * u))
    d.line(pts, fill=foamcol + (215,), width=7); d.line(pts, fill=(255, 252, 245, 255), width=3)
    frame.alpha_composite(g.filter(ImageFilter.GaussianBlur(.8))); foam(frame, cx_, cy_, t, vx)
IN, POUR = 14, 108; CXm = W / 2; YTOP, YEND = -30, H + 20          # the spout tip starts above the screen (jug covers all) and pours down to below it
xs_ = np.arange(W); yy = np.arange(H)[:, None]; FR = 12
def state(k):
    if k < IN:
        e = k / (IN - 1); e = 1 - (1 - e) ** 3; return CXm, H + 120 + (YTOP - H - 120) * e, -6.0 * e, False
    t = (k - IN) / (POUR - 1); t = t * t * (3 - 2 * t); ty = YTOP + (YEND - YTOP) * t
    amp = 150 * min(1.0, (k - IN + 1) / 5.0)                                          # the swing spans the whole clock, 20..370 px
    wig = math.sin(6 * math.pi * (k - IN) / (POUR - 1)) * amp           # six passes across the clock: right, left, right, left, right, left
    tilt = -(6.0 + 12.0 * math.sin(min(1.0, t * 1.6) * math.pi / 2))                  # the jug tips over as the pour goes on
    return CXm + wig, ty, tilt - wig * .05, True
SUB = 6; BAND = 64; SPREAD = 150; SETTLE = 16
_a = np.asarray(bar); _h, _w = _a.shape[:2]; _reg = _a[int(_h * .20):int(_h * .36), int(_w * .35):int(_w * .65)]; _reg = _reg[_reg[..., 3] > 250][:, :3]
CREAM = np.median(_reg, axis=0).astype(float); print('jug milk colour', CREAM.astype(int))                 # the cream band is exactly the colour of the milk in the jug
def state2(k):
    if k < IN + POUR: return state(k)
    return CXm, YEND + (k - IN - POUR + 1) * 60, -18.0, False
def run_pass(A, B):
    out = []; R = Image.new('L', (W, H), 0); rd = ImageDraw.Draw(R); C = np.zeros((H, W), np.float32); prev = None
    An = np.asarray(A.convert('RGB')).astype(np.float32); Bn = np.asarray(B.convert('RGB')).astype(np.float32)
    for k in range(IN + POUR + SETTLE):
        tx, ty, ang, pouring = state2(k); C *= 0.925
        if pouring:
            seg = Image.new('L', (W, H), 0); sd = ImageDraw.Draw(seg)
            for j in range(SUB):                                      # sub-steps: one smooth continuous stroke, no segments
                kk = k - 1 + (j + 1) / SUB; sx, sy, _, ok = state(kk)
                if not ok: continue
                pt = (sx, sy - LEAD)
                if prev is not None and abs(pt[0] - prev[0]) < 200:
                    rd.line([prev, pt], fill=255, width=SPREAD); rd.ellipse([pt[0] - SPREAD / 2, pt[1] - SPREAD / 2, pt[0] + SPREAD / 2, pt[1] + SPREAD / 2], fill=255)
                    sd.line([prev, pt], fill=255, width=BAND); sd.ellipse([pt[0] - BAND / 2, pt[1] - BAND / 2, pt[0] + BAND / 2, pt[1] + BAND / 2], fill=255)
                prev = pt
            C = np.maximum(C, np.asarray(seg.filter(ImageFilter.GaussianBlur(3)), np.float32) / 255.0)
        settle = min(1.0, max(0.0, (k - (IN + POUR - 1)) / SETTLE))
        M = np.asarray(R.filter(ImageFilter.GaussianBlur(16)), np.float32) / 255.0; M = M + (1 - M) * settle * settle * (3 - 2 * settle)
        img = An * (1 - M[..., None]) + Bn * M[..., None]
        al = np.clip(C * 1.7, 0, 1)[..., None]; img = img * (1 - al) + CREAM[None, None, :] * al              # the cream band, settling into the picture as it ages
        fr = Image.fromarray(np.clip(img, 0, 255).astype('uint8')).convert('RGBA')
        jug(fr, tx, ty, ang); out.append(fr.convert('RGB'))
    return out
frames = [plain.convert('RGB')] * 12 + run_pass(plain, P1) + [P1.convert('RGB')] * 28 + run_pass(P1, P2) + [P2.convert('RGB')] * 24
INSPECT = [frames[12 + i] for i in range(14, 92, 6)][:12]              # inspection sheet: the first pour at full size
sh = Image.new('RGB', (W * 4, H * 3))
for q, f_ in enumerate(INSPECT): sh.paste(f_, ((q % 4) * W, (q // 4) * H))
sh.save(D + 'latte-inspect.png')
frames[len(frames) - 1].save(D + 'latte-final-v15.png')
sc = .55; sm = [o.resize((int(W * sc), int(H * sc)), Image.LANCZOS).quantize(colors=128, dither=Image.Dither.NONE).convert('RGB') for o in frames]
sm[0].save(D + 'latte-mock-v15.gif', save_all=True, append_images=sm[1:], duration=55, loop=0, optimize=True)
w, h = sm[0].size; pick = [2, 22, 34, 48, 64, 80, 110, 120, 138, 150, 165, len(sm) - 1]; sheet = Image.new('RGB', (w * 4, h * 3))
for k2, i in enumerate(pick): sheet.paste(sm[min(i, len(sm) - 1)], ((k2 % 4) * w, (k2 // 4) * h))
sheet.save(D + 'latte-frames-v15.png'); print('frames', len(frames), sheet.size)
