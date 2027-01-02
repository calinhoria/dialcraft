"""The ten jelly digits and how they move. cut() -> shapes and light of art/ten.png; Body: a digit as soft jelly (finite elements, its own modes of swinging).
A picture is two planes: a (how much jelly) and t (light 0..1), plus the tint g on the surface; colour(place) makes RGB of them."""
import numpy as np, os
from PIL import Image
from scipy import ndimage as N, linalg as L
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); CW, CH, TALL, FLOOR, S = 206, 240, 196, 218, 2   # cell, height of a digit, its floor in the cell, S: finer inside
CREAM = np.array([255, 238, 221.])   # one the canvas can show
# light ramps, dark to bright, measured in 16-jelly.png (percentiles of each digit), the darkest lifted a little
def ramps():
    p = np.asarray(Image.open(HERE + '/../../previews/rectangle-ideas/16-jelly.png').convert('RGB'), float); R = []
    for x, y, x2, y2 in ((140, 90, 440, 630), (485, 90, 955, 635), (95, 790, 540, 1355), (565, 790, 985, 1355)):
        c = p[y:y2, x:x2]; sat = c.max(-1) - c.min(-1); ok = N.binary_erosion(sat > 110, iterations=9); q = c[ok]; l = q @ [.3, .59, .11]; o = np.argsort(l); q = q[o]; k = np.linspace(.03, .97, 12); n = len(q)
        r = np.array([q[max(0, int((v - .02) * n)):int((v + .02) * n) + 1].mean(0) for v in k]); R.append(N.gaussian_filter1d(r, .8, axis=0, mode='nearest'))
    return R
KNOT = np.array([0, .25, .5, .8, 1.])   # the three tones of the jelly are .25 .5 .8: flat, and exactly colours that the canvas can show, so a rectangle in them cannot be seen
RAMPS = [np.rint(np.stack([r[i] for i in (0, 3, 6, 9, 11)]) / 17) * 17 for r in ramps()]; TINT = [np.array(c, float) for c in ((255, 150, 150), (255, 178, 92), (222, 140, 226), (196, 232, 92))]
def ramp(k, t): r = RAMPS[k]; return np.stack([np.interp(t, KNOT, r[:, j]) for j in range(3)], -1)
def colour(k, a, t, g):
    b = CREAM + (TINT[k] - CREAM) * g[..., None]; return b + (ramp(k, t) - b) * a[..., None]
st = lambda x, lo, hi: (lambda q: q * q * (3 - 2 * q))(np.clip((x - lo) / (hi - lo), 0, 1))
def tones(v, sd, v0=None):
    """The light: v: height in the digit 0..1 from the top, v0: the same without the slosh, sd: depth in points. Darker above, a bright pool below, a little inside the edge."""
    return .25 + .25 * st(v if v0 is None else v0, .24, .42) + .3 * st(v, .66, .80) * st(sd, 5, 11)
def bubbles(sd, seed):
    "A few round bubbles well inside the jelly: (x, y, half width, darker step, lighter step)"
    r = np.random.default_rng(seed + 40); ys, xs = np.where(sd > 12); had = []
    for R in (4, 4, 3, 4, 3):
        for _ in range(400):
            i = r.integers(len(ys)); x, y = xs[i] / S, ys[i] / S; v = (y - FLOOR + TALL) / TALL
            if .16 < v < .93 and all((x - q[0]) ** 2 + (y - q[1]) ** 2 > 38 ** 2 for q in had): break
        else: continue
        had.append((x, y, R) + ((0, .5) if v < .34 else (.25, .8) if v < .72 else (.5, 1)))
    return had
def with_bubbles(d, t):
    "the still picture's own, smooth ones"
    Y, X = (np.mgrid[:CH * S, :CW * S] + .5) / S; t = np.kron(t, np.ones((S, S)))
    for x, y, R, lo, hi in d['bub']: x, y = np.floor(x) + .5, np.floor(y) + .5; e = lambda x, y, q: np.clip((q - np.hypot(X - x, Y - y)) * S + .5, 0, 1); k = e(x, y, R + .4); t = t + (lo - t) * k; k = e(x - .5, y - .5, R * .45); t = t + (hi - t) * k
    return t.reshape(CH, S, CW, S).mean((1, 3))
def cut():
    p = np.asarray(Image.open(HERE + '/art/ten.png').convert('RGB'), float); h, w = p.shape[:2]; lab, n = N.label(N.binary_opening(p[..., 1] < 140, iterations=3)); box = [b for b in N.find_objects(lab)]
    big = [i for i in range(n) if (lab[box[i]] == i + 1).sum() > 20000]; assert len(big) == 10, len(big); big.sort(key=lambda i: (box[i][0].start > h / 2, box[i][1].start)); D = []
    for i in big:
        y, x = box[i]; P = 12; y, x = slice(max(0, y.start - P), y.stop + P), slice(max(0, x.start - P), x.stop + P); m = lab[y, x] == i + 1; c = p[y, x]
        l = c @ [.45, .25, .3]; inn = N.binary_erosion(m, iterations=4); near = N.distance_transform_edt(~inn, return_distances=False, return_indices=True); l = l[tuple(near)]       # no white from the edge
        yy = np.where(m.any(1))[0]; xx = np.where(m.any(0))[0]; z = (yy[-1] - yy[0] + 1) / (TALL * S); cx, by = (xx[0] + xx[-1]) / 2, yy[-1] + 1
        Y, X = np.mgrid[:CH * S, :CW * S] + .5; at = [by + (Y - FLOOR * S) * z - .5, cx + (X - CW * S / 2) * z - .5]; sd = N.gaussian_filter(N.distance_transform_edt(m) - N.distance_transform_edt(~m), 2.5)
        sd = N.map_coordinates(sd, at, order=1, mode='nearest', cval=-99) / z / S; sd[(at[0] < 1) | (at[0] > m.shape[0] - 2) | (at[1] < 1) | (at[1] > m.shape[1] - 2)] = -99
        D.append(dict(sd=sd, bub=bubbles(sd, len(D))))
    return D
class Body:
    def __init__(s, d, f1=2.4, h=8):
        s.d = d; m = d['sd'] > 0; s.h = h; nx, ny = CW // h + 1, CH // h + 1; s.nx, s.ny = nx, ny; k = h * S
        fill = np.array([[m[j * k:(j + 1) * k, i * k:(i + 1) * k].mean() if m[j * k:(j + 1) * k, i * k:(i + 1) * k].size else 0 for i in range(nx)] for j in range(ny)])
        nn = (nx + 1) * (ny + 1); K = np.zeros((2 * nn, 2 * nn)); M = np.zeros(2 * nn); nu, E = .46, 1.; la, mu = E * nu / (1 + nu) / (1 - 2 * nu), E / 2 / (1 + nu)
        def B(x, y): q = np.array([[-(1 - y), (1 - y), y, -y], [-(1 - x), -x, x, (1 - x)]]); b = np.zeros((3, 8)); b[0, ::2] = q[0]; b[1, 1::2] = q[1]; b[2, ::2] = q[1]; b[2, 1::2] = q[0]; return b
        g = .5 - .5 / 3 ** .5; Dm = np.diag([2 * mu, 2 * mu, mu]); Dl = np.zeros((3, 3)); Dl[:2, :2] = la; Ke = sum(B(x, y).T @ Dm @ B(x, y) for x in (g, 1 - g) for y in (g, 1 - g)) / 4 + B(.5, .5).T @ Dl @ B(.5, .5)
        for j in range(ny):
            for i in range(nx):
                if fill[j, i] < .06: continue
                n = np.array([j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i]); v = np.stack([2 * n, 2 * n + 1], 1).ravel(); K[np.ix_(v, v)] += Ke * fill[j, i]; M[v] += fill[j, i] / 4
        s.P = np.stack(np.meshgrid(np.arange(nx + 1) * h, np.arange(ny + 1) * h), -1).reshape(-1, 2).astype(float); used = M > 1e-9; fix = np.repeat(s.P[:, 1] > FLOOR - 13, 2); fr = np.where(used & ~fix)[0]
        w2, V = L.eigh(K[np.ix_(fr, fr)], np.diag(M[fr]), subset_by_index=[0, 7]); s.V = np.zeros((2 * nn, 8)); s.V[fr] = V; s.M = M; r = np.sqrt(w2 / w2[0]); s.f = f1 * r ** .3; s.tau = .5 / r ** .25; s.used = used.reshape(-1, 2)[:, 0]
        q = s.used.reshape(ny + 1, nx + 1); s.near = N.distance_transform_edt(~q, return_distances=False, return_indices=True)
        fx = m * 1.; c = np.where(m.any(0))[0]; s.cx, s.w = (c[0] + c[-1]) / 2 / S, (c[-1] - c[0]) / S; s.deep = np.clip(d['sd'] / 22, 0, 1) ** .8
    def kick(s, v): "v(x, y) -> speed (2): how much every mode gets"; u = np.array([v(*p) for p in s.P]).ravel(); return s.V.T @ (s.M * u)
    def field(s, q, sec):
        a = q * np.sin(2 * np.pi * s.f * sec) * np.exp(-sec / s.tau) / (s.f / s.f[0]); u = (s.V @ a).reshape(s.ny + 1, s.nx + 1, 2); u = u[tuple(s.near)]
        Y, X = (np.mgrid[:CH * S, :CW * S] + .5) / S / s.h; return [N.gaussian_filter(N.map_coordinates(u[..., j], [Y, X], order=1, mode='nearest'), s.h * S * .45) for j in (0, 1)]
    def spots(s, u=None):
        "where the bubbles are, whole points"
        return [(int(x + (0 if u is None else u[0][int(y * S), int(x * S)])), int(y + (0 if u is None else u[1][int(y * S), int(x * S)]))) for x, y, *_ in s.d['bub']]
    def picture(s, u=None, slosh=(0, 0), light=True):
        """u: field in points, slosh: (tilt, swell) of the light in points"""
        d = s.d; Y, X = np.mgrid[:CH * S, :CW * S].astype(float); ux, uy = (0, 0) if u is None else u
        if u is None: sx, sy = X, Y
        else:
            sx, sy = X, Y; 
            for _ in range(4): sx, sy = X - S * N.map_coordinates(ux, [sy, sx], order=1, mode='nearest'), Y - S * N.map_coordinates(uy, [sy, sx], order=1, mode='nearest')
        g = lambda f, yy=sy, xx=sx: f if u is None else N.map_coordinates(f, [yy, xx], order=1, mode='nearest')
        sd = g(d['sd']); k = g(s.deep); r = (sx / S - s.cx) / (s.w / 2); ly = sy + S * k * (slosh[0] * r + slosh[1] * (1 - 1.6 * r * r))
        t = tones((ly / S - FLOOR + TALL) / TALL, sd, (Y / S - FLOOR + TALL) / TALL)
        a = np.clip(sd * S + .5, 0, 1); m = N.shift(a, (6 * S, -1.5 * S), order=0); g = N.gaussian_filter(m, 6.5 * S) * 1.15
        e = np.minimum(np.minimum((np.arange(CW * S) + .5) / S, CW - (np.arange(CW * S) + .5) / S)[None] / 14, np.minimum(CH - (np.arange(CH * S) + .5) / S, 99)[:, None] / 12); g = np.clip(g, 0, 1) * np.clip(e, 0, 1) * .8
        z = lambda f: f.reshape(CH, S, CW, S).mean((1, 3)); A = z(a); return A, z(t * a) / np.maximum(A, 1e-3), z(g)
