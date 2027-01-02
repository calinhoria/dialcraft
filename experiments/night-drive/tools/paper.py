"""The paper that lies over the ink: cream cotton with digit holes, cut edge, soft shadow inside. Cells of 176 x 206 points at x 40 / 216, y 26 / 282."""
import numpy as np, os, glob
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter as G
CW, CH, XS, YS, K = 176, 206, (40, 216), (26, 282), 4
FONTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../assets/fonts/')
def mask(c, font='Montserrat-Bold.ttf', fat=34): # a heavy rounded digit that fills its cell
    f = ImageFont.truetype(FONTS + font, 900); i = Image.new('L', (1500, 1500)); ImageDraw.Draw(i).text((400, 200), c, 255, font=f, stroke_width=18 if c == '4' else fat, stroke_fill=255); i = i.crop(i.getbbox())
    w, h = {'1': 104}.get(c, 160), 196; o = Image.new('L', (CW * K, CH * K)); o.paste(i.resize((w * K, h * K), Image.LANCZOS), ((CW - w) * K // 2, 5 * K)); return np.asarray(o.resize((CW, CH), Image.LANCZOS)) / 255.
def grain(h, w, seed=3): r = np.random.default_rng(seed); n = G(r.normal(size=(h, w)), .8); m = G(r.normal(size=(h, w)), (1.2, 3)); t = n / n.std() * .6 + m / m.std() * .8; return (t - np.roll(t, (1, 1), (0, 1))) * .011
def sheet(time='1009', date=True):
    """(rgb, alpha) of the whole screen"""
    hole = np.zeros((514, 432)); [hole.__setitem__((slice(YS[i // 2], YS[i // 2] + CH), slice(XS[i % 2], XS[i % 2] + CW)), mask(c)) for i, c in enumerate(time)]
    p = np.array([.945, .915, .86]) * (1 + grain(514, 432))[..., None]
    edge = G(hole, 1.1); lit = np.roll(edge, (-2, -2), (0, 1)) - np.roll(edge, (1, 1), (0, 1)); p = p * (1 - .32 * np.clip(-lit, 0, 1) - .10 * np.clip(G(hole, 3), 0, 1))[..., None] + .10 * np.clip(lit, 0, 1)[..., None] # bevel
    F = ImageFont.truetype(FONTS + 'Montserrat-Bold.ttf', 30); im = Image.new('L', (432, 514)); d = ImageDraw.Draw(im); s = 'FRI 01 JAN'; w = sum(d.textlength(c, F) + 3 for c in s) - 3; x = 216 - w / 2
    for c in (s if date else ''): d.text((x, 268), c, 255, font=F, anchor='ls'); x += d.textlength(c, F) + 3
    t = np.asarray(im)[..., None] / 255.; p = p * (1 - t) + np.array([.10, .11, .32]) * t
    shadow = np.clip(1 - np.roll(G(hole, 6), (5, 4), (0, 1)), 0, 1) * .85 # the paper throws it on the ink, strongest at the top left edge
    a = 1 - hole * (1 - shadow); rgb = p * ((1 - hole) / np.maximum(a, 1e-6))[..., None]; return np.clip(rgb, 0, 1), a
