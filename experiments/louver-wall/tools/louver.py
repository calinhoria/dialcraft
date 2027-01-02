"""The louver wall. Screen 432 x 514: 64 rows of slats (8 points each), 10 columns. Four canvases of 216 x 240 hold only flat colours (16 steps a channel);
one still picture OVER them gives every slat its rounded shine, its gap, the posts between the columns and the date. A slat that turns gets a narrower band and another colour.
Every effect returns (face, step): which side a slat shows at each point of its row, and how far it is turned (0 towards us, 4 on edge, 5 catching the light)."""
import numpy as np, os
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter as G, zoom
W, H, P, Y0, RW = 432, 514, 8, 8, 60; XC = np.array([0, 43, 86, 130, 173, 216, 259, 302, 346, 389, 432]); COL = np.searchsorted(XC, np.arange(W), 'right') - 1; MID = (XC[1:] + XC[:-1]) / 2
FONTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../assets/fonts/')
BG = (0, 0, 17); NAVY, COPPER, SAND, INK = range(4)
#           rest             1                2                3                on edge          in the light
SIDE = [[(17, 51, 102), (17, 51, 102), (17, 34, 85), (17, 51, 102), (17, 51, 102), (51, 102, 170)],
        [(255, 153, 85), (238, 136, 68), (204, 102, 51), (170, 85, 51), (170, 85, 51), (255, 204, 153)],
        [(255, 221, 170), (238, 187, 136), (204, 153, 102), (204, 153, 102), (204, 153, 102), (255, 238, 204)],
        [(17, 34, 85), (17, 34, 85), (17, 34, 68), (17, 34, 85), (17, 34, 85), (34, 68, 136)]]
BAND = [(0, 8), (0, 8), (2, 8), (4, 8), (5, 8), (0, 8)] # hinged at the lower edge: one rectangle less for each step
LUT = np.array([[[SIDE[f][s] if BAND[s][0] <= y < BAND[s][1] else BG for y in range(P)] for s in range(6)] for f in range(4)], 'uint8')
def flat(face, step): return LUT[face, step].transpose(0, 2, 1, 3).reshape(RW * P, W, 3)
def digit(c, rows=24, w=158):
    f = ImageFont.truetype(FONTS + 'Montserrat-Bold.ttf', 900); i = Image.new('L', (1500, 1500)); ImageDraw.Draw(i).text((400, 200), c, 255, font=f, stroke_width=6, stroke_fill=255); i = i.crop(i.getbbox())
    w = {'1': 92}.get(c, w); o = np.zeros((rows, 176), bool); o[:, (176 - w) // 2:(176 - w) // 2 + w] = np.asarray(i.resize((w, rows * P), Image.LANCZOS)).reshape(rows, P, w).mean(1) > 127; return o
def wall(time):
    m = np.zeros((RW, W), bool)
    for i, c in enumerate(time): r, x = (4, 31)[i // 2], (40, 216)[i % 2]; m[r:r + 24, x:x + 176] = digit(c)
    for e in XC[1:-1]: # an edge that almost touches a post ends at the post
        for k in range(1, 9): r = m[:, e - k] & ~m[:, e - k - 1] & m[:, e]; m[r, e - k:e] = False
        for k in range(8, 0, -1): r = m[:, e - 1] & m[:, e + k - 1] & ~m[:, e + k]; m[r, e:e + k] = False
    return m
def over(day=None): # premultiplied colour and alpha of the still picture over the canvases
    y, x = np.mgrid[:H, :W]; k = y % P; dark = np.array([.95, .66, .46, .28, .13, .03, 0, .42])[k]; shine = np.array([0, 0, 0, 0, .10, .30, .40, .05])[k]
    u = np.abs(x - MID[COL]) / 21.6; dark = 1 - (1 - dark) * (1 - .55 * u ** 3); shine = shine * (1 - .75 * u ** 2)
    n = G(np.random.default_rng(2).normal(size=(H, W)), (.3, 7)); dark = np.clip(dark + n / n.std() * .018, 0, 1)
    e = np.min(np.abs(x[..., None] - XC[None, None, 1:-1]), -1); e2 = (x[..., None] == XC[None, None, 1:-1] + 1).any(-1); dark = np.where(e < 1, .94, np.where(e2, np.maximum(dark, .6), dark))
    a = 1 - (1 - dark) * (1 - shine); rgb = shine[..., None] * np.array([1, .96, .88]) * (1 - dark[..., None])
    im = Image.new('L', (W * 4, H * 4)); d = ImageDraw.Draw(im); f = ImageFont.truetype(FONTS + 'Montserrat-Bold.ttf', 88); d.text((W * 2, 484 * 4), 'FRI 01   72%', 255, font=f, anchor='ms'); t = np.asarray(im.resize((W, H), Image.LANCZOS)) / 255.
    s = np.clip(G(t, 3.5) * 2.2, 0, .8) * (day != 0)
    for al, c in ((s, (.93, .80, .60) if day else (0, .01, .05)), (t, (.03, .07, .22) if day else (1, .80, .62))): rgb = rgb * (1 - al[..., None]) + np.array(c) * al[..., None]; a = a * (1 - al) + al
    return rgb, a[..., None]
R, C = np.mgrid[:RW, :10]; rng = np.random.default_rng(7)
def wide(a): return a[:, COL] # a value for each slat -> for each point of its row
def turn(A, B, u):
    """u 0..1: side A turns on to side B; on arrival the slat catches the light for a moment (u up to 1.35)"""
    s = np.select([u <= 0, u < .25, u < .7, u < .9, u < 1.8], [0, 3, 4, 3, 5], 0); return np.where(u < .5, A, B), s
def wave(n): # a diagonal wave runs through the wall: dark slats glow for a moment as they turn over, those of the digits flash
    m = wall('1009'); per = 56; dark = [(NAVY, 3), (NAVY, 3), (COPPER, 4), (COPPER, 3), (COPPER, 3), (COPPER, 3), (COPPER, 4), (NAVY, 3), (NAVY, 5), (NAVY, 5), (NAVY, 5)]; lit = [(COPPER, 2), (COPPER, 2), (COPPER, 5), (COPPER, 5), (COPPER, 5), (COPPER, 5), (COPPER, 5), (COPPER, 5), (COPPER, 5), (COPPER, 5), (COPPER, 0)]; D, B = np.array(dark), np.array(lit)
    for t in range(n):
        pos = (RW - R) + (C - 4.5) * -1.8; u = wide(((t % per) / per * 92 - 12 - pos) * .85); k = np.floor(u).astype(int); go = (k >= 0) & (k < 11); k = k.clip(0, 10)
        yield np.where(go, np.where(m, B[k, 0], D[k, 0]), np.where(m, COPPER, NAVY)), np.where(go, np.where(m, B[k, 1], D[k, 1]), 0)
def clatter(n): # the minute changes: column after column the slats fall over, top to bottom
    a, b = [np.where(wall(k), COPPER, NAVY) for k in ('1009', '1010')]; jit = rng.random((RW, 10)) * 3; low = R >= 30; order = (R - 30) * .75 + C * 2.6 + jit; lone = [(rng.integers(0, 112), rng.integers(0, 30 + 30 * (i % 2)), rng.integers(0, 10)) for i in range(70)]
    for t in range(n):
        u1 = np.where(low, (t - 14 - order) / 6, -1); u2 = np.where(low, (t - 68 - order) / 6, -1)
        f, s = turn(a, b, np.clip(wide(u1), 0, 2)); g, q = turn(b, a, np.clip(wide(u2), 0, 2)); k = wide(u2) > 0; f = np.where(k, g, f); s = np.where(k, q, s)
        v = np.full((RW, 10), -1.)
        for t0, r, c in lone: d = (t - t0) % 112; v[r, c] = d if d < 9 else v[r, c]
        v = wide(v); calm = (v >= 0) & (s == 0); s = np.where(calm, np.array([1, 2, 3, 4, 3, 2, 5, 5, 0])[v.astype(int).clip(0)], s); yield f, s
def wind(n): # gusts run over the wall like over a field of wheat: every slat gives way a little and swings back
    m = wall('1009')
    for t in range(n):
        q = 2 * np.pi * t / 112; X = C - 4.5; bend = 5 * np.sin(X * .32 + q) + 3 * np.sin(X * .55 - 2 * q + 2); a = 2 * np.pi * (R + X * 1.6 + bend) / 34 - 3 * q; b = 2 * np.pi * (R - X * 1.1 + bend * .5) / 52 - 2 * q + 2; v = wide(np.sin(a) + .55 * np.sin(b))
        s = np.select([v > 1.05, v > -.2, v > -.75, v > -1.2], [5, 0, 2, 3], 4); d = np.select([v > .8, v > -.95], [5, 0], 1)
        yield np.where(m, COPPER, NAVY), np.where(m, d, s)
def sides(n): # the back of the slats has the opposite colour: the whole wall turns from night to day and back
    m = wall('1009'); A = np.where(m, COPPER, NAVY); B = np.where(m, INK, SAND); dist = np.hypot((R - 30) * P, (MID[C] - 216)); jit = rng.random((RW, 10)) * 1.2
    for t in range(n):
        o1 = (R * .62 + C * 1.9 + jit); o2 = ((59 - R) * .62 + (9 - C) * 1.9 + jit); u1 = wide((t - 3 - o1) / 4.5); u2 = wide((t - 59 - o2) / 4.5); f, s = turn(A, B, np.clip(u1, 0, 2)); g, q = turn(B, A, np.clip(u2, 0, 2)); k = u2 > 0; yield np.where(k, g, f), np.where(k, q, s)
