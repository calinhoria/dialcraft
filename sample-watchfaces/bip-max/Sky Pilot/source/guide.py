#!/usr/bin/env python3
"""the layout guide GPT Image paints over: flat shapes at the exact positions"""
import math, os; from PIL import Image, ImageDraw, ImageFont
from geometry import *
K = 3; H = os.path.dirname(os.path.abspath(__file__)); im = Image.new('RGB', (SW * K, SH * K)); d = ImageDraw.Draw(im); s = lambda *v: [x * K for x in v]
d.rounded_rectangle(s(6, 6, SW - 6, SH - 6), (RAD - 6) * K, fill=(26, 27, 29))
d.rounded_rectangle(s(30, 30, SW - 30, SH - 30), (RAD - 30) * K, fill=(34, 35, 38))
def seg(a0, a1):                                                       # a raised black segment of the minute ring between two hours
    n = [a0 + (a1 - a0) * i / 24 for i in range(25)]; o = [edge(a, 9)[:2] for a in n]; i = [edge(a, 27)[:2] for a in reversed(n)]
    d.polygon([(x * K, y * K) for x, y in o + i], fill=(17, 17, 19), outline=(60, 61, 64), width=3)
P = 6.6 * K; row = 0; yy = 0                                            # honeycomb: 6.6 screen px from cell to cell
while yy < im.height:
    for i in range(-1, int(im.width / P) + 2):
        x = (i + (row % 2) / 2) * P; R = P / 3 ** .5 * .80; q = [(x + R * math.sin(math.radians(t)), yy + R * math.cos(math.radians(t))) for t in range(0, 360, 60)]
        if im.getpixel((min(max(int(x), 0), im.width - 1), min(int(yy), im.height - 1))) != (0, 0, 0): d.polygon(q, fill=(7, 7, 8))
    yy += P * 3 ** .5 / 2; row += 1
for h in range(12):
    lo, hi = (7.5 if h in (0, 6) else 5.2), (7.5 if h in (11, 5) else 5.2)
    if h == 0: lo = 12.5
    if h == 11: hi = 12.5
    seg(h * 30 + lo, h * 30 + 30 - hi)
def word(y, t, px, wide, track, col):
    f = ImageFont.truetype(os.path.dirname(os.path.abspath(__file__)) + '/../../../../assets/fonts/Exo2-SemiBold.ttf', px * K); ws = [f.getlength(c) + track * K for c in t]; m = Image.new('L', (round(sum(ws)) + 40, px * K * 2)); q = 20
    for c, w in zip(t, ws): ImageDraw.Draw(m).text((q, px * K), c, font=f, fill=255, anchor='lm', stroke_width=2); q += w
    m = m.crop(m.getbbox()); m = m.resize((round(m.width * wide), m.height)); im.paste(col, (CX * K - m.width // 2, y * K - m.height // 2), m)
word(113, 'PILOT', 20, 1.45, .9, (150, 158, 160)); word(136, 'AIR NAVIGATOR', 17, 1.3, .5, (240, 172, 36))
for h in range(1, 12):                                                 # block markers
    x, y, dx, dy = edge(h * 30, 13); n = 38 if h in (3, 9) else 44; w = 11 if h != 6 else 13
    if h == 6: n = 40
    d.polygon([(px * K, py * K) for px, py in ((x - dy * w, y + dx * w), (x + dy * w, y - dx * w), (x - dx * n + dy * w, y - dy * n - dx * w), (x - dx * n - dy * w, y - dy * n + dx * w))], fill=(240, 240, 238), outline=(120, 122, 125), width=5)
def poly(pts, col, out=None, w=0): d.polygon([(px * K, py * K) for px, py in pts], fill=col, outline=out, width=w)
STEEL, WHITE = (132, 134, 138), (242, 242, 240)                         # the "12": two white block figures in one broad polished steel frame
twelve = Image.open(H + '/art/material-dial.png').convert('RGB').crop((588, 10, 864, 198)); im.paste(twelve.resize((100 * K, 68 * K), Image.LANCZOS), (166 * K, 23 * K))   # the framed "12", in its final finish
def disc(c, r, col): d.ellipse([(c[0] - r) * K, (c[1] - r) * K, (c[0] + r) * K, (c[1] + r) * K], fill=col)
def octo(c, m, col): (x, y), (a, b, q) = c, OCT; q -= m * .42; a -= m; b -= m; poly([(x - a + q, y - b), (x + a - q, y - b), (x + a, y - b + q), (x + a, y + b - q), (x + a - q, y + b), (x - a + q, y + b), (x - a, y + b - q), (x - a, y - b + q)], col)
FLOOR = (52, 34, 44)
disc(LEFT, RL, (150, 148, 144)); disc(LEFT, RL - 5, (30, 30, 32)); disc(LEFT, RL - 7, FLOOR)
disc(SUB, RSUB, (24, 24, 26)); disc(SUB, RSUB - 2, FLOOR)
octo(RIGHT, 0, (96, 97, 100)); octo(RIGHT, 2, (14, 14, 15)); octo(RIGHT, 6.5, (70, 71, 74)); octo(RIGHT, 8, FLOOR)
disc(LOW, RLOW, (28, 28, 30)); d.pieslice([(LOW[0] - RLOW) * K, (LOW[1] - RLOW) * K, (LOW[0] + RLOW) * K, (LOW[1] + RLOW) * K], ARC[1] - 90, 215 - 90, fill=(170, 170, 168))
d.pieslice([(LOW[0] - ARC[3]) * K, (LOW[1] - ARC[3]) * K, (LOW[0] + ARC[3]) * K, (LOW[1] + ARC[3]) * K], ARC[0] - 90, ARC[1] - 90, fill=WHITE); disc(LOW, ARC[2], (30, 30, 32)); disc(LOW, ARC[2] - 2, FLOOR)
for (x, y, w, h), o in ((DATE, (120, 122, 125)), (HEART, (200, 30, 40))): d.rounded_rectangle(s(x - w / 2, y - h / 2, x + w / 2, y + h / 2), 5 * K, fill=(4, 4, 5), outline=o, width=2 * K)
im.save(H + '/art/guide.png')
