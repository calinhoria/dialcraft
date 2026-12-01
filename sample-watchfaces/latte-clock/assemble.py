#!/usr/bin/env python3
"""Latte Baked: the clock is part of the coffee. Ten GPT Image edits of the user's reference latte (art/j<j>-<abcd>.png, digits j..j+3 at the four
slots) give 40 position-specific patches (slot p of picture j shows digit (j+p) % 10). Patches are cut at fixed slot rectangles with feathered
edges and colour-matched to the scene. Scene = one picture with its digits blended away (median of all ten inside the clock band).
Usage: python3 assemble.py [HHMM ...]   -> build/scene.png, build/p<slot>_<digit>.png, build/test-<HHMM>.png"""
import glob, json, os, sys
import numpy as np
from PIL import Image, ImageFilter
D = os.path.dirname(os.path.abspath(__file__)) + '/'; B = D + 'build/'; os.makedirs(B, exist_ok=True)
W, H = 390, 450
# fixed slot rectangles in the 896 x 1200 source pictures (x0, x1), gaps between digits are tight so boundaries sit at the middle of each gap
SRC_W, SRC_H = 896, 1200; Y0, Y1 = 395, 760
SLOTS = [(52, 244), (244, 418), (474, 664), (664, 856)]; COLON = (418, 474)
FEATHER = 9
def screen(img):                                        # 896 x 1200 -> 390 x 450 (the same crop and scale the faces use)
    w, h = img.size; ch = int(w * H / W); t = (h - ch) // 2; return img.crop((0, t, w, t + ch)).resize((W, H), Image.LANCZOS)
files = sorted(glob.glob(D + 'art/j*-*.png')); assert len(files) == 10, files
pics = {}
for f in files:
    j = int(os.path.basename(f)[1]); im = Image.open(f).convert('RGB')
    if im.size != (SRC_W, SRC_H): im = im.resize((SRC_W, SRC_H), Image.LANCZOS)
    pics[j] = screen(im)
sc = W / SRC_W; k = SRC_W / W
def box(x0, x1): return (int(round(x0 * sc)), int(round((Y0 - 83) * sc * 1.0 * 1.0)) , int(round(x1 * sc)), int(round((Y1 - 83) * sc)))
# scene: picture 2, with the clock band replaced by the median of all ten (digits differ per slot, the swirl is common)
stack = np.stack([np.asarray(pics[j]).astype(np.float32) for j in range(10)]); med = np.median(stack, axis=0)
scene = np.asarray(pics[2]).astype(np.float32).copy()
by0, by1 = int((Y0 - 83) * sc) - 4, int((Y1 - 83) * sc) + 4
scene[by0:by1, :] = med[by0:by1, :]
# the bright specular spot near the top is removed: the top of the scene (above the clock band) comes from art/nohl-2345.png (a GPT Image edit of
# picture 2 with the highlight replaced by crema, everything else identical), feathered into the band over 22 px
nh = np.asarray(screen(Image.open(D + 'art/nohl-2345.png').convert('RGB').resize((SRC_W, SRC_H), Image.LANCZOS))).astype(np.float32)
FY0, FY1 = 108, 132
wgt = np.clip((FY1 - np.arange(H)) / float(FY1 - FY0), 0, 1)[:, None, None]
scene = scene * (1 - wgt) + nh * wgt
Image.fromarray(np.clip(scene, 0, 255).astype('uint8')).save(B + 'scene.png')
geo = {'slots': [], 'colon': None}
def edge_mask(w, h, fe, sides):                        # alpha 1 inside, ramping to 0 over `fe` px on the chosen sides (l, r, t, b)
    m = np.ones((h, w), np.float32)
    for s in sides:
        r = np.linspace(0, 1, fe + 1)[1:]
        if s == 'l': m[:, :fe] *= r[None, :]
        if s == 'r': m[:, -fe:] *= r[::-1][None, :]
        if s == 't': m[:fe, :] *= r[:, None]
        if s == 'b': m[-fe:, :] *= r[::-1][:, None]
    return m
for p, (x0, x1) in enumerate(SLOTS):
    bx = box(x0, x1); PADX = 9                                      # neighbouring patches overlap by PADX px and crossfade, so no seam shows
    bx = (bx[0] - PADX, bx[1], bx[2] + PADX, bx[3]); pw, ph = bx[2] - bx[0], bx[3] - bx[1]
    for d in range(10):
        j = (d - p) % 10; crop = np.asarray(pics[j].crop(bx)).astype(np.float32)
        a = edge_mask(pw, ph, FEATHER, 'tblr')
        # the shared inner edges stay hard: neighbouring patches meet in the gap between the digits
        Image.fromarray(np.dstack([np.clip(crop, 0, 255), a * 255]).astype('uint8'), 'RGBA').save(B + f'p{p}_{d}.png')
    geo['slots'].append({'x': bx[0], 'y': bx[1], 'w': pw, 'h': ph})
cb = box(*COLON); geo['colon'] = {'x': cb[0], 'y': cb[1], 'w': cb[2] - cb[0], 'h': cb[3] - cb[1]}
json.dump(geo, open(B + 'geometry.json', 'w'))
def render(hhmm):
    base = Image.open(B + 'scene.png').convert('RGBA')
    # the colon from picture 2 (all ten have it in the same place)
    cx = pics[2].crop(cb); cm = edge_mask(cb[2] - cb[0], cb[3] - cb[1], 6, 'lrtb'); base.alpha_composite(Image.fromarray(np.dstack([np.asarray(cx), cm * 255]).astype('uint8'), 'RGBA'), (cb[0], cb[1]))
    for p, ch in enumerate(hhmm):
        base.alpha_composite(Image.open(B + f'p{p}_{ch}.png'), (geo['slots'][p]['x'], geo['slots'][p]['y']))
    return base.convert('RGB')
_sc = Image.open(B + 'scene.png').convert('RGBA'); _cx = pics[2].crop(cb); _cm = edge_mask(cb[2] - cb[0], cb[3] - cb[1], 6, 'lrtb')
_sc.alpha_composite(Image.fromarray(np.dstack([np.asarray(_cx), _cm * 255]).astype('uint8'), 'RGBA'), (cb[0], cb[1])); _sc.convert('RGB').save(B + 'scene-colon.png')     # the scene with the colon baked in
for t in (sys.argv[1:] or ['1009', '2345', '0158', '1234']): render(t).save(B + f'test-{t}.png')
print('slots', geo['slots'], 'colon', geo['colon'])
