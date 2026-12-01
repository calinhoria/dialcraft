#!/usr/bin/env python3
"""Replays build/sim.json (the face's own code, recorded by sim.js) into a GIF: clear() rectangles punch holes in each digit
canvas' fog tile, drawImage re-fogs it, sprite moves place the headlights. Usage: python3 replay.py out.gif [still.png]"""
import json, sys
from PIL import Image, ImageChops
D = __import__('os').path.dirname(__import__('os').path.abspath(__file__)) + '/'; B = D + 'build/'
G = json.load(open(B + 'geometry.json')); W, H, CW, CH, CY, CX, FA = 390, 450, G['CW'], G['CH'], G['CY'], G['CX'], G['FA']
sim = json.load(open(B + 'sim.json')); fr = sim['frames']
clear = Image.open(B + 'clear.png').convert('RGBA'); fogwin = Image.open(B + 'fogwin.png').convert('RGBA')
tiles = [Image.open(B + f'tile{i}.png').convert('RGB') for i in range(4)]
spr = {}
def sprite(name):
    if name not in spr: spr[name] = Image.open(B + f'hl-{name}.png').convert('RGBA')
    return spr[name]
cell = [Image.new('L', (CW, CH), 0) for _ in range(4)]          # fog alpha of each digit canvas (0 = transparent hole)
pos = {}
frames = []
for ops in fr:
    for o in ops:
        if o[0] == 'clear':
            _, i, x, y, w, h = o; cell[i].paste(0, (int(x), int(y), int(x + w), int(y + h)))
        elif o[0] == 'img': cell[o[1]] = Image.new('L', (CW, CH), o[3])
        elif o[0] == 'spr': pos[o[1]] = o
    base = clear.copy()
    for i, o in sorted(pos.items()):
        if o[4] == 'blank': continue
        sp = sprite(o[4]); base.alpha_composite(sp, (int(o[2]), int(o[3])))
    base.alpha_composite(fogwin)
    for i in range(4):
        t = tiles[i].convert('RGBA'); t.putalpha(cell[i]); layer = Image.new('RGBA', (W, H), (0, 0, 0, 0)); layer.paste(t, (CX[i], CY)); base.alpha_composite(layer)
    frames.append(base.convert('RGB'))
frames += [frames[-1]] * 10
import os
SC = float(os.environ.get('REPLAY_SCALE', '1'))
if SC != 1:
    frames = [f.resize((int(W * SC), int(H * SC)), Image.LANCZOS).quantize(colors=int(os.environ.get('REPLAY_COLORS', '96')), dither=Image.Dither.NONE).convert('RGB') for f in frames]
out = sys.argv[1]
frames[0].save(out, save_all=True, append_images=frames[1:], duration=int(1000 / sim['fps']), loop=0, optimize=True)
if len(sys.argv) > 2: frames[-1].save(sys.argv[2])
print(out, len(frames), 'frames')
