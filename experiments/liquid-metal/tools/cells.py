"""The metal cut into movies for the face: one for every digit at every place where it can stand (29). cells.py [place+digit ...] draws them -> build/cells/<place><digit>.npy (90 pictures, 240 x 216 x 3, 8 bit).
Near a seam every movie turns into the same neutral metal (the mean of all digits), so any two neighbours meet. The last 42 pictures are a loop."""
import sys, os, time as clock; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import metal; from metal import *
film_time = lambda s: 2 * s if s < 2.2 else s + 2.2 # the climb of the GIF (4 s) at double speed, then the light wanders as slowly as before
SHOW, LOOP = 48, 42; n = SHOW + LOOP; UP = 8; PL = [(x, y - UP) for x, y in PLACE]; POOL = metal.POOL - UP; TOP = metal.TOP - UP; OUT = HERE + '/build/cells/'; CAN = ['012', '0123456789', '012345', '0123456789']; JOBS = [(p, c) for p in range(4) for c in CAN[p]]; FX = [124, 308, 124, 308]
def levels(T): return POOL + 14 - (POOL + 14 - TOP + 5) * climb(T, -.15, 3.1), POOL + 30 - (POOL + 30 - TOP + 40) * climb(T, .75, 4.0)
def limits(climbing=385, standing=300, least=30): # the rectangles of every place in every picture
    w = []
    for T in map(film_time, np.arange(n + 8) / 16): a, b = levels(T); up = np.clip((244 - a) / 60, 0, 1) * (1 - .8 * e((T - 4.0) / .7)); lo = np.clip((b + 70 - 244) / 120, .0, 1) * (1 - .8 * e((T - 3.4) / .7)); w.append([up + .06, up + .06, lo + .06, lo + .06])
    w = np.array(w).T; total = np.where(np.arange(n + 8) < 40, climbing, standing); return (least + (total - 4 * least) * w / w.sum(0)).astype(int)
def put(p, a): x, y = PL[p]; m = np.zeros((514, 432), 'float32'); w = min(a.shape[1], 432 - x); m[y:y + a.shape[0], x:x + w] = a[:, :w]; return m
MEAN = [put(p, np.mean([shape(c) for c in CAN[p]], 0)) for p in range(4)]
def near(p): # 1 in the middle of the cell, 0 at its seams
    ax, ay = AT[p]; dx = (216 - xx - .5) if p % 2 == 0 else (xx + .5 - 216); dy = (240 - yy - .5) if p < 2 else (yy + .5 - 240); return e((dx - 1) / 11) * e((dy - 1) / (7 if p < 2 else 14))
def run(own=None, neutral=None): # the metal of the whole screen; own: (place, digit), everything else neutral
    r = np.random.default_rng(3); full = np.max(MEAN, 0); foot = [PL[p][1] + Y0 + DH for p in range(4)]; fx = None
    if own: p0, c0 = own; m = put(p0, shape(c0)); w0 = near(p0); cell = np.zeros_like(full); cell[AT[p0][1]:AT[p0][1] + 240, AT[p0][0]:AT[p0][0] + 216] = 1; mine = np.where(cell > 0, m, full); q = np.nonzero(m[foot[p0] - 14:foot[p0]].max(0) > .5)[0]; fx = (q.min() + q.max()) / 2
    sm = lambda s, q: gf(r.normal(size=(514, 432)), s, mode='wrap').astype('float32') * s * q; n1, n2 = sm(40, 3.2), sm(27, 2.2); bump = [(r.uniform(50, 382), r.uniform(0, 6), r.uniform(26, 44)) for _ in range(5)]; u = np.zeros((257, 216), 'float32'); wx = lambda T, k, q: sum(np.sin(xx / w + T * v + k * z) * h for w, v, z, h in ((31, 1.7, 1, .5), (19, -2.3, 2, .3), (53, 1.1, 3, .6))) * q
    wides = blur(full, 7), blur(mine, 7) if own else None; keep = []; out = []
    for i in range(-3, n):
        T = film_time(i / 16); t = T / SLOW; calm = 1 - e((t - .9) / 1.1); used = climb(T, .05, 3.0); rx, ry = 206 - 30 * used, 21 - 9 * used; P = blur((((xx - 216) / rx) ** 2 + ((yy - POOL - 4 + (ry - 12)) / ry) ** 2 < 1).astype('float32'), 5) # the pool; its lower edge stays where the date begins
        for bx, ph, q in bump: P += .55 * (1 - used) * np.exp(-(((xx - bx - 9 * np.sin(t * 3 + ph)) / q) ** 2 + ((yy - POOL + 8 + 7 * np.sin(t * 7 + ph)) / 13) ** 2))
        top, bot = levels(T); side = np.abs(xx - 216) / 196; arch = 1 - e((T - 2.75) / .9); yt = top + 95 * arch * side ** 2.4 + wx(T, 1, 5 * arch); yb = bot + 34 * (1 - side ** 2) * arch + wx(T, 2, 16); below = np.clip((yy - yt) / 9, 0, 1); body = np.clip((yb - yy) / 16, 0, 1) * np.clip((1.0 - side) * 12, 0, 1) * below * np.clip((POOL + 8 - yy) / 8, 0, 1); body = blur(body.astype('float32'), 5); set_ = np.maximum(e((yy - yb) / 75), e((T - 3.9) / .5)); neck = np.zeros_like(P)
        for p in (0, 1):
            k = (1 - e((T - 3.1) / 1.0)) * np.clip((foot[p] + 10 - top) / 20, 0, 1)
            if k > 0: wd = 5 + 20 * k; cx = FX[p] + ((fx - FX[p]) * np.clip((238 - yy) / 26, 0, 1) if own and p == p0 else 0); neck += 1.1 * k ** .5 * np.exp(-((xx - cx) / (wd * (.6 + .4 * (np.abs(yy - foot[p] - 12) / 22).clip(0, 1.4)))) ** 2) * np.clip((yy - foot[p] + 20) / 12, 0, 1) * np.clip((foot[p] + 42 - yy) / 12, 0, 1) * below
        F_ = lambda m, w: P + below * (m * set_ + w * 1.25 * (1 - set_)) + 1.2 * body + neck; F = F_(full, wides[0]) if not own else F_(full, wides[0]) * (1 - w0) + F_(mine, wides[1]) * w0
        cov = np.clip((F - .46) * (3.2 + 9 * (1 - calm)), 0, 1); cov = (cov * cov * (3 - 2 * cov)).astype('float32'); u = inflate(cov, u, 260 if i == -3 else 190 if i < 40 else 110)
        if i < 0: continue
        h = np.sqrt(np.maximum(cv2.resize(u, (432, 514), interpolation=cv2.INTER_CUBIC), 0) * 4) * 1.9; h = blur(h, 1.6)
        if not own: keep.append((h.astype('float16'), cov.astype('float16')))
        else: hn, cn = neutral[i]; h = (h * w0 + hn * (1 - w0)).astype('float32'); cov = (cov * w0 + cn * (1 - w0)).astype('float32')
        wave = (4.5 * calm + 1.2) * (np.roll(n1, int(-t * 70), 0) + .7 * np.roll(n2, int(t * 46), 1)); h = h + wave * np.clip(h / 20, 0, 1)
        gy, gx = np.gradient(h); nz = 1 / np.sqrt(gx ** 2 + gy ** 2 + 1); nx, ny = -gx * nz, -gy * nz; nx = nx + .10 * np.sin(2 * np.pi * (T - 3.6) / 2.625) * e((T - 3.4) / .8); k = np.maximum(1, np.hypot(nx, ny) / .965); nx, ny = nx / k, ny / k; ny = ny - .43 * np.clip(1 - nx ** 2 - ny ** 2, 0, 1)
        c = cv2.remap(BALL, (BX + nx * BRX).astype('float32'), (BY + ny * BRY).astype('float32'), cv2.INTER_LINEAR); c = steel(np.clip(c * .98 + np.array([.19, .22, .27]), 0, 1)); g = cov[..., None]; a = FLOOR * (1 - g) + c * g; b = np.clip((i - (n - 12)) / 12, 0, 1)
        if own: x, y = AT[p0]; a = a[y:y + 240, x:x + 216]
        if b: a = a * (1 - b) + out[i - LOOP] * b # the end of the loop runs into its beginning
        out.append(a.astype('float32'))
        if not own and i not in (0,): out[-1] = a.astype('float16')
    return np.stack(out), keep
def job(a): np.save(OUT + a[0].__str__() + a[1], (run(a, NEU)[0].clip(0, 1) * 255).round().astype('uint8'))
if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True); t0 = clock.time(); first, NEU = run(); np.save(OUT + 'first', ((first[0] * GLASS[..., None]).clip(0, 1) * 255).round().astype('uint8')); del first; J = [(int(a[0]), a[1]) for a in sys.argv[1:]] or [j for j in JOBS if not os.path.exists(OUT + f'{j[0]}{j[1]}.npy')]
    with get_context('fork').Pool(6) as p: p.map(job, J, 1)
    print('drawn', len(J), 'in', round(clock.time() - t0), 's')
