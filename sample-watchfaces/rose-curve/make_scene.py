# scene.png (grid, axes, title, formula box), scene_aod.png (dim axes + rose), still.png (the rose k=10 with its glow + the formula; editor preview only)
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import math, os
H = os.path.dirname(os.path.abspath(__file__)); B = H + '/build/'
S = 4; W, Hh = 390, 450
OX, OY, R = 195, 170, 108
PINK = (255, 90, 165); PINKD = (255, 60, 140); TITLE = (214, 92, 178); GOLD = (232, 178, 122); CREAM = (255, 226, 189); WH = (238, 238, 240)
SERIF = '/System/Library/Fonts/Supplemental/Times New Roman.ttf'; SERIFI = '/System/Library/Fonts/Supplemental/Times New Roman Italic.ttf'
BOX = (80, 298, 310, 346)
def F(p, s): return ImageFont.truetype(p, int(s * S))
def P(v): return int(round(v * S))
def new(bg): return Image.new('RGBA', (W * S, Hh * S), bg)
def down(im): return im.resize((W, Hh), Image.LANCZOS)
def line(d, a, b, w, col): d.line([(P(a[0]), P(a[1])), (P(b[0]), P(b[1]))], fill=col, width=P(w))
def arrow(d, tip, ang, col, L=13, Wd=5):
    ux, uy = math.cos(ang), math.sin(ang); bx, by = tip[0] - ux * L, tip[1] - uy * L
    d.polygon([(P(tip[0]), P(tip[1])), (P(bx - uy * Wd), P(by + ux * Wd)), (P(bx + uy * Wd), P(by - ux * Wd))], fill=col)
def axes(d, col, grid=None):
    if grid:
        for k in range(-6, 7):
            x = OX + 30 * k
            if 30 <= x <= 360: line(d, (x, 56), (x, 290), 1, grid)
        for k in range(-4, 4):
            y = OY + 30 * k
            if 56 <= y <= 290: line(d, (30, y), (360, y), 1, grid)
    line(d, (30, OY), (352, OY), 2, col); arrow(d, (362, OY), 0, col)
    line(d, (OX, 290), (OX, 62), 2, col); arrow(d, (OX, 52), -math.pi / 2, col)
    for t in (30, 360 - 70):
        line(d, (t, OY - 4), (t, OY + 4), 1.5, col)
    line(d, (OX - 4, 290), (OX + 4, 290), 1.5, col)
def rose(d, k, col, w, span=2 * math.pi, n=3000):
    pts = []
    for i in range(n + 1):
        th = span * i / n; r = R * math.cos(k * th); pts.append((P(OX + r * math.cos(th)), P(OY - r * math.sin(th))))
    d.line(pts, fill=col, width=P(w), joint='curve')
# ---- scene ----
im = new((0, 0, 0, 255)); d = ImageDraw.Draw(im)
axes(d, WH, grid=(30, 30, 34))
t1 = F(SERIF, 40); t2 = F(SERIF, 31)
parts = [('R', t1), ('ose ', t2), ('C', t1), ('urve', t2)]
tw = sum(d.textlength(t, font=f) for t, f in parts); x = P(195) - tw / 2
for t, f in parts: d.text((x, P(33)), t, font=f, fill=TITLE + (255,), anchor='ls'); x += d.textlength(t, font=f)
line(d, (50, 44), (180, 44), 1, TITLE); line(d, (210, 44), (340, 44), 1, TITLE)
d.polygon([(P(195), P(39)), (P(199), P(44)), (P(195), P(49)), (P(191), P(44))], fill=TITLE + (255,))
d.rounded_rectangle([P(BOX[0]), P(BOX[1]), P(BOX[2]), P(BOX[3])], radius=P(10), outline=GOLD + (255,), width=P(1.6))
down(im).convert('RGB').save(B + 'scene.png')
# ---- still: the rose with a glow, and the formula text ----
def glowrose(k, span=2 * math.pi):
    g = new((0, 0, 0, 0)); dg = ImageDraw.Draw(g); rose(dg, k, PINKD + (200,), 5, span)
    g = g.filter(ImageFilter.GaussianBlur(P(3))); dc = ImageDraw.Draw(g); rose(dc, k, PINK + (255,), 2, span); return g
st = glowrose(10); d = ImageDraw.Draw(st)
f = F(SERIFI, 28); txt = 'r = a cos(10θ)'
d.text((P(195), P(322)), txt, font=f, fill=CREAM + (255,), anchor='mm')
down(st).save(B + 'still.png')
# ---- AOD: dim axes and the rose, no grid, no title, no box ----
a = new((0, 0, 0, 255)); d = ImageDraw.Draw(a); axes(d, (120, 120, 124)); rose(d, 10, (140, 50, 90), 2)
down(a).convert('RGB').save(B + 'scene_aod.png')
print('ok')
