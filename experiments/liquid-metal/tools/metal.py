"""Liquid metal: one thick blob climbs straight up out of a pool on the floor; where it has passed, the metal stands as the clock. The digits never stretch or move (a stretched digit looks as if it tips towards you). Shape: soft fields that add up and are cut at a level, so drops, necks and digits melt into each other. Volume: the shape is blown up like a balloon (Poisson). Light: a picture of a mirror ball, looked up by the direction of the surface."""
import sys, os, numpy as np, cv2; HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, HERE + '/../sun-smoke/tools')
from scipy.ndimage import gaussian_filter as gf; from multiprocessing import get_context; from PIL import Image; import screen; from screen import *; HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); screen.HERE = HERE; rects.B = HERE + '/build/enc-metal'; from digits import shape, X0, Y0, DW, DH
e = lambda u: (lambda q: q * q * (3 - 2 * q))(np.clip(u, 0, 1)); blur = lambda a, s: cv2.GaussianBlur(a, (0, 0), float(s), borderType=cv2.BORDER_CONSTANT) if s > .3 else a
def art(f, size=None): im = Image.open(f).convert('RGB'); return im if size is None else np.asarray(im.resize(size, 3), 'float32') / 255
def ball():
    a = np.asarray(art(HERE + '/art/ball.png'), 'float32') / 255; l = a.max(-1) > .06; y, x = np.nonzero(l); x0, x1, y0, y1 = np.percentile(x, .2), np.percentile(x, 99.8), np.percentile(y, .2), np.percentile(y, 99.8); return cv2.GaussianBlur(a, (0, 0), 3), ((x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2)
def floor():
    im = art(HERE + '/art/floor.png'); w, h = im.size; n = min(w, round(h * 432 / 514)); q = min(h, round(w * 514 / 432)); im = im.crop(((w - n) // 2, (h - q) // 2, (w - n) // 2 + n, (h - q) // 2 + q)).resize((432, 514), 3); return np.asarray(im, 'float32') / 255 * .8
cv2.setNumThreads(1); BALL, (BX, BY, BRX, BRY) = ball(); FLOOR = floor(); POOL = 458
SLOW = 2.2; M = 100 # the rise takes about 4 seconds
TOP = 26 + Y0; climb = lambda T, a, b: (lambda u: u + .35 * (e(u) - u))(np.clip((T - a) / (b - a), 0, 1))
def levels(T): return POOL + 14 - (POOL + 14 - TOP + 5) * climb(T, -.15, 3.1), POOL + 30 - (POOL + 30 - TOP + 40) * climb(T, .75, 4.0) # upper and lower end of the blob
def plan(total=328, least=30): # the quarters the blob is in get the rectangles
    w = []
    for T in np.arange(M + 8) / 16: a, b = levels(T); up = np.clip((244 - a) / 60, 0, 1) * (1 - .8 * e((T - 4.0) / .7)); lo = np.clip((b + 70 - 244) / 120, .0, 1) * (1 - .8 * e((T - 3.4) / .7)); w.append([up + .06, up + .06, lo + .06, lo + .06])
    w = np.array(w).T; return (least + (total - 4 * least) * w / w.sum(0)).astype(int)
def inflate(m, u, steps): # Poisson: how thick the metal is inside the shape, at half size; u: the last one, to begin with
    k = cv2.resize(m, (216, 257), interpolation=cv2.INTER_AREA); u = u * (k > .02)
    for _ in range(steps): v = np.zeros_like(u); u = u * .996; v[1:-1, 1:-1] = (u[:-2, 1:-1] + u[2:, 1:-1] + u[1:-1, :-2] + u[1:-1, 2:]) * .25; u = (v + .25) * np.clip(k * 1.02, 0, 1)
    return u
def steel(c): # the watch has 16 steps a channel: clean blue-grey steps instead of greenish ones; what is warm stays warm
    l = np.rint((c[..., 0] * .3 + c[..., 1] * .5 + c[..., 2] * .2) * 15); k = np.stack([l - 1, l, l + 1], -1).clip(0, 15) / 15; w = np.clip((c[..., 0] - c[..., 2] - .06) * 8, 0, 1)[..., None]; return k * (1 - w) + c * w
def glance(a):
    time, seed = a; r = np.random.default_rng(seed); D = []; out = []; order = [(2, .10), (3, .24), (0, .62), (1, .76)] # the lower digits first, the upper ones out of them
    for p, t0 in order:
        x, y = PLACE[p]; s = shape(time[p]); m = np.zeros((514, 432), 'float32'); w = min(s.shape[1], 432 - x); m[y:y + s.shape[0], x:x + w] = s[:, :w]; cols = np.nonzero(m[y + Y0 + DH - 14:y + Y0 + DH].max(0) > .5)[0]; D.append((p, t0 + r.uniform(-.03, .03), m, y + Y0 + DH, x + X0 + DW / 2, (cols.min() + cols.max()) / 2))
    full = np.max([d[2] for d in D], 0); base = FLOOR
    wide = blur(full, 7); wx = lambda T, k, q: sum(np.sin(xx / w + T * v + k * z) * h for w, v, z, h in ((31, 1.7, 1, .5), (19, -2.3, 2, .3), (53, 1.1, 3, .6))) * q
    sm = lambda s, q: gf(r.normal(size=(514, 432)), s, mode='wrap').astype('float32') * s * q; n1, n2 = sm(40, 3.2), sm(27, 2.2); bump = [(r.uniform(50, 382), r.uniform(0, 6), r.uniform(26, 44)) for _ in range(5)]; u = np.zeros((257, 216), 'float32')
    for i in range(-3, M):
        T = i / 16; t = T / SLOW; F = np.zeros((514, 432), 'float32'); calm = 1 - e((t - .9) / 1.1)
        used = climb(T, .05, 3.0); rx, ry = 206 - 30 * used, 21 - 9 * used; F += blur((((xx - 216) / rx) ** 2 + ((yy - POOL - 4) / ry) ** 2 < 1).astype('float32'), 5) # the pool
        for bx, ph, q in bump: F += .55 * (1 - used) * np.exp(-(((xx - bx - 9 * np.sin(t * 3 + ph)) / q) ** 2 + ((yy - POOL + 8 + 7 * np.sin(t * 7 + ph)) / 13) ** 2))
        top, bot = levels(T); side = np.abs(xx - 216) / 196; arch = 1 - e((T - 2.75) / .9); yt = top + 95 * arch * side ** 2.4 + wx(T, 1, 5 * arch); yb = bot + 34 * (1 - side ** 2) * arch + wx(T, 2, 16) # a round head, its lower end runs off in tongues
        below = np.clip((yy - yt) / 9, 0, 1); body = np.clip((yb - yy) / 16, 0, 1) * np.clip((1.0 - side) * 12, 0, 1) * below * np.clip((POOL + 8 - yy) / 8, 0, 1); body = blur(body.astype('float32'), 5)
        set_ = np.maximum(e((yy - yb) / 75), e((T - 3.9) / .5)); F += below * (full * set_ + wide * 1.25 * (1 - set_)) + 1.2 * body # behind the head the metal draws together into the digit
        for p, t0, m, foot, cx, fx in D: # what still connects the rows, thinner and thinner, then gone
            neck = (1 - e((T - (3.1 if p < 2 else 2.2)) / 1.0)) * np.clip((foot + 10 - top) / 20, 0, 1)
            if neck > 0 and p < 2: wd = 5 + 20 * neck; F += 1.1 * neck ** .5 * np.exp(-((xx - fx) / (wd * (.6 + .4 * (np.abs(yy - foot - 12) / 22).clip(0, 1.4)))) ** 2) * np.clip((yy - foot + 20) / 12, 0, 1) * np.clip((foot + 42 - yy) / 12, 0, 1) * below
        cov = np.clip((F - .46) * (3.2 + 9 * (1 - calm)), 0, 1); cov = cov * cov * (3 - 2 * cov); u = inflate(cov, u, 260 if i == -3 else 110)
        if i < 0: continue
        h = np.sqrt(np.maximum(cv2.resize(u, (432, 514), interpolation=cv2.INTER_CUBIC), 0) * 4) * 1.9; h = blur(h, 1.6); wave = (4.5 * calm + 1.2) * (np.roll(n1, int(-t * 70), 0) + .7 * np.roll(n2, int(t * 46), 1)); h = h + wave * np.clip(h / 20, 0, 1)
        gy, gx = np.gradient(h); nz = 1 / np.sqrt(gx ** 2 + gy ** 2 + 1); nx, ny = -gx * nz, -gy * nz; turn = .10 * np.sin(2 * np.pi * (T - 3.6) / 2.625) * e((T - 3.4) / .8); nx = nx + turn; k = np.maximum(1, np.hypot(nx, ny) / .965); nx, ny = nx / k, ny / k; ny = ny - .43 * np.clip(1 - nx ** 2 - ny ** 2, 0, 1) # the bright reflection faces us: solid digits; the light wanders a little
        c = cv2.remap(BALL, (BX + nx * BRX).astype('float32'), (BY + ny * BRY).astype('float32'), cv2.INTER_LINEAR); c = np.clip(c * .98 + np.array([.19, .22, .27]), 0, 1); c = steel(c); g = cov[..., None]; out.append(base * (1 - g) + c * g)
    return np.stack(out).astype('float32'), full
if __name__ == '__main__':
    J = [('1009', 3), ('0836', 5), ('2147', 8)][:int(sys.argv[1]) if len(sys.argv) > 1 else 3]
    with get_context('fork').Pool(3) as p: gl = p.map(glance, J, 1)
    film('metal', gl, 82, plan())
