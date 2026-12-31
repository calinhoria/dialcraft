#!/usr/bin/env python3
"""Replays build/sim.json (the scene code's own widget calls, recorded by sim.js) into a GIF: pictures in the face's layer order, wheels rotated
about their centre, native digits drawn on the wagons. Usage: python3 replay.py out.gif [scale] [HHMM] [theme-index-ignored]"""
import json, sys, os
from PIL import Image
D = os.path.dirname(os.path.abspath(__file__)) + '/'; B = D + 'build/'
W, H = 390, 450
OUT = sys.argv[1]; SC = float(sys.argv[2]) if len(sys.argv) > 2 else 0.8; HHMM = sys.argv[3] if len(sys.argv) > 3 else '1009'
SRC = B + 'sim.json'; THEME = sys.argv[4] if len(sys.argv) > 4 else 'tin'
sim = json.load(open(SRC)); fr = sim['frames']
cache = {}
def pic(n):
    if n not in cache: cache[n] = Image.open(B + n).convert('RGBA')
    return cache[n]
sky = Image.open(B + 'sky.png').convert('RGBA')
DX = [40, 91.5, 185, 242]; DY = 243; COLON = (137, 243)
order = ['skyt0', 'skyt1', 'skyt2', 'far0', 'far1', 'fart0', 'fart1', 'fart2', 'mid0', 'mid1', 'midt0', 'midt1', 'midt2', 'fence0', 'fence1', 'fencet0', 'fencet1', 'fencet2', 'track0', 'track1', 'trainw', 'train'] + [f'wh{i}' for i in range(12)] + [f'wk{i}' for i in range(12)] + ['sm0', 'sm1', 'sm2', 'DIGITS', 'front0', 'front1', 'frontt0', 'frontt1', 'frontt2']
out = []
for st in fr:
    img = sky.copy()
    for n in order:
        if n == 'DIGITS':
            for k, ch in enumerate(HHMM):
                d = pic(f'd{ch}.png'); img.alpha_composite(d, (int(round(DX[k] - d.width / 2)), DY))
            c = pic('colon.png'); img.alpha_composite(c, (int(COLON[0] - c.width / 2), DY)); continue
        s = st.get(n)
        if not s or not s.get('src') or s['src'] == 'blank.png' or s.get('hidden'): continue
        src = s['src'].replace('-tin', '-' + THEME) if THEME != 'tin' else s['src']
        p = pic(src)
        if n.startswith('w') and n[1] in 'hk': p = p.rotate(-s['angle'], resample=Image.BICUBIC)
        x, y = int(s['x']), int(s['y'])
        if x >= W or y >= H or x + p.width <= 0 or y + p.height <= 0: continue
        img.alpha_composite(p, (x, y)) if (x >= 0 and y >= 0 and x + p.width <= W and y + p.height <= H) else img.paste(p, (x, y), p)
    out.append(img.convert('RGB'))
if SC != 1: out = [o.resize((int(W * SC), int(H * SC)), Image.LANCZOS) for o in out]
out[0].save(OUT, save_all=True, append_images=out[1:], duration=int(1000 / sim['fps']), loop=0, optimize=True); out[0].save(OUT.replace('.gif', '-first.png'))
print(OUT, len(out), 'frames')
