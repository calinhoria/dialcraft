"""bloom.py: hedge digits on which blossoms open. D = Digit(c, place, hue): D.hedge, D.full (sharp pictures with the garden around), D.opening(i), D.breeze(i) -> the box of the digit, 0..1"""
import sys, os, numpy as np, cv2; HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.append(HERE + '/../square-digits/tools')
from digits import shape, X0, Y0, DW, DH; from scipy.ndimage import distance_transform_edt as edt, gaussian_filter as G; from functools import lru_cache
PX, PAD, S = 12, 10, 3; BW, BH = DW + 2 * PX, DH + 2 * PAD; AX, AY = [44 - PX, 228 - PX] * 2, [34 - PAD] * 2 + [250 - PAD] * 2; FPS, OPEN, WIND = 16, 46, 80
HUES = dict(pink=(1, .10, .46), yellow=(1, .86, .05), white=(.98, .97, .95), violet=(.56, .20, .96), orange=(1, .40, .04), red=(.94, .06, .12), blue=(.16, .42, 1), rose=(1, .52, .66))
rd = lambda n: cv2.imread(f'{HERE}/art/{n}.png')[..., ::-1].astype('float32') / 255
e = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1))
@lru_cache(None)
def garden(): return cv2.resize(rd('garden'), (432, 514), interpolation=cv2.INTER_AREA) * .8
@lru_cache(None)
def stages(): # six stages, 160 x 160 each, alpha; radius of each against the open one
    im = rd('stages'); o = []
    for k in range(6):
        y, x = k // 3 * 512, k % 3 * 512; a = im[y:y + 512, x:x + 512]; key = np.clip((np.minimum(a[..., 0], a[..., 2]) - a[..., 1]) * 1.6 - .12, 0, 1); al = 1 - np.clip(key * 1.5, 0, 1); n, lab, st, cen = cv2.connectedComponentsWithStats((al > .5).astype('uint8')); j = 1 + int(st[1:, 4].argmax()); al = al * (cv2.dilate((lab == j).astype('uint8'), np.ones((5, 5))) > 0)
        a = a.copy(); q = np.minimum(a[..., 0], np.maximum(a[..., 1], a[..., 2] * .0) + .05); a[..., 0] = np.where(key > .03, q, a[..., 0]); a[..., 2] = np.where(key > .03, np.minimum(a[..., 2], a[..., 1] + .03), a[..., 2]); cx, cy = (cen[j] if k < 3 else {3: (250, 268), 4: (253, 258), 5: (250, 255)}[k]); r = np.sqrt(st[j][4] / np.pi)
        M = np.float32([[.3, 0, 80 - .3 * cx], [0, .3, 80 - .3 * cy]]); o.append((cv2.warpAffine(a, M, (160, 160), flags=cv2.INTER_AREA, borderValue=(1, 1, 1)), cv2.warpAffine(al.astype('float32'), M, (160, 160), flags=cv2.INTER_AREA), r))
    return o, [q[2] / o[5][2] for q in o]
@lru_cache(None)
def tinted(hue): # the white blossom in another colour; its heart stays yellow
    h = np.array(HUES[hue]); out = []
    for a, al, _ in stages()[0]:
        l = a @ np.array([.3, .55, .15]); heart = np.clip((a[..., 0] - a[..., 2] - .22) * 4, 0, 1)[..., None]; l = np.clip((l - .18) / .74, 0, 1.05)[..., None]; c = h * (.42 + .62 * l ** 1.2) * l ** .3 + np.clip(l - .86, 0, 1) * .5 * (1 - h); hc = a * np.array([1, .9, .5]) if hue not in ('yellow', 'orange') else a * np.array([.85, .42, .2]); out.append(np.dstack([c * (1 - heart) + hc * heart, al]).astype('float32'))
    return out
def sprite(hue, t): # opening 0..1: two neighbouring stages in one, both at the size of this moment
    o, r = tinted(hue), stages()[1]; q = np.clip(t, 0, 1) * 5; k = min(4, int(q)); f = q - k; want = r[k] * (1 - f) + r[k + 1] * f; f = e((f - .2) / .6)
    def at(j): return cv2.warpAffine(o[j], np.float32([[want / r[j], 0, 80 - 80 * want / r[j]], [0, want / r[j], 80 - 80 * want / r[j]]]), (160, 160), flags=cv2.INTER_LINEAR)
    a, b = at(k), at(k + 1); al = a[..., 3] * (1 - f) + b[..., 3] * f; c = (a[..., :3] * (a[..., 3] * (1 - f))[..., None] + b[..., :3] * (b[..., 3] * f)[..., None]) / np.maximum(al, 1e-4)[..., None]; return np.dstack([c, al])
class Digit:
    def __init__(d, c, place, hue):
        d.hue = hue; r = np.random.default_rng(ord(c) * 11 + place); d.m = np.pad(shape(c)[Y0:Y0 + DH, X0:X0 + DW], ((PAD, PAD), (PX, PX))).astype('float32'); dist = edt(d.m > .5); P = []
        def put(band, gap):
            q = np.argwhere(band); q = q[r.permutation(len(q))]
            for y, x in q:
                if all((x - a) ** 2 + (y - b) ** 2 > gap * gap for a, b, *_ in P): P.append((x, y))
        put((dist > 9.5) & (dist < 11.5), 18.5); put(dist > 12, 18.5); put(dist > 9.5, 15.5); n = len(P); d.n = n; P = np.array(P, float); d.x, d.y = P.T; d.size = r.uniform(25, 31, n); d.rot = r.uniform(0, 360, n); d.z = r.permutation(n); up = 1 - (d.y - PAD) / DH; d.start = .1 + .18 * (place // 2 == 0) + up * 1.15 + r.uniform(0, .5, n) ; d.len = r.uniform(.65, .95, n); d.ph = r.uniform(-.12, .12, n); d.place = place
        g = garden()[AY[place]:AY[place] + BH, AX[place]:AX[place] + BW]; big = lambda a: cv2.resize(a, (BW * S, BH * S), interpolation=cv2.INTER_CUBIC); hg = cv2.resize(rd('hedge'), (560, 560), interpolation=cv2.INTER_AREA); oy, ox = r.integers(0, 300, 2); hg = hg[oy:oy + BH, ox:ox + BW]; deep = np.clip(.45 + dist / 14, 0, 1)[..., None]; M = big(d.m)[..., None].clip(0, 1); sh = np.clip(G(np.roll(big(d.m), (9, 5), (0, 1)), 12), 0, 1)[..., None]
        d.base = (big(g) * (1 - .6 * sh)) * (1 - M) + big(hg * deep * np.array([1.12, 1.18, .80])) * M; d.hedge = d.draw(np.zeros(n)); d.full = d.draw(np.ones(n))
    def draw(d, t, dx=None, dy=None, lit=None):
        o = d.base.copy().astype('float32'); H, W = o.shape[:2]
        for i in np.argsort(d.z):
            s = d.size[i] * S / 120 * (.62 + .38 * e(t[i] * 3)) ; sp = d.cache(t[i]); n = int(80 * s) + 5; cx, cy = d.x[i] * S + (dx[i] * S if dx is not None else 0), d.y[i] * S + (dy[i] * S if dy is not None else 0); x0, y0 = int(cx) - n, int(cy) - n; A = cv2.getRotationMatrix2D((80, 80), d.rot[i], s); A[:, 2] += (cx - x0 - 80, cy - y0 - 80); q = cv2.warpAffine(sp, A, (2 * n, 2 * n), flags=cv2.INTER_AREA)
            X, Y = max(0, x0), max(0, y0); X2, Y2 = min(W, x0 + 2 * n), min(H, y0 + 2 * n); q = q[Y - y0:Y2 - y0, X - x0:X2 - x0]; u = o[Y:Y2, X:X2]; a = q[..., 3:]; sh = cv2.GaussianBlur(np.roll(q[..., 3], (4, 2), (0, 1)), (0, 0), 3.2)[..., None]; c = q[..., :3] * (1 + (lit[i] if lit is not None else 0)); u[:] = u * (1 - .62 * sh) * (1 - a) + c * a
        return cv2.resize(o, (BW, BH), interpolation=cv2.INTER_AREA).clip(0, 1)
    def cache(d, t): return sprite_q(d.hue, int(round(float(t) * 40)))
    def opening(d, i): t = i / FPS; return d.draw(np.clip((t - d.start) / d.len, 0, 1) ** .9)
    def breeze(d, i): # a gust runs over the screen from the left
        x = (d.x + AX[d.place] + .35 * (d.y + AY[d.place])) / 600; u = (i / WIND * 1.9 - .25 - x + d.ph) / .16; w = np.exp(-u * u); return d.draw(np.ones(d.n), 3.4 * w * np.cos(u * 1.6), 1.2 * w * np.sin(u * 2), .16 * w)
@lru_cache(4000)
def sprite_q(hue, k): return sprite(hue, k / 40)
def place(o, p, a): o[AY[p]:AY[p] + BH, AX[p]:AX[p] + BW] = a
# ---- the way that works: the sharp flowers lie beneath, the rectangles are the hedge over them, and every blossom opens as a growing hole in its own shape
@lru_cache(None)
def outline(): # how far the open blossom reaches in every direction, in points of the 160 picture
    a = stages()[0][5][1]; r = np.arange(4, 79, .5); th = np.radians(np.arange(360)); v = cv2.remap(a, (80 + r[None] * np.cos(th)[:, None]).astype('float32'), (80 + r[None] * np.sin(th)[:, None]).astype('float32'), cv2.INTER_LINEAR); R = r[np.argmax(v < .5, 1)]; R[(v >= .5).all(1)] = 79; return np.minimum(R, 66)
def calm(hg): # the hedge in a few big strokes, so that few rectangles can paint it
    q = cv2.pyrMeanShiftFiltering((hg * 255).clip(0, 255).astype('uint8'), 7, 46).astype('float32') / 255; return q
class Cover(Digit): # the blossoms open scattered all over the digit, in no direction (the user's wish); when[y, x]: the moment at which the flowers show here
    def __init__(d, c, place, hue, last=3.5):
        super().__init__(c, place, hue); r = np.random.default_rng(ord(c) * 5 + place); d.start = .1 + (last - 1) * (r.permutation(d.n) / d.n) ** .85 + r.uniform(0, .1, d.n); d.len = r.uniform(.6, .9, d.n)
        yy, xx = np.mgrid[:BH, :BW] + .5; own = np.full((BH, BW), -1); T = np.full((BH, BW), 1e9)
        for i in np.argsort(d.z):
            s = d.size[i] / 120; X, Y_ = xx - d.x[i], yy - d.y[i]; rho = np.hypot(X, Y_) / s; th = np.degrees(np.arctan2(Y_, X)) + d.rot[i]; q = rho / outline()[np.round(th).astype(int) % 360]; on = q < 1; own[on] = i; T[on] = (d.start[i] + d.len[i] * np.clip((q - .12) / .88, 0, 1) ** 1.25)[on]
        free = own < 0; idx = edt(free, return_distances=False, return_indices=True); near = own[idx[0], idx[1]]; T[free] = (d.start + d.len)[near][free]; out = free & (d.m < .5); T[out & ((d.full - garden()[AY[place]:AY[place] + BH, AX[place]:AX[place] + BW]).max(-1) < .04)] = 0; d.when = T
        g = garden()[AY[place]:AY[place] + BH, AX[place]:AX[place] + BW]; d.paint = calm(d.bare()) * d.m[..., None] + g * (1 - d.m[..., None])
    def bare(d): return cv2.resize(d.base, (BW, BH), interpolation=cv2.INTER_AREA)
    def frame(d, i): return np.where((d.when <= i / FPS)[..., None], d.full, d.paint)
