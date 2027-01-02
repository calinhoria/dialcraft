"""The approved picture -> a scene for every place that lies behind ALL digits: what the card hides is filled from other parts of the same picture.
build/scene.npz: lit (4, 206, 176, 3) without near trees, bolt and creature; near (4, 206, 176) alpha of the black trees; night (4, 206, 176, 3) in canvas steps; beast (h, w) alpha"""
import numpy as np; from PIL import Image, ImageDraw; from scipy.ndimage import gaussian_filter as G, binary_dilation, binary_erosion, binary_fill_holes, label, binary_propagation, zoom
from cellsrc import cell, CW, CH
k = 2; LW = np.array([.3, .59, .11]); INK = np.array([17, 12, 30]) / 255; Y, X = np.mgrid[:CH * k, :CW * k] / k
def grow(m, r): d = int(r * k); y, x = np.mgrid[-d:d + 1, -d:d + 1]; return binary_dilation(m, x * x + y * y <= d * d)
def fill(p, ok):
    """smooth continuation of p from where ok into the rest: near places first, then ever wider"""
    o = np.zeros_like(p); w = np.zeros(ok.shape); q = p * ok[..., None]
    for s in (3, 6, 12, 24, 48, 120): a = G(ok.astype(float), s); b = np.stack([G(q[..., c], s) for c in range(3)], -1); u = np.clip(a * 6, 0, 1) * (1 - w); o += u[..., None] * b / np.maximum(a, 1e-9)[..., None]; w += u
    return o / np.maximum(w, 1e-9)[..., None]
def poly(pts, blur=.5): i = Image.new('L', (CW * k * 3, CH * k * 3)); ImageDraw.Draw(i).polygon([(x * k * 3, y * k * 3) for x, y in pts], fill=255); return G(np.asarray(i.resize((CW * k, CH * k), Image.BOX)) / 255., blur)
P = [cell(i, k) for i in range(4)]; L = [p @ LW for p in P]; near, bare, know = [], [], []; beast = None
for i in range(4):
    p, l = P[i], L[i]; s = (p[..., 2] - p[..., 0] > .03) | (l > .2); lab, n = label(s); s = lab == np.bincount(lab[lab > 0]).argmax(); s = ~grow(~grow(s, 5), 5); s = binary_erosion(s, iterations=3) # the scene inside the digit
    if i == 2: zone = (X > 97) & (Y > 8) & (Y < 132) | (X > 90) & (Y > 38) & (Y < 132)
    else: zone = np.zeros_like(s)
    dark = binary_propagation(s & (l < .24) & ~zone, mask=s & (l < .50) & ~zone); d2 = grow(dark, 1.6) & s & ~zone
    ok = s & ~grow(dark, 2.4)
    if i == 2: ok &= ~(grow(zone & s & (l < .55), 3) & (X > 88) & (Y < 134)); body = zone & s & (X < 156) & (l < .58) & (X > 96)
    if i == 1: bolt = s & (l > .80) & (Y < 172); ok &= ~grow(bolt, 3.5)
    for c, x1, y1, x2, y2 in ((2, 106, 86, 160, 134), (1, 42, 144, 62, 164), (3, 25, 106, 43, 126), (3, 148, 90, 164, 110), (2, 16, 140, 40, 162)):
        if c == i: ok &= ~((X > x1) & (X < x2) & (Y > y1) & (Y < y2))
    b = fill(p, ok); bl = b @ LW; a = np.clip((bl - l) / (bl - INK @ LW), 0, 1) * d2; near.append(np.clip(a * 1.08, 0, 1)); bare.append(np.where(ok[..., None], p, b)); know.append(ok)
# the creature: its right half, mirrored
x0, ax = 74, 119.5; h = body[:134 * k, int(ax * k):156 * k]; lab, n = label(h); h = lab == np.bincount(lab[lab > 0]).argmax(); h = binary_fill_holes(h | False) & body[:134 * k, int(ax * k):156 * k]; full = np.concatenate([h[:, ::-1], h], 1).astype(float); full = G(full, .6)
full *= np.clip((132 - np.arange(134 * k) / k) / 22, 0, 1)[:, None] ** .7; beast = full[14 * k:]
# what is missing comes from elsewhere: (place, x, y, w, h) <- (source place, x, y, mirrored), only the detail, its brightness is that of the new place
PASTE = [(0, 8, 82, 66, 78, 3, 8, 28, 0), (0, 4, 150, 82, 54, 3, 10, 146, 0), (0, 138, 60, 34, 110, 1, 142, 60, 0), (0, 138, 150, 36, 54, 2, 120, 148, 1), (0, 4, 4, 50, 76, 3, 10, 24, 1),
    (1, 58, 52, 54, 104, 0, 88, 62, 1), (1, 30, 100, 40, 60, 3, 12, 60, 0), (1, 4, 150, 50, 54, 2, 40, 150, 1), (1, 130, 160, 44, 44, 2, 50, 150, 0),
    (2, 60, 44, 52, 90, 0, 88, 66, 0), (2, 106, 20, 50, 112, 3, 8, 14, 1), (2, 4, 160, 40, 44, 3, 40, 160, 0), (2, 130, 160, 44, 44, 3, 20, 152, 1),
    (3, 58, 42, 52, 56, 0, 88, 92, 1), (3, 8, 112, 100, 44, 2, 44, 128, 0), (3, 4, 168, 36, 36, 2, 60, 160, 1), (3, 130, 168, 44, 36, 2, 100, 160, 0)]
lit = []
for i in range(4):
    ok = know[i]; base = fill(bare[i], ok); det = np.zeros(ok.shape); w = np.zeros(ok.shape)
    for c, x, y, ww, hh, q, sx, sy, m in PASTE:
        if c != i: continue
        x, y, ww, hh, sx, sy = (v * k for v in (x, y, ww, hh, sx, sy)); hh = min(hh, CH * k - max(y, sy)); ww = min(ww, CW * k - max(x, sx)); src = bare[q] @ LW; low = G(src * know[q], 9 * k) / np.maximum(G(know[q].astype(float), 9 * k), .02); r = np.where(know[q], src / np.maximum(low, .05) - 1, 0)[sy:sy + hh, sx:sx + ww]; r = r[:, ::-1] if m else r
        f = np.minimum(1, np.minimum(np.minimum(np.arange(ww), np.arange(ww)[::-1])[None] / (7 * k), np.minimum(np.arange(hh), np.arange(hh)[::-1])[:, None] / (9 * k))); s = np.s_[y:y + hh, x:x + ww]; det[s] += r * f; w[s] += f
    det = np.clip(det / np.maximum(w, 1), -.3, .25); soft = np.clip(G(ok.astype(float), 2.5 * k) * 2 - 1, 0, 1)[..., None] * ok[..., None]
    lit.append(np.clip(bare[i] * soft + base * (1 + det[..., None]) * (1 - soft), 0, 1))
lit[0] *= (1 - .2 * poly([(50, 80), (55.5, 80), (56.5, 150), (48.5, 150)]) * np.clip((146 - Y) / 40, 0, 1) * np.clip((Y - 78) / 5, 0, 1))[..., None] * np.array([1, 1, .9]) ** 0
# trunks go on where the card hid them
def trunk(i, pts, y0, y1): a = poly(pts) * np.clip((y1 - Y) / (y1 - y0), 0, 1) ** .7; near[i] = np.maximum(near[i], a)
trunk(0, [(70.5, 62), (80, 66), (78.5, 110), (77, 168), (57, 168), (64, 120), (68, 90)], 120, 172); trunk(0, [(79, 122), (83, 122), (82, 150), (84, 180), (88, 200), (66, 200), (72, 172), (75, 145)], 140, 204)
trunk(0, [(82, 22), (99, 3), (84, 3), (79, 14)], 300, 301); trunk(1, [(13, 119), (19.5, 121), (17, 150), (19, 172), (3, 172), (7, 150)], 128, 172); trunk(1, [(135, 24), (143, 30), (143, 4), (134, 4)], 300, 301); trunk(1, [(140, 150), (154, 150), (159, 196), (136, 196)], 140, 196)
trunk(2, [(38, 24), (45.5, 18), (47, 3), (38.5, 3)], 300, 301); trunk(3, [(121, 16), (130, 20), (128, 3), (117, 3)], 300, 301); trunk(3, [(33, 20), (38, 20), (38, 3), (33.5, 3)], 300, 301); near[3][:20 * k, 32 * k:39 * k] *= .8
for i in range(4): lab, n = label(near[i] > .3); big = np.bincount(lab.ravel()) > 500; big[0] = True; near[i] = near[i] * grow(big[lab] & (lab > 0), 1.5)
near[1] = near[1] * np.where(X > 125, np.clip((190 - Y) / 48, 0, 1) ** .9, 1) # the big trunk goes into the fog
half = lambda a: a.reshape(a.shape[0] // k, k, a.shape[1] // k, k, *a.shape[2:]).mean((1, 3)); lit = np.array([half(a) for a in lit]); near = np.array([half(a) for a in near]); beast = half(beast)
# night: the same scene without the light of the bolt, five dark steps
TONES = np.array([(0, 0, 17), (17, 0, 34), (17, 17, 51), (34, 17, 68), (34, 34, 85), (51, 34, 102)])
def level(i):
    l = lit[i] @ LW; low = G(l, 26, mode='nearest'); y = np.arange(CH)[:, None]; return 2.1 + .9 * np.clip((y - 90) / 70, 0, 1) - .5 * np.clip((60 - y) / 60, 0, 1) + np.clip((G(l, 1.) / low - 1) * 13, -2, 1.6)
def night(lv): return TONES[np.clip(np.rint(lv), 0, len(TONES) - 1).astype(int)] / 255
LV = np.array([level(i) for i in range(4)]); N = np.array([night(v) for v in LV])
if __name__ == '__main__':
    from paper import mask; g = np.concatenate([np.concatenate([mask(c) * (.6 + .4 * ((X[::2, ::2] % 20 > 1) & (Y[::2, ::2] % 20 > 1))) for c in r], 1) for r in ('01234', '56789')]); Image.fromarray((g * 255).astype('uint8')).resize((1760, 824)).save('build/masks.png')
    np.savez_compressed('build/scene.npz', lit=lit, near=near, level=LV, night=N, beast=beast, tones=TONES); q = lambda a: np.concatenate([np.concatenate(a[:2], 1), np.concatenate(a[2:], 1)]); n = near[..., None]; ink = INK * np.ones(3)
    o = np.concatenate([q(lit * (1 - n) + ink * n), q(N * (1 - n) + np.array([0, 0, 8]) / 255 * n), q(lit)], 1); Image.fromarray((o * 255).round().astype('uint8')).resize((o.shape[1] * 2, o.shape[0] * 2), Image.LANCZOS).save('build/scene.png'); Image.fromarray((beast * 255).astype('uint8')).resize((beast.shape[1] * 4, beast.shape[0] * 4)).save('build/beast.png'); print(beast.shape)
