"""The effects. Every function (n pictures) -> still picture (514, 432, 3) and n pictures like it, 0..1. They run round in 112 pictures (L). Everything is found from the shape of a digit and its place, never from its neighbour."""
import numpy as np, os; from PIL import Image, ImageDraw, ImageFont; from scipy.ndimage import gaussian_filter as G, distance_transform_edt as DT, map_coordinates as MC
from skimage.measure import find_contours; from skimage.graph import MCP_Geometric
import digits
W, H, L = 432, 514, 112; Y, X = np.mgrid[:H, :W].astype('float32'); AT = [(32, 18), (220, 18), (32, 248), (220, 248)]; TIME = os.environ.get('TIME4', '1009')
VIOLET, LILAC, WHITE = np.array([.46, .16, 1.]), np.array([.74, .5, 1.]), np.array([.98, .95, 1.])
def still(kind, time=TIME):
    s = Image.open(f'art/{kind}.png').convert('RGB').resize((900, 428), Image.LANCZOS); p = Image.new('RGB', (W, H)); idea = Image.open('../../previews/rectangle-ideas/8-live-wire.png').convert('RGB'); iso = np.asarray(idea.crop((290, 512, 424, 633)).resize((40, 36), Image.LANCZOS)) / 255.
    o = np.zeros((H, W, 3)); M = []
    for (x, y), c in zip(AT, time):
        i = int(c); d = np.asarray(s.crop((i % 5 * 180, i // 5 * 214, i % 5 * 180 + 180, i // 5 * 214 + 214))) / 255.; m = digits.mask(kind, c); d = d * np.clip(G(m, .7) * 4, 0, 1)[..., None]
        o[y:y + 214, x:x + 180] = np.maximum(o[y:y + 214, x:x + 180], d); k = np.zeros((H, W)); k[y:y + 214, x:x + 180] = m; M.append(k)
        f = np.nonzero(m[193] > .5)[0]; cx = x + int((f[0] + f[-1]) / 2); o[y + 196:y + 232, cx - 20:cx + 20] = np.maximum(o[y + 196:y + 232, cx - 20:cx + 20], iso)
    t = Image.new('L', (W, H)); d = ImageDraw.Draw(t); f = ImageFont.truetype(digits.FONTS + 'Montserrat-Bold.ttf', 22); w = sum(d.textlength(c, f) + 3 for c in 'FRI 01') - 3; x = 216 - w / 2
    for c in 'FRI 01': d.text((x, 474), c, 255, font=f, anchor='ls'); x += d.textlength(c, f) + 3
    a = np.asarray(t)[..., None] / 255.; return o * (1 - a) + np.array([.84, .74, 1.]) * a, M
def lines(ls, w, s=3): # [(points, strength)] -> picture 0..1 of lines w points wide
    i = Image.new('L', (W * s, H * s)); d = ImageDraw.Draw(i)
    for p, k in sorted(ls, key=lambda l: l[1]):
        q = [((x + .5) * s, (y + .5) * s) for x, y in p]; c = int(255 * min(1, k))
        if len(q) > 1: d.line(q, c, max(1, round(w * s)), 'curve')
    return np.asarray(i.resize((W, H), Image.BOX)) / 255.
def glow(p, a, colour): return p + (colour - p) * a[..., None] if a.ndim == 2 else p
def bolt(p, q, r, rough=.16, step=5.): # a jagged line by halving
    p, q = np.array(p, float), np.array(q, float); l = [p, q]; d = np.hypot(*(q - p)) * rough
    while len(l) < 65 and np.hypot(*(l[1] - l[0])) > step:
        o = [l[0]]
        for a, b in zip(l, l[1:]): v = b - a; n = np.array([-v[1], v[0]]) / (np.hypot(*v) + 1e-6); o += [(a + b) / 2 + n * r.normal() * d, b]
        l = o; d *= .55
    return np.array(l)
def spot(x, y, r): return np.clip(r + .5 - np.hypot(X - x, Y - y), 0, 1) # a flat disc: soft light turns into blocks
def paint(p, ls, core=1.6, halo=5, soft=.62): # white wire, violet light close around it
    if not ls: return p
    p = glow(p, lines(ls, halo) * soft, VIOLET); return glow(p, np.clip(lines(ls, core) * 1.1, 0, 1), WHITE)
def outline(m, lev=.5): return sorted([c[:, ::-1] for c in find_contours(G(m, .6), lev) if len(c) > 60], key=len, reverse=True)
def even(c, step=1.): s = np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))]; n = int(s[-1] / step); t = np.linspace(0, s[-1], n + 1)[:-1]; return np.stack([np.interp(t, s, c[:, 0]), np.interp(t, s, c[:, 1])], 1)

def leap(n):
    """A: arcs climb between two digits. Each half runs from its digit to a place on the border of the two cells that is the same for every digit."""
    S, M = still('copper'); O = [outline(m)[0] for m in M]; F = []; D = [DT(m > .5) for m in M]
    # two digits, pictures it starts and lasts, where the two halves meet
    P = [(0, 1, 0, 52, lambda u: (216, 176 - 122 * u)), (1, 3, 28, 50, lambda u: (338 + 20 * u, 240)), (3, 2, 56, 52, lambda u: (216, 412 - 122 * u)), (2, 0, 84, 50, lambda u: (96 - 24 * u, 240))]
    for t in range(n):
        p = S.copy(); big, fine, rim = [], [], np.zeros((H, W))
        for j, (a, b, at, last, way) in enumerate(P):
            k = (t - at) % L
            if k >= last: continue
            HB, HT = 3, 6; u = k // HB * HB / last; m = np.array(way(u), float); r = np.random.default_rng(j * 1000 + k // HB); f = np.random.default_rng(j * 777 + k // HT); g = 1.
            m[1 if j in (0, 2) else 0] += 5 * np.sin(k // HB * 2.2)
            for d in (a, b):
                r = np.random.default_rng([j, k // HB, d]); f = np.random.default_rng([j, k // HT, d]) # its own dice: a half never depends on the other digit
                e = O[d]; w = np.hypot(*(e - m).T); q = e[w.argmin()]; big.append((bolt(q, m, r, .17), g)); rim = np.maximum(rim, g * np.clip(1.15 - np.hypot(X - q[0], Y - q[1]) / (70 if k < 4 else 46), 0, 1)); i = (q - m) / (np.hypot(*(q - m)) + 1e-6)
                p = glow(p, spot(*q, 6 if k > 2 else 10) * .8 * g, VIOLET); p = glow(p, spot(*q, 3.5 if k > 2 else 6) * g, WHITE)
                for h in np.linspace(-1.1, 1.1, 4) if last - k > 4 else (): # threads that crawl over the metal
                    h += f.normal() * .2; l = (34 + 34 * f.random()) * min(1, .5 + k / 8) * min(1, (k % HT + 1.5) / 3); v = np.array([i[0] * np.cos(h) - i[1] * np.sin(h), i[0] * np.sin(h) + i[1] * np.cos(h)]); z = bolt(q, q + v * l, f, .13, 7); ok = [D[d][int(np.clip(y, 0, 513)), int(np.clip(x, 0, 431))] > 1 for x, y in z]; c = next((s for s, o in enumerate(ok) if not o and s > 2), len(z)); fine.append((z[:c], 1))
            if k % 9 < 6 and last - k > 4: f = np.random.default_rng(j * 55 + k // 9); z = bolt(m, m + f.normal(size=2) * (9, 9) + (0, 0), f, .2); fine.append((z, 1))
        edge = sum(np.clip(1 - np.abs(D_ - 1.2) / 1.6, 0, 1) * (D_ > 0) for D_ in D); p = glow(p, np.clip(edge * rim, 0, 1), LILAC)
        p = paint(p, fine, 1.5, 3, .5); F.append(paint(p, big, 3, 8, .8).astype('float32'))
    return S, F

def charge(n):
    """B: a charge runs along the edge of every digit, a second one the other way round its holes."""
    S, M = still('copper'); F = []; C = []
    for i, m in enumerate(M):
        for j, c in enumerate(outline(m)[:3]): C.append((even(c), 2 if j == 0 else -1, i * .23 + j * .4, 1 if j else 2))
    for t in range(n):
        p = S.copy(); hot, mid, old, heads = [], [], [], []
        for q, (c, laps, ph, many) in enumerate(C):
            N = len(c)
            for h in range(many):
                a = (t / L * laps + ph + h / many) * N; s = np.sign(laps); idx = lambda u, v: c[((a - s * np.arange(u, v)) % N).astype(int)]; z = N / many
                hot.append((idx(0, int(z * .13)), 1)); mid.append((idx(0, int(z * .32)), 1)); old.append((idx(0, int(z * .6)), 1)); heads.append((idx(0, 1)[0], q, h))
        p = glow(p, lines(old, 3.2), VIOLET); p = glow(p, lines(mid, 3.6), LILAC); p = glow(p, lines(hot, 3.4), WHITE); sp = []
        for (x, y), q, h in heads: p = glow(p, spot(x, y, 5.5), LILAC); p = glow(p, spot(x, y, 3.5), WHITE)
        for q, (c, laps, ph, many) in enumerate(C): # sparks that stay behind where the charge passed, 4 pictures each
            for h in range(many):
                for e in range(0, L, 5):
                    k = (t - e - q * 2) % L
                    if k < 4:
                        r = np.random.default_rng(q * 999 + h * 77 + e); x, y = c[int((((e + q * 2) / L * laps + ph + h / many) * len(c)) % len(c))]
                        for _ in range(2): v = r.normal(size=2); v *= (12 + 14 * r.random()) / np.hypot(*v); sp.append((bolt((x, y), (x + v[0], y + v[1]), r, .2, 5), 1))
        F.append(paint(p, sp, 1.4, 1.4, 0).astype('float32'))
    return S, F

def tree(m, seed, many=9):
    """Lightning inside a shape: the cheapest ways through a rough ground from the foot to the top and to places on the edge. -> [(points, distance of its start from the foot, main?)], longest way"""
    r = np.random.default_rng(seed); ys, xs = np.nonzero(m > .5); x0, y0 = xs.min() - 2, ys.min() - 2; s = m[y0:ys.max() + 3, x0:xs.max() + 3]; d = DT(s > .5); c = np.exp(1.3 * r.normal(size=s.shape)) * .5 + np.exp(1.1 * G(r.normal(size=s.shape), 4) * 14); c[d < 5] *= 3; c[d <= 1.5] = -1
    fy = s.shape[0] - 6; fx = int(np.mean(np.nonzero(d[fy] > 2)[0])); mc = MCP_Geometric(c); cost, _ = mc.find_costs([(fy, fx)]); plain, _ = MCP_Geometric(np.where(d > 1.5, 1., -1)).find_costs([(fy, fx)]); plain = np.where(np.isfinite(plain), plain, -1); used = np.zeros(s.shape, int); out = []; far = plain.copy()
    for k in range(many):
        e = np.unravel_index(np.argmax(np.where((d > 1.6) & (d < (9 if k > 1 else 14)), far, -1)), s.shape)
        if far[e] <= 20: break
        w = mc.traceback(e); new = [q for q in w if not used[q]]; 
        for q in w: used[q] = 1
        far = np.minimum(far, DT(1 - used) * 3.2) if k else np.minimum(far, DT(1 - used) * 3.2)
        b = max(0, len(w) - len(new) - 1); pts = np.array(w[b:], float)[:, ::-1] + (x0, y0); keep = np.r_[0:len(pts):3, len(pts) - 1]; out.append((pts, plain[w[b]], k < 2))
    return out, plain.max()
def strike(n):
    """C: a thin leader feels its way up through the digit, then the whole way lights at once and dies away."""
    S, M = still('copper'); F = []; Z = [[tree(m, i * 10 + k + 3) for k in range(3)] for i, m in enumerate(M)]; ON = [0, 19, 9, 28]; D = [DT(m > .5) for m in M]; E = [np.clip(1 - np.abs(d - 1.2) / 1.7, 0, 1) * (d > 0) for d in D]
    for t in range(n):
        p = S.copy(); thin, big, tips = [], [], []
        for i in range(4):
            k = (t + ON[i]) % L; v, k = divmod(k * 3, L); k = k / 3; T, far = Z[i][v]; v = k / 15 # 37 pictures a strike
            if k < 15:
                for z, a, main in T:
                    l = int((v * far * 1.05 - a) * .93)
                    if l > 2: thin.append((z[:l], .8)); tips += [z[l]] if l < len(z) else []
            else:
                q = k - 15; way = [(z, 1) for z, _, main in T if main]; rest = [(z, 1) for z, _, main in T if not main]
                if q == 0: p = glow(p, lines(way, 3.4), WHITE); thin += rest
                elif q < 8: big += way; thin += rest if q < 6 else []; p = glow(p, E[i] * (2 <= q < 8), LILAC); p = glow(p, spot(*T[0][0][0], 7), LILAC)
                elif q < 15: cutoff = (q - 7) / 7 * far; big += [(z[max(0, int((cutoff - a) * .93)):], 1) for z, a, main in T if main and len(z) - int((cutoff - a) * .93) > 2] # the charge runs out at the top
        p = paint(p, thin, 1.4, 3.2, .6); p = paint(p, big, 3.4, 7.5, .8)
        for x, y in tips: p = glow(p, spot(x, y, 3.6), WHITE)
        F.append(p.astype('float32'))
    return S, F

WAY = {'9': [digits.arc(91, 80, 53, 51, 62, 360)[:-1] + digits.arc(84, 80, 62, 99, 0, 118)], '6': [digits.arc(96, 128, 62, 99, -62, -180)[:-1] + digits.arc(89, 128, 53, 51, 180, -118)]} # one thread where two would touch
def tube(n):
    """D: plasma lives in glass digits: threads that wander from wall to wall between the ends, after a few sputters when the screen wakes."""
    S, M = still('tube'); F = []; rr = np.random.default_rng(5); Q = []
    for (x, y), c in zip(AT, TIME):
        for l in WAY.get(c, digits.T[c]): q = even(np.array(l) + (x, y), 3.); q = np.stack([G(q[:, z], 3, mode='wrap' if c in '08' else 'nearest') for z in (0, 1)], 1); v = np.gradient(q, axis=0); v = np.stack([G(v[:, 0], 2), G(v[:, 1], 2)], 1); nv = np.stack([-v[:, 1], v[:, 0]], 1) / np.hypot(*v.T)[:, None]; Q.append((q, nv, [(rr.uniform(0, 6.28, 6), rr.choice([-1, 1], 6)) for _ in range(3)], c in '08'))
    for t in range(n):
        p = S.copy(); w = 2 * np.pi * t / L; a, b = [], []
        for i, (q, nv, N, ring) in enumerate(Q):
            on = 1. if t > 22 else [0, 0, 0, 1, 1, 0, 0, 0, 0, 1, 1, 1, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 1][max(0, t - i)]
            if not on: continue
            n_ = len(q); j = np.arange(n_); s = j / n_ * 2 * np.pi * (1 if ring else n_ * 3 / 260.); free = 1 if ring else np.clip(np.minimum(j, n_ - 1 - j) / 5, 0, 1)
            for k, (ph, sg) in enumerate(N[:2]):
                HOLD = 7 if k == 0 else 14; u = np.round((t + i * 3 + np.round(j / n_ * 4) * HOLD * (.25 if ring else .5)) // HOLD * HOLD); T = 2 * np.pi * u / L # a place keeps its shape for some pictures, the change runs along the tube
                o = sum(A * np.sin(f * s * (1 if ring else 1.1) + sg[z] * m * T + ph[z]) for z, (A, f, m) in enumerate([(5.5, 2, 2), (4.5, 5, 3), (2.6, 11, 5)])) ; o = np.clip(o, -10, 10) * free; z = q + nv * o[:, None]
                if ring: z = np.r_[z, z[:1]]
                if k == 0: a.append((z, on))
                else: [b.append((z[int(n_ * g):int(n_ * (g + .13)) + 1], on)) for g in (.1, .43, .76)]
        p = glow(p, lines(b, 2.4), np.array([.62, .2, .95])); p = glow(p, lines(a, 6) * .85, VIOLET); p = glow(p, lines(a, 2.6), np.array([1, .86, 1.])); F.append(p.astype('float32'))
    return S, F
