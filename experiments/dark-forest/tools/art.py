"""Everything that moves in Dark Forest, drawn once in the middle of a cell and moved to its place by the face. A cell is 176 x 206 points. Needs build/scene.npz (scene.py)."""
import numpy as np; from PIL import Image, ImageDraw; from scipy.ndimage import gaussian_filter as G, distance_transform_edt as edt, map_coordinates, maximum_filter; from functools import lru_cache
from paper import mask, CW, CH
Z = np.load('build/scene.npz'); LIT, NEAR, LV, NIGHT, BEAST, TONES = (Z[k] for k in ('lit', 'near', 'level', 'night', 'beast', 'tones')); Y, X = np.mgrid[:CH, :CW] + .5; V = lambda *a: np.array(a, float); INK = np.array([10, 7, 20.]); CX, CY = 88, 100
ease = lambda u: (lambda c: c * c * (3 - 2 * c))(np.clip(u, 0, 1)); over = lambda p, a, c: p * (1 - a[..., None]) + np.array(c) / 255 * a[..., None]; flat = lambda c: np.zeros((CH, CW, 3)) + np.array(c) / 255
GREY = flat((17, 17, 51)); tone = lambda lv: TONES[np.clip(np.rint(lv), 0, 5).astype(int)] / 255
@lru_cache(None)
def dist(c): z = np.asarray(Image.fromarray((mask(c) * 255).astype('uint8')).resize((CW * 4, CH * 4), Image.BICUBIC)) > 127; q = np.where(z, edt(z) - .5, .5 - edt(~z)); return G(q, 1.5).reshape(CH, 4, CW, 4).mean((1, 3)) / 4 # points inside the edge of the digit
class Ink:
    def __init__(s, k=6): s.k = k; s.i = Image.new('L', (CW * k, CH * k)); s.d = ImageDraw.Draw(s.i)
    def poly(s, p, f=255): s.d.polygon([(float(x) * s.k, float(y) * s.k) for x, y in p], fill=f)
    def dot(s, p, r): x, y = p; s.d.ellipse([(x - r) * s.k, (y - r) * s.k, (x + r) * s.k, (y + r) * s.k], fill=255)
    def limb(s, P, R):
        for a, b, ra, rb in zip(P, P[1:], R, R[1:]): d = b - a; n = V(-d[1], d[0]) / max(1e-6, np.hypot(*d)); s.poly([a + n * ra, b + n * rb, b - n * rb, a - n * ra]); s.dot(b, rb)
        s.dot(P[0], R[0])
    def get(s): return np.asarray(s.i.resize((CW, CH), Image.BOX)) / 255.
def curve(P, n=8):
    P = np.array(P, float); E = np.concatenate([[2 * P[0] - P[1]], P, [2 * P[-1] - P[-2]]]); o = []; t = (np.arange(n) / n)[:, None]
    for i in range(1, len(E) - 2): a, b, c, d = E[i - 1:i + 3]; o.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.concatenate(o + [P[-1:]])
# ---- of a place
def warp(i, dx): return tone(map_coordinates(LV[i], [Y - .5, X - .5 + dx], order=1, mode='nearest'))
def mist(i, n=64): a = 9 * np.clip((Y - 112) / 45, 0, 1); f = Y / 26; return [warp(i, a * (np.sin(2 * np.pi * k / n + f) - np.sin(f))) for k in range(1, n)]
SWAY = [(117, 125, 20), (119, 150, 20), (54, 100, 18), (55, 95, 18)] # a pale tree of every place: x, where it stands still, half width
def sway(i, n=44): x, y, w = SWAY[i]; a = np.clip((y - Y) / 60, 0, 1.3) ** 1.5 * np.clip(1.6 - np.abs(X - x) / w, 0, 1); return [warp(i, 3.4 * a * np.sin(4 * np.pi * k / n) * np.sin(np.pi * k / n)) for k in range(1, n)]
def fade(i, u): return tone(G(LV[i], .8) - u) * (1 if u < 2.2 else .0) if u >= 2.2 else tone(G(LV[i], .8) - u)
def sprite(pic, sc, x, top, foot):
    h, w = int(pic.shape[0] * sc), int(pic.shape[1] * sc); s = np.asarray(Image.fromarray((pic * 255).astype('uint8')).resize((w, h), Image.LANCZOS)) / 255.; q = np.zeros((CH + 600, CW + 600)); a, b = int(round(top)) + 300, int(round(x - w / 2)) + 300; q[a:a + h, b:b + w] = s; return q[300:300 + CH, 300:300 + CW] * np.clip(foot - Y, 0, 1)
def walk(i, n=84): # the horned one passes behind the trees of the lower row, its legs in the fog, a breath of light on its back
    o = []
    for k in range(1, n):
        m = (sprite(BEAST, .95, -45 + 445 * k / n - 176 * (i % 2), 34 + 2.2 * np.sin(k * .42), 128 + 4 * np.sin(X / 9 + 1) + 2.5 * np.sin(X / 4.3)) > .5) * 1.; up = np.zeros_like(m); up[2:] = m[:-2]; o.append(over(over(NIGHT[i], m, (0, 0, 0)), ((m > 0) & (up == 0) & (Y < 105)) * 1., (85, 68, 153)))
    return o
# ---- eyes, in the middle (CX, CY)
def eyes(size, col, n, path=None):
    c, rim, gl = {'y': ((255, 221, 51), (204, 119, 0), (34, 17, 17)), 'r': ((255, 68, 34), (153, 0, 17), (34, 0, 17))}[col]; o = []; bp = int(n * .62)
    for k in range(n):
        op = min(ease((k + 1) / 7), ease((n - k) / 9)) * (1 - .45 * ease((k - n * .74) / 5)); op *= {0: 0, 1: .25, 2: .7}.get(abs(k - bp), 1); u = k / n
        look = -ease((u - .2) / .06) + 2 * ease((u - .38) / .07) - ease((u - .55) / .06); p = V(CX, CY) + (path(k, n) if path else 0) + V(look * size * .10, 0); I, R, GL = Ink(), Ink(), np.zeros((CH, CW)); w, h = size / 2, size * .30 * op
        for s in (-1, 1):
            e = p + V(s * size * .78, 0); t = np.linspace(0, 1, 15)
            for ink, g in ((R, .9), (I, 0)):
                W_, H_ = w + g, h + g * min(1, op * 3); f = lambda q, v: (e[0] + s * (-W_ + 2 * W_ * q), e[1] + .27 * size * (.5 - q) + H_ * np.sin(np.pi * q) ** .8 * v); ink.poly([f(q, -.45 - .25 * q) for q in t] + [f(q, 1.05 - .3 * q) for q in t[::-1]])
            if size > 11 and op > .3: x = e[0] + look * size * .17; I.poly([(x, e[1] - h * 1.1), (x + size * .07, e[1]), (x, e[1] + h * 1.1), (x - size * .07, e[1])], 0)
            GL = np.maximum(GL, ((X - e[0]) / (w * 1.3 + 1)) ** 2 + ((Y - e[1]) / (size * .46 * max(op, .01) + 1)) ** 2 < 1)
        o.append(over(over(over(GREY, GL * (op > .2) * 1., gl), R.get() * (op > .04), rim), I.get(), c))
    return o
def out_of(d): return lambda k, n: V(*d) * 22 * (1 - ease(k / 9) * (1 - ease((k - n + 7) / 6)))
EYES = dict(y15=(15, 'y', 46), y11=(11, 'y', 38), y8=(8, 'y', 34), r14=(14, 'r', 44), r9=(9, 'r', 36), stare=(6, 'r', 13), pd=(11, 'y', 38, (0, -1)), pu=(11, 'y', 38, (0, 1)), pr=(11, 'r', 38, (-1, 0)), pl=(11, 'r', 38, (1, 0)))
def eye_movie(n): a = EYES[n]; return eyes(*a[:3], out_of(a[3]) if len(a) > 3 else None)
# ---- claws: only the fingers, the hand stays in the black behind the edge. The edge goes through (CX, CY)
DIRS = dict(d=(0, 1), u=(0, -1), r=(1, 0), l=(-1, 0), q=(.72, .69)); SPREAD = 7.7
def claw(name, n=72):
    f = V(*DIRS[name]); f = f / np.hypot(*f); s = V(-f[1], f[0]) * (-1 if name in 'rq' else 1); s = -s if name == 'd' else s; E = V(CX, CY); P = lambda a, b: E + f * a + s * b; along = (X - CX) * f[0] + (Y - CY) * f[1]; o = []
    for k in range(1, n):
        arm = ease(k / 20) * (1 - ease((k - n + 19) / 18)); I = Ink(); back = -36 + 26 * arm
        for j in range(4):
            out = ease((k - 15 - 3 * j) / 11) * (1 - ease((k - (n - 24) - 2 * (3 - j)) / 12)); ln = (.84, 1.05, 1., .80)[j]; b0 = (j - 1.5) * SPREAD; tap = max(np.exp(-((k - t - (3 - j) * 1.6) / 1.3) ** 2) for t in (36, 46)); lift = 3.2 * tap
            kn = V(back - 8, b0 * .85); k1 = V(back + 4 + 11 * ln * (.5 + .5 * out), b0 * (.95 + .1 * out) - 2 - lift); k2 = V(back + 6 + 20.5 * ln * (.4 + .6 * out), b0 * 1.10 - 2.2 - lift * 1.5); tip = V(back + 7 + 28 * ln * (.35 + .65 * out), b0 * 1.14 + .6 - lift * .4); cl = V(back + 7 + 36 * ln * (.32 + .68 * out), b0 * 1.13 + 4.2 + lift * .3)
            for a, b, ra, rb in ((kn, k1, 3.0, 2.3), (k1, k2, 3.0, 1.9), (k2, tip, 2.5, 1.9)): m = (a + b) / 2; c = curve([(*P(*a), ra), (*P(*m), min(ra, rb) * .9), (*P(*b), rb)], 6); I.limb(c[:, :2], c[:, 2])
            c = curve([(*P(*tip), 1.8), (*P(*((tip + cl) / 2 + V(1, -.6))), 1.2), (*P(*cl), .35)], 6); I.limb(c[:, :2], c[:, 2])
        m = I.get() * (along > -17); l = np.clip(m - map_coordinates(m, [Y - .5 - 1.3, X - .5 - .9], order=1), 0, 1) * np.clip((along + 3) / 4, 0, 1); p = over(GREY, (m > .5) * 1., (0, 0, 0)); p = np.where((l > .30)[..., None], V(102, 85, 170) / 255, p); o.append(np.where((l > .58)[..., None], V(187, 170, 255) / 255, p))
    return o
def fingers(name): # where the fingers lie at their longest: (point, along) of the four
    f = V(*DIRS[name]); f = f / np.hypot(*f); s = V(-f[1], f[0]); return f, [[V(CX, CY) + f * a + s * (j - 1.5) * SPREAD * 1.12 for a in np.arange(-16, 29 if j in (1, 2) else 23)] for j in range(4)]
# ---- light along the edge of a digit
def runs(c, n=9):
    d = dist(c); s = np.full(d.shape, 1e9); band = np.abs(d) < 3; q = np.where(band, Y * 4 + np.abs(X - 96), 1e9); i = np.unravel_index(q.argmin(), q.shape); parts = []
    from scipy.ndimage import label; lab, m = label(band)
    for part in range(1, m + 1):
        b = lab == part; s = np.full(d.shape, 1e9); q = np.where(b, Y * 4 + np.abs(X - 96), 1e9); s[np.unravel_index(q.argmin(), q.shape)] = 0
        for _ in range(900):
            t = np.pad(s, 1, constant_values=1e9); m1 = np.minimum.reduce([t[1:-1, :-2], t[1:-1, 2:], t[:-2, 1:-1], t[2:, 1:-1]]) + 1; g = np.minimum.reduce([t[:-2, :-2], t[2:, 2:], t[:-2, 2:], t[2:, :-2]]) + 1.414; e = np.where(b, np.minimum(s, np.minimum(m1, g)), 1e9)
            if (e == s).all(): break
            s = e
        parts.append(np.where(s < 1e8, s / max(s[s < 1e8].max(), 1), -1e9))
    s = np.maximum.reduce(parts); wide = (d < 3.6) & (d > -4); s = np.where(wide, maximum_filter(s, 7), -1e9); o = []
    for k in range(n):
        v = (k + 1) / (n - 2) * 1.05 - s; p = GREY.copy()
        for a, b, c_ in ((.36, .52, (85, 68, 170)), (.18, .36, (170, 153, 238)), (0, .18, (255, 255, 255))): p[(v > a) & (v <= b) & wide] = np.array(c_) / 255
        o.append(p)
    return o
# ---- bolts
def jag(path, seed, w0=3.0, arms=5):
    r = np.random.default_rng(seed); I = Ink()
    def go(P, w, lvl):
        P = [V(*p) for p in P]
        for _ in range(3 if lvl else 2): P = [q for a, b in zip(P, P[1:]) for q in (a, (a + b) / 2 + V(-(b - a)[1], (b - a)[0]) * r.uniform(-.17, .17))] + [P[-1]]
        I.limb(P, [w * (1 - .7 * i / len(P)) for i in range(len(P))])
        if lvl:
            for i in np.linspace(3, len(P) - 4, arms).astype(int): d = P[i + 1] - P[i]; a = np.arctan2(d[1], d[0]) + r.choice([-1, 1]) * r.uniform(.5, .9); L = r.uniform(16, 28); go([P[i], P[i] + V(np.cos(a), np.sin(a)) * L * .5, P[i] + V(np.cos(a + .2), np.sin(a + .2)) * L], w * .42, 0)
    go(path, w0, 1); return I.get()
def approved(): from cellsrc import cell; p = np.asarray(cell(1, 1)); l = p @ np.array([.3, .59, .11]); return np.clip((l - G(l, 6) - .05) / .10, 0, 1) * (l > .84) * (Y < 168) * (X < 118) * ((Y < 155) | (l - G(l, 5) > .12)) * (dist('0') > -1)
def bolts(): a = approved(); b = jag([(92, 3), (80, 48), (98, 92), (84, 134), (94, 172)], 4); c = jag([(140, 3), (118, 46), (100, 88), (70, 128), (52, 168)], 9); return dict(b0=a, b1=a[:, ::-1], b2=b, b3=c, b4=c[:, ::-1])
# ---- figures
def tall():
    I = Ink(4); P = lambda u, v: (88 + u * 190, 196 - v * 190); L = lambda p: I.limb(*(lambda c: (c[:, :2], c[:, 2] * 190))(curve([(*P(u, v), r) for u, v, r in p])))
    L([(0, .965, .030), (.003, .925, .026)]); L([(0, .93, .013), (0, .86, .016)]); L([(0, .83, .046), (0, .70, .042), (0, .50, .036)]); L([(-.06, .83, .022), (0, .855, .024), (.06, .83, .022)])
    for s in (-1, 1):
        L([(s * .072, .82, .020), (s * .10, .64, .014), (s * .088, .46, .012), (s * .10, .36, .010)]); L([(s * .02, .52, .028), (s * .03, .26, .019), (s * .026, 0, .016)])
        for a in (-.02, 0, .02): L([(s * .10, .37, .008), (s * .10 + a, .31, .006), (s * .094 + a * 1.3, .25, .002)])
    return I.get()[:, 60:116]
TALL = tall(); FIG = dict(beast_far=(BEAST, .64, 72), beast_near=(BEAST, 1.02, 116), tall_far=(TALL, .50, 88), tall_near=(TALL, .76, 136)) # picture, size, height down to the fog
def figure(name):
    """a flat shape with its head at y 30, in front of fog: its foot goes in two steps into the colour of the fog"""
    pic, sc, h = FIG[name]; w = 30 + h + 3.5 * np.sin(X / 7) + 2 * np.sin(X / 3.1); q = (sprite(pic, sc, CX, 30, w) > .5) * 1.; c, f, back = ((68, 51, 119), (187, 170, 238), (204, 187, 255)) if 'far' in name else ((0, 0, 17), (102, 85, 170), (119, 102, 187)); p = over(flat(back), q, c); m = lambda t: np.array(c) * (1 - t) + np.array(f) * t
    for a, t in ((11, .35), (5, .7)): p = np.where((q > 0)[..., None] & (Y > w - a)[..., None], m(t) / 255, p)
    return flat(back), [p] * 3, q
def head(name): pic, sc, h = FIG[name]; return 30 + (27 if 'beast' in name else 8) * sc # y of its eyes
# ---- the whole scene as still pictures, trees in front included
def still(p, i): n = NEAR[i][..., None]; return p * 255 * (1 - n) + INK * n
WEAK = LIT * np.array([.50, .44, .62])
def board(f):
    o = np.zeros((462, 352, 3)); [o.__setitem__(np.s_[(i // 2) * 256:(i // 2) * 256 + CH, (i % 2) * 176:(i % 2) * 176 + CW], still(f(i), i)) for i in range(4)]; return o
def farlight(i, u): g = np.exp(-((X + 176 * (i % 2) - 190) / 120) ** 2 - ((Y - 30) / 62) ** 2) * (i < 2) * u; return NIGHT[i] * (1 - g[..., None]) + WEAK[i] * g[..., None]
SMOOTH = [G(NIGHT[i], (2, 2, 0)) for i in range(4)]; mix = lambda u: lambda i: (NIGHT[i] if u < .15 else SMOOTH[i]) * (1 - u) + WEAK[i] * u
STILLS = dict(night=lambda i: NIGHT[i], lit=lambda i: LIT[i], weak=lambda i: WEAK[i], glow1=mix(.58), glow2=mix(.30), glow3=mix(.13), far1=lambda i: farlight(i, .62), far2=lambda i: farlight(i, .34))
# ---- the card: black, with a violet line round the digit
LINE, SEE = np.array([196, 176, 255.]), .74
def card(c): d = dist(c); out = np.clip(.5 - d, 0, 1); rim = np.clip(d + .5, 0, 1) * np.clip(2.5 - d, 0, 1) * SEE; a = out + rim; return np.dstack([LINE * np.where(a > 0, rim / np.maximum(a, 1e-6), 0)[..., None], a * 255])
