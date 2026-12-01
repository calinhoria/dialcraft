#!/usr/bin/env python3
"""Store showcase: short parts of the weather captures, cross-faded, one palette per part (smooth skies, small file).
   Frames come from: KEEP=<dir> FORCE=<kind> FORCEM=<minute> python3 capture_weather.py project <x>.gif 5 10 0"""
import sys, os, numpy as np
from PIL import Image, ImageDraw
S = sys.argv[1]; OUT = sys.argv[2]; COLORS = int(sys.argv[3]) if len(sys.argv) > 3 else 128; SCALE = float(sys.argv[4]) if len(sys.argv) > 4 else 1.0
segs = [('day', 3, 14), ('fog', 0, 11), ('snow', 0, 11), ('storm', 16, 27)]
size = (round(390 * SCALE), round(450 * SCALE))
mask = Image.new('L', (390, 450), 0); ImageDraw.Draw(mask).rounded_rectangle([0, 0, 389, 449], radius=86, fill=255)
noise = np.random.default_rng(7).normal(0, 1.8, (size[1], size[0], 1))
def load(k, i):
    im = Image.open('%s/%s/%03d.png' % (S, k, i)).convert('RGB'); b = Image.new('RGB', im.size, (20, 20, 24)); b.paste(im, (0, 0), mask)
    return b.resize(size, Image.LANCZOS) if SCALE != 1 else b
def grain(f): return Image.fromarray(np.clip(np.asarray(f).astype(float) + noise, 0, 255).astype('uint8'))
out = []; N = len(segs)
for n, (k, a, b) in enumerate(segs):
    seg = [load(k, i) for i in range(a, b)]; nxt = load(segs[(n + 1) % N][0], segs[(n + 1) % N][1])
    fr = [grain(f) for f in seg + [Image.blend(seg[-1], nxt, j / 3) for j in (1, 2)]]
    sm = Image.new('RGB', (size[0], size[1] * 3))
    for i, f in enumerate([fr[0], fr[len(seg) // 2], fr[len(seg) - 1]]): sm.paste(f, (0, size[1] * i))
    pal = sm.quantize(colors=COLORS - 1, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    out += [f.quantize(palette=pal, dither=Image.Dither.NONE) for f in fr]
out[0].save(OUT, save_all=True, append_images=out[1:], duration=100, loop=0, optimize=True, disposal=1)
print(len(out), 'frames', size, COLORS, 'colours', os.path.getsize(OUT) // 1024, 'KB')
