# scene.png: the static axes + labels (opaque black, 390x450).  still.png: the reference state of the live parts (editor preview only, transparent).
# python3 make_scene.py   (needs Pillow)
from PIL import Image, ImageDraw, ImageFont
import math, os
H = os.path.dirname(os.path.abspath(__file__)); B = H + '/build/'
S = 4; W, Hh = 390, 450
OX, OY, R = 184, 186, 111
CY_ = (42, 223, 213); BL = (79, 176, 224); WH = (238, 240, 242)
SERIF = '/System/Library/Fonts/Supplemental/Times New Roman.ttf'; SERIFI = '/System/Library/Fonts/Supplemental/Times New Roman Italic.ttf'
SANS = B + 'outfit-400.ttf'
def F(p, s): return ImageFont.truetype(p, int(s * S))
def P(v): return int(round(v * S))
def new(bg): return Image.new('RGBA', (W * S, Hh * S), bg)
def down(im): return im.resize((W, Hh), Image.LANCZOS)
def line(d, a, b, w, col): d.line([(P(a[0]), P(a[1])), (P(b[0]), P(b[1]))], fill=col, width=P(w))
def arrow(d, tip, ang, col, L=13, Wd=4.5):
    ux, uy = math.cos(ang), math.sin(ang); bx, by = tip[0] - ux * L, tip[1] - uy * L
    d.polygon([(P(tip[0]), P(tip[1])), (P(bx - uy * Wd), P(by + ux * Wd)), (P(bx + uy * Wd), P(by - ux * Wd))], fill=col)
def text_c(d, xy, s, font, col, anchor='mm'): d.text((P(xy[0]), P(xy[1])), s, font=font, fill=col, anchor=anchor)

# ---- scene (axes, labels, the (cos, sin) caption) ----
im = new((0, 0, 0, 255)); d = ImageDraw.Draw(im)
line(d, (OX, 311), (OX, 30), 2, WH); arrow(d, (OX, 20), -math.pi / 2, WH)
line(d, (32, OY), (342, OY), 2, WH); arrow(d, (352, OY), 0, WH)
f1 = F(SERIF, 31); fi = F(SERIFI, 31)
text_c(d, (171, 59), '1', f1, WH); text_c(d, (312, 205), '1', f1, WH)
text_c(d, (68, 205), '−1', f1, WH); text_c(d, (164, 281), '−1', f1, WH)
text_c(d, (202, 33), 'y', fi, WH); text_c(d, (343, 166), 'x', fi, WH)
down(im).convert('RGB').save(B + 'scene.png')

# ---- still: the circle, the dashed projections, the arm, the angle and the dot at the reference angle (46.5 deg) ----
th = math.radians(46.5); px, py = OX + R * math.cos(th), OY - R * math.sin(th)
st = new((0, 0, 0, 0)); d = ImageDraw.Draw(st)
d.ellipse([P(OX - R), P(OY - R), P(OX + R), P(OY + R)], outline=CY_ + (255,), width=P(2))
def dashed(a, b, col, on=6, off=5):
    L = math.hypot(b[0] - a[0], b[1] - a[1]); ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L; t = 0
    while t < L:
        e = min(t + on, L); line(d, (a[0] + ux * t, a[1] + uy * t), (a[0] + ux * e, a[1] + uy * e), 1, col); t += on + off
dashed((OX, py), (px, py), (150, 160, 165, 255)); dashed((px, py), (px, OY), (150, 160, 165, 255))
ar = 30
d.pieslice([P(OX - ar), P(OY - ar), P(OX + ar), P(OY + ar)], -46.5, 0, fill=(14, 70, 78, 255))
d.arc([P(OX - ar), P(OY - ar), P(OX + ar), P(OY + ar)], -46.5, 0, fill=(45, 156, 219, 255), width=P(2))
line(d, (OX, OY), (px - 8 * math.cos(th), py + 8 * math.sin(th)), 2, WH)
arrow(d, (px - 5 * math.cos(th), py + 5 * math.sin(th)), -th, WH, 11, 4)
d.ellipse([P(px - 6), P(py - 6), P(px + 6), P(py + 6)], fill=WH)
text_c(d, (OX + 46 * math.cos(th / 2), OY - 46 * math.sin(th / 2)), 'θ', F(SERIFI, 27), BL + (255,))
fs = F(SANS, 25); cap = '(%.2f, %.2f)' % (math.cos(th), math.sin(th)); d.text((P(300), P(82)), cap, font=fs, fill=WH + (255,), anchor='ms')
down(st).save(B + 'still.png')
print('scene + still', round(px, 1), round(py, 1))

# ---- AOD scene: the axes, the labels (no caption) and the plain unit circle, dimmed to about 35 % ----
a = Image.open(B + 'scene.png').convert('RGB'); ring = Image.open(B + 'still.png').convert('RGBA')
ci = new((0, 0, 0, 0)); d = ImageDraw.Draw(ci); d.ellipse([P(OX - R), P(OY - R), P(OX + R), P(OY + R)], outline=CY_ + (255,), width=P(2))
from PIL import ImageEnhance
blk = Image.new('RGB', a.size, (0, 0, 0)); ImageDraw.Draw(blk)
cap = Image.new('L', a.size, 0); ImageDraw.Draw(cap).rectangle([220, 55, 390, 92], fill=255); a.paste(blk, (0, 0), cap)     # no caption in AOD
a.paste(down(ci).convert('RGB'), (0, 0), down(ci))
Image.eval(a, lambda v: int(v * 0.35)).save(B + 'scene_aod.png')
