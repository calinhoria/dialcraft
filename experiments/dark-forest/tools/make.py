"""make.py -> ../../previews/rectangle-ideas/21-dark-forest.gif, build/stills.png, build/close.png. Every event is a small movie of its own that starts and ends on the bare picture; PLAY says when it is shown."""
import sys, os, subprocess, time; import numpy as np; from PIL import Image, ImageDraw, ImageFont; from scipy.ndimage import gaussian_filter as G, distance_transform_edt as edt, map_coordinates
from paper import mask, FONTS, XS, YS; import rects; CW, CH = 176, 206; t0 = time.time(); Z = np.load('build/scene.npz'); LIT, NEAR, LV, NIGHT, BEAST, TONES = (Z[k] for k in ('lit', 'near', 'level', 'night', 'beast', 'tones'))
Y, X = np.mgrid[:CH, :CW] + .5; V = lambda *a: np.array(a, float); ease = lambda u: (lambda c: c * c * (3 - 2 * c))(np.clip(u, 0, 1)); tone = lambda lv: TONES[np.clip(np.rint(lv), 0, 5).astype(int)] / 255
WEAK = LIT * np.array([.50, .44, .62]); over = lambda p, a, c: p * (1 - a[..., None]) + np.array(c) / 255 * a[..., None]; c8 = lambda a: np.asarray(a) / 255
class Ink:
    def __init__(s, k=4): s.k = k; s.i = Image.new('L', (CW * k, CH * k)); s.d = ImageDraw.Draw(s.i)
    def poly(s, p, f=255): s.d.polygon([(float(x) * s.k, float(y) * s.k) for x, y in p], fill=f)
    def dot(s, p, r, f=255): x, y = p; s.d.ellipse([(x - r) * s.k, (y - r) * s.k, (x + r) * s.k, (y + r) * s.k], fill=f)
    def limb(s, P, R):
        for a, b, ra, rb in zip(P, P[1:], R, R[1:]): d = b - a; n = V(-d[1], d[0]) / max(1e-6, np.hypot(*d)); s.poly([a + n * ra, b + n * rb, b - n * rb, a - n * ra]); s.dot(b, rb)
        s.dot(P[0], R[0])
    def get(s): return np.asarray(s.i.resize((CW, CH), Image.BOX)) / 255.
def curve(P, n=8):
    P = np.array(P, float); E = np.concatenate([[2 * P[0] - P[1]], P, [2 * P[-1] - P[-2]]]); o = []; t = (np.arange(n) / n)[:, None]
    for i in range(1, len(E) - 2): a, b, c, d = E[i - 1:i + 3]; o.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.concatenate(o + [P[-1:]])
# ---- common to all digits: one movie a place, drawn in the tones of the night
def warp(i, dx): return tone(map_coordinates(LV[i], [Y - .5, X - .5 + dx], order=1, mode='nearest'))
def mist(i, n=64): a = 9 * np.clip((Y - 112) / 45, 0, 1); f = Y / 26; return [warp(i, a * (np.sin(2 * np.pi * k / n + f) - np.sin(f))) for k in range(1, n)]
SWAY = [(117, 125, 20), (119, 150, 20), (54, 100, 18), (55, 95, 18)] # a pale tree of every place: x, where it stands still, half width
def sway(i, n=44): x, y, w = SWAY[i]; a = np.clip((y - Y) / 60, 0, 1.3) ** 1.5 * np.clip(1.6 - np.abs(X - x) / w, 0, 1); return [warp(i, 3.4 * a * np.sin(4 * np.pi * k / n) * np.sin(np.pi * k / n)) for k in range(1, n)]
RAMP = np.concatenate([TONES, [(68, 51, 119), (85, 68, 136), (102, 85, 170), (119, 102, 187)]]); up = lambda i, u: RAMP[np.clip(np.rint(G(LV[i], 1.3 * np.max(u)) + u), 0, 9).astype(int)] / 255 # the same night, some steps lighter
def flicker(i, n=6): g = np.exp(-((X - (60 if i % 2 else 130)) / 75) ** 2 - ((Y - 40) / 70) ** 2); return [up(i, u * g) for u in (4.5, 2, .8, 3.5, 1.5, .6)]
def glow(i): return [up(i, u) for u in (4, 3, 2, 1, .6, .3)]
def walk(i, n=84): # the horned one passes behind the trees, its legs in the fog
    o = []
    for k in range(1, n): x = -45 + 445 * k / n - 176 * (i % 2); o.append(over(NIGHT[i], (sprite(.95, x, 34 + 2.2 * np.sin(k * .42), 128 + 4 * np.sin(X / 9 + 1) + 2.5 * np.sin(X / 4.3)) > .5) * 1., (0, 0, 17)))
    return o
def sprite(sc, x, top, foot, pic=None):
    pic = BEAST if pic is None else pic; h, w = int(pic.shape[0] * sc), int(pic.shape[1] * sc); s = np.asarray(Image.fromarray((pic * 255).astype('uint8')).resize((w, h), Image.LANCZOS)) / 255.; q = np.zeros((CH + 600, CW + 600)); a, b = int(round(top)) + 300, int(round(x - w / 2)) + 300; q[a:a + h, b:b + w] = s; return q[300:300 + CH, 300:300 + CW] * np.clip(foot - Y, 0, 1)
# ---- of the digit
def eyes(at, size, col, n, path=None, seed=1):
    """a pair: opens, looks left and right, blinks, narrows, is gone. size: width of one eye"""
    c, rim, gl = {'y': ((255, 221, 51), (204, 119, 0), (34, 17, 17)), 'r': ((255, 68, 34), (153, 0, 17), (34, 0, 17))}[col]; o = []; bp = int(n * .62)
    for k in range(n):
        op = min(ease((k + 1) / 7), ease((n - k) / 9)) * (1 - .45 * ease((k - n * .74) / 5)); d = abs(k - bp); op *= {0: 0, 1: .25, 2: .7}.get(d, 1); u = k / n
        look = -ease((u - .2) / .06) + 2 * ease((u - .38) / .07) - ease((u - .55) / .06); p = V(*at) + (path(k) if path else 0) + V(look * size * .10, 0); I, R, GL = Ink(6), Ink(6), np.zeros((CH, CW)); w, h = size / 2, size * .30 * op
        for s in (-1, 1):
            e = p + V(s * size * .78, 0); t = np.linspace(0, 1, 15)
            for ink, g in ((R, .9), (I, 0)): # slanted leaf: low at the nose, pointed outside
                W_, H_ = w + g, h + g * min(1, op * 3); top = [(e[0] + s * (-W_ + 2 * W_ * q), e[1] + .30 * size * (.5 - q) * .9 - H_ * np.sin(np.pi * q) ** .8 * (.45 + .25 * q)) for q in t]; low = [(e[0] + s * (-W_ + 2 * W_ * q), e[1] + .30 * size * (.5 - q) * .9 + H_ * np.sin(np.pi * q) ** .8 * (1.05 - .3 * q)) for q in t[::-1]]; ink.poly(top + low)
            if size > 11 and op > .3: x = e[0] + look * size * .17; I.poly([(x, e[1] - h * 1.1), (x + size * .07, e[1]), (x, e[1] + h * 1.1), (x - size * .07, e[1])], 0)
            GL = np.maximum(GL, ((X - e[0]) / (w * 1.3 + 1)) ** 2 + ((Y - e[1]) / (size * .46 * max(op, .01) + 1)) ** 2 < 1)
        o.append((GL * (op > .2), gl, R.get() * (op > .04), rim, I.get(), c))
    return lambda plate: [over(over(over(plate, a * 1., ac), b, bc), d, dc) for a, ac, b, bc, d, dc in o]
def hand(E, ang, n=72, spread=6.6, size=1., flip=1):
    """a bony hand from inside: E a point of the digit's edge, ang where the fingers point. -> (black, light)"""
    o = []; f = V(np.cos(ang), np.sin(ang)); s = V(-f[1], f[0]) * flip; P = lambda a, b: V(*E) + (f * a + s * b) * size
    for k in range(1, n):
        arm = ease(k / 20) * (1 - ease((k - n + 19) / 18)); I = Ink(6); back = -34 + 24 * arm; L = lambda p: I.limb(*(lambda c: (c[:, :2], c[:, 2] * size))(curve([(*P(a, b), r) for a, b, r in p], 7)))
        L([(back - 52, 15, 5.5), (back - 24, 9, 4.6), (back - 9, 3, 5.5), (back - 1, 0, 7.5)]) # forearm, wrist, back of the hand
        for j in range(4):
            d = k - 15 - 3 * j; out = ease(d / 11) * (1 - ease((k - (n - 24) - 2 * (3 - j)) / 12)); ln = (.86, 1.05, 1., .80)[j]; b0 = (j - 1.5) * spread
            tap = 0
            for t in (36, 46): tap = max(tap, np.exp(-((k - t - (3 - j) * 1.6) / 1.3) ** 2))
            r = back + 4 + 22 * ln * out; lift = 3.2 * tap; kn = V(back + 2, b0 * .75); k1 = V(back + 3 + 11 * ln * (.5 + .5 * out), b0 * (.95 + .1 * out) - 2.2 - lift); k2 = V(back + 5 + 20.5 * ln * (.4 + .6 * out), b0 * 1.12 - 2.4 - lift * 1.5); tip = V(back + 6 + 28 * ln * (.35 + .65 * out), b0 * 1.16 + .6 - lift * .4); cl = V(back + 6 + 35.5 * ln * (.32 + .68 * out), b0 * 1.15 + 4.2 + lift * .3)
            for a, b, ra, rb in ((kn, k1, 2.9, 2.0), (k1, k2, 2.7, 1.6), (k2, tip, 2.3, 1.7)): m = (a + b) / 2; L([(*a, ra), (*m, min(ra, rb) * .86), (*b, rb)])
            L([(*tip, 1.7), (*((tip + cl) / 2 + V(1, -.6)), 1.1), (*cl, .3)])
        m = I.get(); sh = map_coordinates(m, [Y - .5 + 1.15, X - .5 + .5], order=1); light = np.clip(m - np.minimum(m, sh) , 0, 1) if False else np.clip(m - map_coordinates(m, [Y - .5 - 1.25, X - .5 - .45], order=1), 0, 1); o.append((m, light, arm))
    return o
def dist(c): z = np.asarray(Image.fromarray((mask(c) * 255).astype('uint8')).resize((CW * 4, CH * 4), Image.BICUBIC)) > 127; q = edt(z) - edt(~z); return q.reshape(CH, 4, CW, 4).mean((1, 3)) / 4 # inside positive
def claw(c, **a):
    along = (X - a['E'][0]) * np.cos(a['ang']) + (Y - a['E'][1]) * np.sin(a['ang']); side = (along > -5) | (dist(c) < -.7); near_ = np.clip((along + 7) / 6, 0, 1); inside = side; o = hand(**a)
    def draw(plate):
        r = []
        for m, l, arm in o: keep = np.where(inside | side, 1, 0); g = np.exp(-np.hypot(X - a['E'][0], Y - a['E'][1]) ** 2 / 2 / 24 ** 2); p = over(plate, m * keep, (0, 0, 0)); q = l * keep * near_; p = np.where((q > .28)[..., None], c8((68, 68, 119)), p); r.append(np.where((q > .52)[..., None], c8((119, 119, 187)), p))
        return r
    return draw
def outline(c, start, n=9):
    """light that runs both ways along the edge from start, under the see-through line of the picture above"""
    d = dist(c); z = d > 0; s = np.full(d.shape, 1e9); band = np.abs(d) < 3; q = np.hypot(X - start[0], Y - start[1]) + 1e6 * ~band; i = np.unravel_index(q.argmin(), q.shape); s[i] = 0
    for _ in range(900): # way along the band
        t = np.pad(s, 1, constant_values=1e9); m = np.minimum.reduce([t[1:-1, :-2], t[1:-1, 2:], t[:-2, 1:-1], t[2:, 1:-1]]) + 1; g = np.minimum.reduce([t[:-2, :-2], t[2:, 2:], t[:-2, 2:], t[2:, :-2]]) + 1.414; e = np.where(band, np.minimum(s, np.minimum(m, g)), 1e9)
        if (e == s).all(): break
        s = e
    s = np.where(s < 1e8, s, -1e9); top = s.max(); wide = (d < 2.4) & (d > -4); from scipy.ndimage import maximum_filter; s = np.where(wide, maximum_filter(s, 5), -1e9); o = []
    for k in range(n): h = (k + 1) / (n - 2) * (top + 20); v = h - s; o.append([((v > a) & (v <= b) & wide) for a, b in ((0, 45), (45, 90), (90, 130))])
    def draw(plate):
        r = []
        for a, b, e in o: p = plate.copy(); p[e], p[b], p[a] = c8((85, 68, 170)), c8((170, 153, 238)), c8((255, 255, 255)); r.append(p)
        return r
    return draw
def jag(path, seed, w0=3.2, arms=5):
    r = np.random.default_rng(seed); I, H = Ink(6), Ink(6)
    def go(P, w, lvl):
        P = [V(*p) for p in P]
        for _ in range(3 if lvl else 2): P = [q for a, b in zip(P, P[1:]) for q in (a, (a + b) / 2 + V(-(b - a)[1], (b - a)[0]) * r.uniform(-.17, .17))] + [P[-1]]
        R = [w * (1 - .75 * i / len(P)) for i in range(len(P))]; I.limb(P, R); H.limb(P, [q + 2.2 for q in R])
        if lvl:
            for i in np.linspace(3, len(P) - 4, arms).astype(int): d = P[i + 1] - P[i]; a = np.arctan2(d[1], d[0]) + r.choice([-1, 1]) * r.uniform(.5, .9); L = r.uniform(16, 30); go([P[i], P[i] + V(np.cos(a), np.sin(a)) * L * .5, P[i] + V(np.cos(a + .2), np.sin(a + .2)) * L], w * .38, 0)
    go(path, w0, 1); return I.get(), np.clip(G(H.get(), 1), 0, 1)
def bolt9(): # the bolt of the approved picture, as it is
    from cellsrc import cell; p = np.asarray(cell(1, 1)); l = p @ np.array([.3, .59, .11]); m = np.clip((l - G(l, 6) - .05) / .10, 0, 1) * (l > .84) * (Y < 168) * (X < 118) * ((Y < 155) | (l - G(l, 5) > .12)) * (dist('0') > -1); return m, np.clip(G(m, 2.2) * 2.2, 0, 1)
def strike(i, b): m, h = b; return dict(dark=lambda p: [over(p, (m > .5) * 1., (238, 221, 255))], lit=lambda p: [over(p, m, (255, 255, 255))] * 3)
def figure(pic, sc, x, top, col, foot):
    w = foot + 3.5 * np.sin(X / 7) + 2 * np.sin(X / 3.1); q = sprite(sc, x, top, w, pic); return lambda p: [over(over(p, q * (Y > w - 9), np.array(col) * .5 + p[int(foot) - 2, int(x)] * 127), q * (Y <= w - 9), col)] * 3
def tall():
    I = Ink(4); P = lambda u, v: (88 + u * 190, 196 - v * 190); L = lambda p: I.limb(*(lambda c: (c[:, :2], c[:, 2] * 190))(curve([(*P(u, v), r) for u, v, r in p])))
    L([(0, .965, .030), (.003, .925, .026)]); L([(0, .93, .013), (0, .86, .016)]); L([(0, .83, .046), (0, .70, .042), (0, .50, .036)]); L([(-.06, .83, .022), (0, .855, .024), (.06, .83, .022)])
    for s in (-1, 1):
        L([(s * .072, .82, .020), (s * .10, .64, .014), (s * .088, .46, .012), (s * .10, .36, .010)]); L([(s * .02, .52, .028), (s * .03, .26, .019), (s * .026, 0, .016)])
        for a in (-.02, 0, .02): L([(s * .10, .37, .008), (s * .10 + a, .31, .006), (s * .094 + a * 1.3, .25, .002)])
    return I.get()[:, 60:116]
TALL = tall(); still = lambda v: lambda k: v; BOLT = {('1009', 1): bolt9(), ('2346', 2): jag([(104, 4), (84, 46), (52, 84), (40, 122), (58, 158)], 4)}
# name, place, first picture, movie, plate, layer above ('up': cut by digit and trees; 'over': lies on top of them), rectangles, least gain
C = {}; PLAY = {0: [], 1: []}; LEN = (246, 132); STATE = {0: [], 1: []}
def add(s, place, at, name, pics, plate='night', layer='up', calls=70, ming=60): P = dict(night=NIGHT, lit=LIT, weak=WEAK)[plate][place]; C.setdefault(name, dict(plate=P, pics=pics(P) if callable(pics) else pics, calls=calls, ming=ming)); PLAY[s].append((place, at, name, layer))
def thunder(s, at, who, where, bolt, order, far, close, run=5):
    """far flicker, bolt, first flash with the figure, the light runs from digit to digit, second flash nearer, after-glow"""
    t = TIMES[s]; b = strike(bolt, BOLT[(t, bolt)]); [add(s, i, at - 22, f'flicker{i}', flicker(i), calls=40, ming=300) for i in ((0, 1), (1,))[s]]; add(s, bolt, at, f'bolt{s}-dark', b['dark'], calls=95, ming=100); add(s, bolt, at + 1, f'bolt{s}-lit', b['lit'], 'lit', calls=90, ming=150)
    add(s, where, at + 1, f'{who}{s}-far', far, 'lit', calls=70, ming=150); STATE[s].append((at + 1, at + 4, 'lit')); [add(s, i, at + 4 + j * run, f'run{t[i]}-{j}', outline(t[i], p), calls=75, ming=60) for j, (i, p) in enumerate(order)]; u = at + 4 + len(order) * run + (13 if s == 0 else 7)
    STATE[s].append((u, u + 3, 'weak')); add(s, where, u, f'{who}{s}-close', close, 'weak', calls=90, ming=100); [add(s, i, u + 3, f'glow{i}', glow(i), calls=90, ming=250) for i in range(4)]; return u
TIMES = ('1009', '2346')
def script():
    for s, i, a in ((0, 2, 2), (0, 3, 2)): add(s, i, a, f'mist{i}', mist(i), calls=36)
    add(0, 0, 18, 'eyes1', eyes((113, 138), 15, 'y', 46)); add(0, 1, 6, 'sway1', sway(1), calls=30); add(0, 1, 56, 'eyes0', eyes((42, 108), 9, 'y', 34)); add(0, 3, 68, 'peek9', eyes((77, 95), 12, 'y', 36, lambda k: V(0, -20 + 20 * ease(k / 9) * (1 - ease((k - 29) / 6)))))
    add(0, 3, 104, 'claw9', claw('9', E=(81, 81), ang=np.pi / 2 + .12, size=1.05, spread=7.6), layer='over', calls=80, ming=40)
    u = thunder(0, 178, 'beast', 2, 1, [(1, (100, 6)), (3, (120, 8)), (2, (150, 60)), (0, (100, 196))], figure(BEAST, .64, 138, 60, (68, 51, 119), 132), figure(BEAST, 1.02, 122, 21, (0, 0, 17), 138)); add(0, 2, 202, 'stare', eyes((138, 77), 6, 'r', 13), calls=40); print('second flash', u)
    for i in (2, 3): add(1, i, 0, f'walk{i}', walk(i), calls=50)
    add(1, 1, 8, 'eyes3', eyes((124, 108), 14, 'r', 44)); add(1, 0, 22, 'claw2', claw('2', E=(92, 84), ang=.9, spread=8.2, size=1.12), layer='over', calls=80, ming=40)
    u = thunder(1, 98, 'tall', 3, 2, [(2, (104, 6))], figure(TALL, .50, 35, 62, (68, 51, 119), 150), figure(TALL, .76, 36, 46, (0, 0, 17), 182)); print('second flash', u)
def add_known(f):
    def g(s, place, at, name, pics, *a, **k):
        if name in C: PLAY[s].append((place, at, name, k.get('layer', 'up'))); return
        f(s, place, at, name, pics, *a, **k)
    return g
add = add_known(add); script(); R = rects.encode(C); print('movies', len(R), round(time.time() - t0), 's')
# ---- the watch: still picture, trees and digit under the canvas, canvas of every place, trees and digit above it
RIM, RA = np.array([190, 170, 255.]), float(os.environ.get('RIM', .42)); INK = (17, 12, 30)
def card(c): d = dist(c); out = np.clip(.5 - d, 0, 1); rim = np.clip(d + .5, 0, 1) * np.clip(2.3 - d, 0, 1) * RA; return out[..., None], rim[..., None]
CARD = {c: card(c) for c in '0123469'}
def date():
    im = Image.new('L', (1728, 2056)); d = ImageDraw.Draw(im); f = ImageFont.truetype(FONTS + 'Montserrat-Bold.ttf', 104); s = 'FRI 01'; w = sum(d.textlength(c, f) + 12 for c in s) - 12; x = 864 - w / 2
    for c in s: d.text((x, 267 * 4), c, 255, font=f, anchor='ls'); x += d.textlength(c, f) + 12
    return np.asarray(im.resize((432, 514), Image.LANCZOS))[..., None] / 255.
DATE = date(); ys, xs = np.mgrid[:514, :432]; e = np.hypot(np.maximum(0, 106 - np.minimum(xs, 431 - xs)), np.maximum(0, 106 - np.minimum(ys, 513 - ys))); SCREEN = np.clip(106.5 - e, 0, 1)[..., None]
def film(s):
    t = TIMES[s]; cv = [[np.zeros((CH, CW, 3)), np.zeros((CH, CW, 1))] for _ in range(4)]; busy = [-1] * 4; lay = ['up'] * 4; F, N = [], []; was = 'night'
    for k in range(LEN[s]):
        st = next((n for a, b, n in STATE[s] if a <= k < b), 'night'); o = np.zeros((514, 432, 3)); cnt = [0] * 4
        for i in range(4):
            col, al = cv[i]
            if st != was or k == busy[i]: al[:] = 0; lay[i] = 'up'; cnt[i] += st == was
            for p, at, n, l in PLAY[s]:
                if p == i and at <= k < at + len(R[n]):
                    if k == at: assert busy[i] <= k, (n, k); al[:] = 0; lay[i] = l; busy[i] = at + len(R[n])
                    for x, y, x2, y2, c in R[n][k - at]: al[y:y2, x:x2] = c is not None; col[y:y2, x:x2] = c or 0
                    cnt[i] += len(R[n][k - at])
            b = dict(night=NIGHT, lit=LIT, weak=WEAK)[st][i] * 255; n = NEAR[i][..., None]; a, r = CARD[t[i]]; ink = np.array(INK if st != 'night' else (0, 0, 8)) ; top = lambda q: ((q * (1 - n) + ink * n) * (1 - r) + RIM * r) * (1 - a); c = top(b) * (1 - al) + col * al if lay[i] == 'over' else top(b * (1 - al) + col * al); o[YS[i // 2]:YS[i // 2] + CH, XS[i % 2]:XS[i % 2] + CW] = c
        was = st; o = o * (1 - DATE) + np.array([150, 138, 190.]) * DATE; F.append((o * SCREEN).round().clip(0, 255).astype('uint8')); N.append(cnt)
    return F, np.array(N)
(F0, N0), (F1, N1) = film(0), film(1); N = np.concatenate([N0, N1]); tot = N.sum(1); flash = np.zeros(len(N), bool)
for s, off in ((0, 0), (1, LEN[0])):
    for a, b, _ in STATE[s]: flash[off + a - 1:off + b + (6 if _ == 'weak' else 0)] = True
fps = lambda n: round(1000 / (28 + .076 * n), 1)
for n, m in (('quiet', ~flash), ('flash and after-glow', flash)): print(n, 'pictures', m.sum(), '| a place: mean', N[m].mean().round(1), 'while busy', N[m][N[m] > 0].mean().round(1), 'most', N[m].max(), '| all four: mean', tot[m].mean().round(1), 'most', tot[m].max(), '| fps', fps(tot[m].mean()), fps(tot[m].max()), '| nothing to draw in', int((tot[m] == 0).sum()))
print('join', np.abs(F0[0].astype(int) - F0[-1]).max(), np.abs(F1[0].astype(int) - F1[-1]).max()); size = {n: sum(2 + 5 * len(p) for p in r) for n, r in R.items()}; print('bytes', sum(size.values()), {n: (v, len(R[n]), round(np.mean([len(p) for p in R[n]])), max(len(p) for p in R[n])) for n, v in size.items()})
np.savez_compressed('build/frames.npz', a=np.array(F0), b=np.array(F1))
A = lambda s, ks: np.concatenate([(F0, F1)[s][k] for k in ks], 1)
Image.fromarray(np.concatenate([A(0, (0, 40, 84, 142)), A(0, (178, 179, 181, 186)), A(0, (196, 208, 217, 219)), A(1, (30, 50, 99, 115))])).save('build/stills.png')
out = '../../previews/rectangle-ideas/21-dark-forest.gif'; w = subprocess.Popen('ffmpeg -v error -y -f rawvideo -pix_fmt rgb24 -s 432x514 -r 50/3 -i - -vf split[a][b];[a]palettegen=255:stats_mode=full[p];[b][p]paletteuse=dither=none'.split() + [out], stdin=subprocess.PIPE); [w.stdin.write(f.tobytes()) for f in F0 + F1]; w.stdin.close(); w.wait(); print(round(time.time() - t0), 's', os.path.getsize(out) // 1024, 'KB gif')

z = lambda f, x, y: Image.fromarray(f[y:y + 110, x:x + 110]).resize((550, 550), Image.NEAREST); Image.fromarray(np.concatenate([np.concatenate([np.asarray(z(f, x, y)) for f, x, y in r], 1) for r in ([(F0[40], 90, 110), (F0[84], 240, 320), (F0[130], 260, 290), (F0[142], 260, 290)], [(F0[208], 120, 320), (F1[30], 290, 70), (F1[50], 70, 60), (F0[185], 290, 20)], [(F0[180], 250, 40), (F0[180], 120, 320), (F0[217], 120, 300), (F0[220], 120, 300)])])).save('build/close.png')
Image.fromarray(np.concatenate([F0[0], F0[142], F1[0]], 1)).save('build/quiet.png')

q = lambda ks, x, y, w, h, S: np.concatenate([np.asarray(Image.fromarray(F0[k][y:y + h, x:x + w]).resize((w * 3, h * 3), Image.NEAREST)) for k in ks], 1)
Image.fromarray(np.concatenate([q((19, 21, 23, 25, 46, 47, 48), 110, 130, 80, 60, 0), q((119, 124, 129, 134, 139, 141, 143), 255, 320, 80, 90, 0), q((157, 160, 163, 166, 169, 172, 175), 255, 320, 80, 90, 0), q((218, 219, 220, 221, 222, 223, 224), 120, 300, 80, 90, 0)])).save('build/neighbours.png')
