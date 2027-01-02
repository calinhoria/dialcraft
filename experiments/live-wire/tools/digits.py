"""The ten digits as shapes: one cell of 180 x 214 points each, the digit 142 x 184 from y 12. copper: fat and rounded, tube: one line of even width. -> art/guide-<kind>.png (5 x 2, 2 times)"""
import numpy as np, os, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
CW, CH, TOP, DH, K = 180, 214, 12, 184, 4; FONTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../assets/fonts/')
def copper(c):
    f = ImageFont.truetype(FONTS + 'Montserrat-Bold.ttf', 900); i = Image.new('L', (1500, 1500)); ImageDraw.Draw(i).text((400, 200), c, 255, font=f, stroke_width=6 if c == '4' else 14, stroke_fill=255); i = i.crop(i.getbbox())
    w = {'1': 92, '4': 150}.get(c, 142); i = i.resize((w * K, DH * K), Image.LANCZOS); o = Image.new('L', (CW * K, CH * K)); o.paste(i, ((CW - w) * K // 2, TOP * K)); return o.filter(ImageFilter.GaussianBlur(9)).point(lambda v: max(0, min(255, (v - 118) * 12)))
def arc(cx, cy, rx, ry, a, b): t = np.radians(np.linspace(a, b, 60)); return [(cx + rx * np.cos(x), cy + ry * np.sin(x)) for x in t]
T = {'0': [arc(90, 104, 54, 75, 0, 360)], '1': [[(62, 62), (102, 30), (102, 179)]], '2': [arc(90, 78, 50, 49, -165, 35) + [(40, 178), (143, 178)]], '3': [[(42, 30), (136, 30), (88, 88)] + arc(88, 133, 51, 46, -90, 150)], '4': [[(112, 179), (112, 30), (36, 136), (146, 136)]],
  '5': [[(134, 30), (54, 30), (48, 96)] + arc(86, 128, 52, 51, -125, 145)], '6': [arc(96, 128, 62, 99, -62, -180)[:60] + arc(89, 128, 53, 51, 180, -180)], '7': [[(38, 30), (142, 30), (76, 179)]], '8': [arc(90, 67, 45, 38, 90, 450), arc(90, 142, 53, 37, -90, 270)], '9': [arc(84, 80, 62, 99, 118, 0) + arc(91, 80, 53, 51, 0, 360)]}
def tube(c, wide=33):
    o = Image.new('L', (CW * K, CH * K)); d = ImageDraw.Draw(o); r = wide * K / 2
    for l in T[c]:
        for (x, y), (u, v) in zip(l, l[1:]):
            n = int(max(abs(u - x), abs(v - y))) + 1
            for k in range(n + 1): X, Y = (x + (u - x) * k / n) * K, (y + (v - y) * k / n) * K; d.ellipse((X - r, Y - r, X + r, Y + r), 255)
    return o
KIND = dict(copper=copper, tube=tube)
def mask(kind, c): return np.asarray(KIND[kind](c).resize((CW, CH), Image.LANCZOS)) / 255.
if __name__ == '__main__':
    for kind in KIND:
        s = Image.new('L', (CW * K * 5, CH * K * 2)); [s.paste(KIND[kind](str(i)), (i % 5 * CW * K, i // 5 * CH * K)) for i in range(10)]; s.resize((1800, 856), Image.LANCZOS).save(f'art/guide-{kind}.png')
