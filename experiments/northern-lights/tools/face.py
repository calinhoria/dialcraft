"""What lies under and over the canvases: night sky, digits, stars, date."""
import sys, os; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(1, HERE + '/../../ink-windows/tools')
import numpy as np; from PIL import Image, ImageDraw, ImageFont; from scipy.ndimage import gaussian_filter as G; from paper import mask, CW, CH, XS, YS, FONTS
ys, xs = np.mgrid[:514, :432]; e = np.hypot(np.maximum(0, 106 - np.minimum(xs, 431 - xs)), np.maximum(0, 106 - np.minimum(ys, 513 - ys))); screen = np.clip(106.5 - e, 0, 1)[..., None]
NIGHT = np.array([6, 9, 42.])
def digits(t):
    h = np.zeros((514, 432)); [h.__setitem__((slice(YS[i // 2], YS[i // 2] + CH), slice(XS[i % 2], XS[i % 2] + CW)), mask(c)) for i, c in enumerate(t)]; return h
def over(t):
    h = digits(t); im = Image.new('L', (432 * 4, 514 * 4)); d = ImageDraw.Draw(im); F = ImageFont.truetype(FONTS + 'Montserrat-Bold.ttf', 120); s = 'FRI 01'; x = 864 - (sum(d.textlength(c, F) + 14 for c in s) - 14) / 2
    for c in s: d.text((x, 1072), c, 255, font=F, anchor='ls'); x += d.textlength(c, F) + 14
    date = np.asarray(im.resize((432, 514), Image.LANCZOS)) / 255.
    for X, Y, r in ((196, 16, 5), (62, 60, 3.5), (22, 176, 3.5), (416, 262, 4), (206, 496, 4), (388, 470, 3)): # stars: four points, still, on the upper picture
        X, Y, r = X * 4, Y * 4, r * 4; q = r * .2; d.polygon([(X, Y - r), (X + q, Y - q), (X + r, Y), (X + q, Y + q), (X, Y + r), (X - q, Y + q), (X - r, Y), (X - q, Y - q)], 255)
    q = np.asarray(im.resize((432, 514), Image.LANCZOS)) / 255.; row = np.zeros(514)
    for y in YS: row[y:y + CH] = np.clip((np.arange(CH) / CH - .5) / .5, 0, 1)
    c = np.array([255, 255, 255.]) * (1 - row[:, None, None]) + np.array([196, 250, 228.]) * row[:, None, None]; m = np.maximum(h, q); sh = np.maximum(.5 * np.clip(G(h, 5) * 1.3, 0, 1), .6 * np.clip(G(date, 4) * 2.4, 0, 1)) * (1 - m); a = m + sh # a soft dark edge keeps the digits apart from the brightest band
    return ((c * m[..., None] + NIGHT * .4 * sh[..., None]) / np.maximum(a, 1e-6)[..., None]), a[..., None]
def join(o, t, P={}):
    if t not in P: P[t] = over(t)
    p, a = P[t]; return ((p * a + o * (1 - a)) * screen).round().clip(0, 255).astype('uint8')
def sky(): o = np.empty((514, 432, 3)); o[:] = NIGHT; return o
