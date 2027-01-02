"""The still parts: stone digit with the texture of art/dry.png, the gorge, the date."""
import numpy as np; from PIL import Image, ImageDraw, ImageFont; from scipy.ndimage import gaussian_filter as G, distance_transform_edt as edt
from film import shape, CW, CH, TOP
HH, WW, XS, YS, POOL = 514, 432, (40, 216), (0, 256), 494
def texture(h, w, seed):
    """soft patches of the stone in art/dry.png laid over each other at random, so that no seam and no mirror shows"""
    a = Image.open('art/dry.png').convert('RGB').resize((651, 870), Image.LANCZOS); a = np.asarray(a) / 255.; L = a.sum(-1); ok = edt((L > 1.5) & (G(L, 2) > 1.5)); r = np.random.default_rng(seed); low = np.stack([G(a[..., i] * (L > 1.5), 14) / (G((L > 1.5) * 1., 14) + 1e-3) for i in range(3)], -1); z = np.zeros((h + 80, w + 80, 3)); n = np.zeros((h + 80, w + 80)) + 1e-6
    R = 25; c = np.argwhere(ok > R + 5); yy, xx = np.mgrid[-R:R, -R:R]; m = np.clip((R - np.hypot(yy, xx)) / 7, 0, 1)
    for y in range(20, h + 60, 20):
        for x in range(20 + (y // 20 % 2) * 10, w + 60, 20): v, u = c[r.integers(len(c))]; q = (a - low)[v - R:v + R, u - R:u + R]; s = np.s_[y:y + 2 * R, x:x + 2 * R]; s = np.s_[y - 10:y - 10 + 2 * R, x - 10:x - 10 + 2 * R]; t = z[s]; k = m[:t.shape[0], :t.shape[1], None]; t[:] = t * (1 - k) + q[:t.shape[0], :t.shape[1]] * k
    return z[30:30 + h, 30:30 + w] * 1.1 + np.array([.875, .80, .69])
def stone(ch, wet=None):
    """(rgb, alpha) of 256 x 176; wet 0..1: where water has run"""
    al = shape(ch); hi = edt(al > .5); t = np.clip(hi / 7, 0, 1); H = G(np.sqrt(1 - (1 - t) ** 2) * 7 * (al > .5), 1.0); gy, gx = np.gradient(H); z = texture(CH, CW, ord(ch)) * 1.02
    l = (gx * .45 + gy * .9); l = np.sign(l) * np.abs(l) ** .9; z = z * (1 - .34 * np.clip(-l, 0, 1.2))[..., None]; z = z + (np.array([1, .97, .9]) - z) * (.42 * np.clip(l, 0, 1))[..., None]
    if wet is not None: z = z * (1 - wet[..., None] * np.array([.09, .08, .07]))
    return z.clip(0, 1), al
def gorge():
    f = WW * 1.05 / 1085; a = Image.open('art/gorge.png').convert('RGB'); w, h = round(1085 * f), round(1450 * f); a = np.asarray(a.resize((w, h), Image.LANCZOS)) / 255.; x = (w - WW) // 2; y = round(1330 * f) - POOL; return a[y:y + HH, x:x + WW] if y + HH <= h else np.pad(a[y:], ((0, y + HH - h), (0, 0), (0, 0)), mode='edge')[:, x:x + WW]
CREAM = np.array([228, 210, 182]) / 255
def glaze(z):
    """the stone z as a thin picture over a flat cream one: (rgb, alpha). Lies above the canvas, so grain and bevel show through the water"""
    l = z.sum(-1) / CREAM.sum(); dark = l < 1; c = np.where(dark[..., None], np.array([.34, .24, .14]), np.array([1, .99, .95])); v = ((z - CREAM) * (c - CREAM)).sum(-1) / ((c - CREAM) ** 2).sum(-1); return c, np.clip(v, 0, 1)
def still(t, wets, date=True):
    """(what lies under the canvases, rgb and alpha of what lies over them)"""
    o = gorge() * .8; s = np.zeros((HH, WW)); C = np.zeros((HH, WW, 3)); A = np.zeros((HH, WW)); D = []
    for i, c in enumerate(t): z, al = stone(c, wets.get(c)); x, y = XS[i % 2], YS[i // 2]; n = min(CH, HH - y); q, v = glaze(z); D.append((al[:n], x, y)); s[y:y + n, x:x + CW] = np.maximum(s[y:y + n, x:x + CW], al[:n]); m = np.s_[y:y + n, x:x + CW]; w = (v * al)[:n]; C[m] = np.where(w[..., None] > A[m][..., None], q[:n], C[m]); A[m] = np.maximum(A[m], w)
    o *= (1 - .55 * G(s, 16))[..., None]; o *= (1 - .8 * G(np.roll(s, (6, 5), (0, 1)), 5))[..., None]
    for al, x, y in D: c = o[y:y + len(al), x:x + CW]; c[:] = c * (1 - al[..., None]) + CREAM * al[..., None]
    if date: im = Image.new('L', (WW * 4, HH * 4)); ImageDraw.Draw(im).text((222 * 4, 265 * 4), 'FRI 01', 255, font=ImageFont.truetype('../../assets/fonts/Montserrat-Bold.ttf', 96), anchor='ms'); a = np.asarray(im.resize((WW, HH), Image.LANCZOS)) / 255.; C = np.where(a[..., None] > 0, np.array([.93, .87, .76]), C); A = np.where(a > 0, a, A)
    return o, C, A[..., None]
yy, xx = np.mgrid[:HH, :WW]; SCREEN = np.clip(106.5 - np.hypot(np.maximum(0, 106 - np.minimum(xx, 431 - xx)), np.maximum(0, 106 - np.minimum(yy, 513 - yy))), 0, 1)[..., None]
