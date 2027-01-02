"""Night Drive, effect test: every digit a lit road from above, a few small cars on it. The road is a still picture, the canvas paints only the cars and their light.
road(digit): the still picture and the inside of the rim. movie(digit): N pictures of 176 x 206. drive.py ways -> build/ways.png (routes), drive.py see 0 9 -> build/see-0.png"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np; from PIL import Image; from scipy.ndimage import gaussian_filter as G, gaussian_filter1d as G1, distance_transform_edt as EDT
from paper import mask, CW, CH
N = 160; Y, X = np.mgrid[:CH, :CW].astype(float); C = lambda *v: np.array(v, float)
GROUND, ROAD, POOL, RIM, DASH = C(5, 6, 10), C(146, 95, 54), C(186, 128, 72), C(255, 221, 160), C(255, 226, 170)
ell = lambda x, y, a, b, n=2.: [(x + a * np.sign(np.cos(v)) * abs(np.cos(v)) ** (2 / n), y + b * np.sign(np.sin(v)) * abs(np.sin(v)) ** (2 / n)) for v in np.linspace(0, 2 * np.pi, 48, endpoint=False)]
# middle lines in points of the cell. o = a round, else from one end to the other, both ends outside the digit. Cars keep to the right of them.
R9, T9 = ell(86, 69, 49, 41), [(-22, 148), (14, 165), (45, 173), (75, 175), (105, 168), (127, 150), (135, 122)]; rot = lambda q: [(176 - x, 206 - y) for x, y in q]
IN9 = T9 + [(135, 72), (128, 45), (110, 32), (86, 28), (60, 33), (42, 50), (37, 69), (42, 90), (60, 106), (86, 110), (110, 110), (131, 124), (127, 150), (105, 168), (75, 175), (45, 173), (14, 165), (-22, 148)]
ONE = [(-20, 30), (60, 30), (98, 30), (107, 44), (107, 250)]; TWO = [(-5, 84), (18, 54), (40, 41), (60, 33), (86, 31), (115, 40), (131, 62), (125, 86), (100, 117), (68, 148), (45, 173), (80, 175), (230, 175)]
THREE = [(-30, 30), (60, 30), (112, 30), (117, 42), (97, 76), (97, 92), (118, 103), (133, 130), (126, 155), (105, 171), (78, 174), (45, 169), (15, 156), (-20, 138)]
F_ = [(134, -30), (109, 8), (37, 114), (27, 139), (60, 139)]; WAYS = {
  0: dict(o=ell(88, 103, 51, 72, 2.2)), 1: dict(a=ONE, b=ONE[::-1]), 2: dict(a=TWO, b=TWO[::-1]), 3: dict(a=THREE, b=THREE[::-1]), 4: dict(a=F_ + [(119, 139), (119, 160), (119, 250)], b=([*F_, (230, 139)])[::-1], d=[(119, 250), (119, 160), (119, 139), (230, 139)]),
  6: dict(a=rot(IN9), i=rot(R9)), 9: dict(a=IN9, i=R9)}
WAYS[0]['c'] = WAYS[0]['o'][::-1]; RINGS = 'oci'
LINES = {0: ['o'], 1: ['a'], 2: ['a'], 3: ['a'], 4: ['b', [(119, 166), (119, 230)]], 6: [rot(R9), rot(T9)], 9: [R9, T9]}
def even(q, step, ring):
    q = np.array(q, float); q = np.vstack([q, q[:1]]) if ring else q; l = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))]); k = np.linspace(0, l[-1], max(2, int(l[-1] / step)), endpoint=not ring); return np.dstack([np.interp(k, l, q[:, i]) for i in (0, 1)])[0]
def line(q, side, ring, soft=7.):
    m = 'wrap' if ring else 'nearest'; s = lambda p, r: np.dstack([G1(p[:, i], r, mode=m) for i in (0, 1)])[0]; q = s(even(q, 1., ring), soft); q = even(q, 1., ring); d = s(np.roll(q, -2, 0) - np.roll(q, 2, 0) if ring else np.gradient(q, axis=0), 3); d /= np.hypot(*d.T)[:, None]; q = q + np.dstack([-d[:, 1], d[:, 0]])[0] * side
    if not ring and side: # a tight turn: the inner lane would make a loop, cut it off
        i = 0; o = []
        while i < len(q): o.append(q[i]); f = q[i + 6:i + 90]; e = np.hypot(*(f - q[i]).T) if len(f) else C(9); j = int(e.argmin()); i = i + 6 + j if e[j] < 1. else i + 1
        q = even(o, 1., ring)
    return even(s(q, 5), .5, ring)
def lane(k, w): return line(WAYS[k][w], 11.5, w in RINGS)
def road(k):
    """(still picture, inside of the rim 0..1, glass edge of the digit 0..1)"""
    g = mask(str(k)); d = EDT(g > .5) + np.clip(g - .5, -.5, 0) * 0; inner = np.clip(G((d > 3).astype(float), .55) * 1.0, 0, 1); dash = np.zeros((CH, CW)); o = np.zeros((CH, CW))
    for w in LINES[k]:
        ring = w in RINGS if isinstance(w, str) else len(w) > 40; q = line(WAYS[k][w] if isinstance(w, str) else w, 0, ring); L = len(q) / 2; n = max(1, round(L / 20)); p = L / n; u = np.arange(len(q)) / 2 % p
        keep = [d[int(np.clip(y, 0, CH - 1)), int(np.clip(x, 0, CW - 1))] > 9 for x, y in q]; part = (np.arange(len(q)) / 2 // p).astype(int); whole = {z for z in range(n) if all(v for v, a, b in zip(keep, part, u) if a == z and b < 10)}
        for x, y in q[(u < 10.) & np.isin(part, list(whole))]: dash = np.maximum(dash, np.clip(1.9 - np.hypot(X - x, Y - y), 0, 1))
        for i in range(0, n, 5): x, y = q[int((i + .5) * p * 2) % len(q)]; o = np.maximum(o, np.exp(-((X - x) ** 2 + (Y - y) ** 2) / (2 * 30 ** 2)))
    r = ROAD + (POOL - ROAD) * (.25 + .75 * o)[..., None]; r = r * (1 - dash[..., None]) + DASH * dash[..., None]; rim = RIM * g[..., None] + GROUND * (1 - g[..., None]); return r, inner, rim
DARK, CREAM, BLUE = (C(34, 34, 51), C(68, 68, 102)), (C(238, 221, 187), C(255, 238, 221)), (C(34, 85, 136), C(68, 119, 170))
WHITE, GLASS, RED, STOP, AMBER = C(255, 255, 238), C(17, 17, 34), C(221, 0, 0), C(255, 51, 34), C(255, 187, 0)
def bump(t, a, b, r=12): e = lambda x: (lambda u: u * u * (3 - 2 * u))(np.clip(x, 0, 1)); return e((t - a) / r) * e((b - t) / r)
class Car:
    """way, at: start (points along the way), v: points a picture, go: changes of speed [(from, to, factor)], side: [(from, to, points to the left)], t0: picture it starts, laps: on a round, how much of it in N pictures"""
    def __init__(s, k, way, look=DARK, at=0, v=2.6, go=(), side=(), t0=0, laps=None, blink=(), amb=False, roll=None):
        s.tune, s.roll = roll is not None, roll or 0
        s.ring = way in RINGS; s.p = lane(k, way); s.L = len(s.p) / 2; s.look, s.side, s.blink, s.amb, s.t0 = look, side, blink, amb, t0; n = N if s.ring else 3 * N; t = np.arange(n); f = np.ones(n)
        for a, b, m in go: f *= 1 + (m - 1) * bump(t, a, b, 10)
        if laps: v = s.L * laps / f.sum()
        s.v = v * f; s.s = at + np.concatenate([[0], np.cumsum(s.v)[:-1]]); s.end = at + s.v.sum(); s.half = 13.5 if amb else 11.5
    def states(s, t):
        """where it is at picture t of the loop: [(x, y, angle, braking, picture of its own)]"""
        o = []; t = (t - s.roll) % N
        for q in ([t] if s.ring else [(t - s.t0) % N + i * N for i in range(3)]):
            if q >= len(s.s): continue
            u = s.s[q]
            if not s.ring and u > s.L - 12: continue
            def at(d): x = u + d; i = int(round(x * 2)); i = i % len(s.p) if s.ring else min(max(i, 0), len(s.p) - 3); a, b = s.p[i - 2 if s.ring else max(i - 2, 0)], s.p[(i + 2) % len(s.p)]; e = b - a; e = e / np.hypot(*e); z = sum(m * bump(q + d / 2.6, f, g, 16) for f, g, m in s.side); return s.p[i] + C(e[1], -e[0]) * z
            f, b = at(7), at(-7); c = (f + b) / 2; a = np.degrees(np.arctan2(*(f - b)[::-1])); dv = s.v[min(q + 1, len(s.v) - 1)] - s.v[q - 1 if q else 0]; o.append((*np.rint(c - .5) + .5, np.radians(round(a / 6) * 6), dv < -.03 or s.v[q] < .8, q))
        return o
def light(o, x, y, a):
    c, s = np.cos(a), np.sin(a); u = (X - x) * c + (Y - y) * s; v = -(X - x) * s + (Y - y) * c; z = u - 11; e = z > 0; av = abs(v)
    w = av < 4 + z * .2; return e & w & (np.hypot(z, v) < 21), e & w & (np.hypot(z, v) < 14)
def glow(o, x, y, a, q): on = 1 if q // 4 % 2 else -1; r = np.hypot(X - x - 2 * np.cos(a) + 6 * on * np.sin(a), Y - y - 2 * np.sin(a) - 6 * on * np.cos(a)); o[r < 11] = C(102, 102, 153); o[r < 7.5] = C(85, 136, 255)
def paint(o, car, x, y, a, stop, q):
    c, s = np.cos(a), np.sin(a); u = (X - x) * c + (Y - y) * s; v = -(X - x) * s + (Y - y) * c; h, w = car.half, 6.; av = abs(v); body = (abs(u) < h) & (av < w) & (abs(u) + av < h + w - 2.6)
    if car.amb:
        on = q // 4 % 2
        o[body] = C(255, 255, 255); o[body & (abs(u - 7.5) < 2) & (av < 4.6)] = GLASS; o[body & (abs(u - 2) < 2)] = C(0, 51, 204); o[body & (abs(u - 2) < 2) & ((v > 0) == bool(on))] = C(102, 204, 255); o[body & (((abs(u + 6) < 1.5) & (av < 3.6)) | ((abs(u + 6) < 3.6) & (av < 1.5)))] = RED
    else:
        if stop: o[(u < -h + 1) & (np.hypot((u + h) * .9, v * .75) < 5.5) & ~body] = C(204, 68, 51)
        o[body] = car.look[0]; o[body & (abs(u + 1) < 4.5) & (av < 4)] = car.look[1]; o[body & (((abs(u - 5) < 1.6) | (abs(u + 7) < 1.1)) & (av < 4.6))] = GLASS
    o[body & (u > h - 2.6) & (av > 2.2)] = WHITE; o[body & (u < -h + (3.1 if stop else 2.6)) & (av > (1. if stop else 2.2))] = STOP if stop else RED
    for f, g, m in car.blink:
        if f <= q < g and (q - f) // 4 % 2 == 0: o[(abs(abs(u) - h + 2.5) < 2) & (abs(v * m - w) < 1.8)] = AMBER
T = { # the traffic. side > 0: to the left, over the middle line
  0: lambda: [Car(0, 'c', DARK, 20, laps=1 + 85 / 463, go=[(40, 92, 1.9)], side=[(38, 96, 23)], blink=[(26, 52, -1), (82, 104, 1)]), Car(0, 'c', DARK, 105, laps=1 - 85 / 463, go=[(36, 92, .6)]), Car(0, 'o', CREAM, 0, laps=1, roll=0)],
  1: lambda: [Car(1, 'a', DARK, 0, 2.5, [(26, 54, .5)]), Car(1, 'a', CREAM, 0, 2.5, [(26, 58, .45)], t0=30), Car(1, 'b', BLUE, 0, 2.5, [(62, 92, .55)], roll=70)],
  2: lambda: [Car(2, 'a', CREAM, 0, 2.1), Car(2, 'a', DARK, 0, 3.4, [(44, 84, 1.25)], [(40, 86, 23)], roll=32, blink=[(26, 52, -1), (74, 94, 1)]), Car(2, 'b', BLUE, 0, 2.8, [(54, 84, .5)], roll=100)],
  3: lambda: [Car(3, 'a', DARK, 0, 2.6, [(34, 74, .5)]), Car(3, 'a', CREAM, 0, 2.6, [(30, 76, .5)], t0=26), Car(3, 'b', BLUE, 0, 2.7, [(80, 118, .5)], roll=60)],
  4: lambda: [Car(4, 'a', CREAM, 0, 2.5, [(46, 74, .55)]), Car(4, 'b', DARK, 0, 2.6, [(44, 74, .5)], roll=50), Car(4, 'd', BLUE, 0, 2.2, [(24, 50, .5)], roll=100)],
  6: lambda: [Car(6, 'a', CREAM, 0, amb=True, v=4.3, side=[(0, 480, 8)]), Car(6, 'a', DARK, 0, 2.5, [(36, 92, .45)], [(34, 96, -5)], roll=128), Car(6, 'i', BLUE, 60, laps=1, go=[(30, 110, .6)], roll=0)],
  9: lambda: [Car(9, 'a', CREAM, 0, amb=True, v=4.3, side=[(0, 480, 8)]), Car(9, 'a', DARK, 0, 2.5, [(36, 92, .45)], [(34, 96, -5)], roll=128), Car(9, 'i', BLUE, 60, laps=1, go=[(30, 110, .6)], roll=0)]}
def near(c, t, d, u):
    m = 99
    for p in c.states(t):
        for q in d.states(u): P = [np.array([(z[0] + e * np.cos(z[2]), z[1] + e * np.sin(z[2])) for e in np.linspace(5 - h, h - 5, 5)]) for z, h in ((p, c.half), (q, d.half))]; m = min(m, np.hypot(*(P[0][:, None] - P[1][None]).transpose(2, 0, 1)).min())
    return m
def tune(S):
    """cars with roll=: the moment nearest to it at which they come near no other one"""
    for i, c in enumerate(S):
        if not c.tune: continue
        want = c.roll; c.roll = 0; M = np.array([[min([near(c, a, d, b) for d in S[:i]]) for b in range(0, N, 4)] for a in range(0, N, 4)]); n = N // 4
        cost = [sum(max(0, 12.6 - M[a, (a + r) % n]) for a in range(n)) * 10 + min((r - want // 4) % n, (want // 4 - r) % n) * .1 for r in range(n)]; c.roll = 4 * int(np.argmin(cost)); print('car', i, 'roll', want, '->', c.roll, 'cost', round(min(cost), 1))
    return S
def boxes(k, t): return [(i, c, *st) for i, c in enumerate(T_[k]) for st in c.states(t)]
T_ = {}
def movie(k):
    """plate (0..255) and N pictures of the canvas; outside the rim always the plate"""
    r, inner, rim = road(k); T_[k] = tune(T[k]()); F = []; hit = {}; ok = inner > .02
    for t in range(N):
        S = boxes(k, t); o = r.copy(); L = [light(o, x, y, a) for _, c, x, y, a, b, q in S]
        for f, n in L: o[f] = np.maximum(o[f], C(204, 153, 102))
        for f, n in L: o[n] = np.maximum(o[n], C(238, 204, 136))
        for _, c, x, y, a, b, q in S:
            if c.amb: glow(o, x, y, a, q)
        for _, c, x, y, a, b, q in sorted(S, key=lambda e: e[1].amb): paint(o, c, x, y, a, b, q)
        o[~ok] = r[~ok]; F.append(o)
        for i in range(len(S)):
            for j in range(i):
                p = [np.array([(S[z][2] + e * np.cos(S[z][4]), S[z][3] + e * np.sin(S[z][4])) for e in np.linspace(-S[z][1].half + 5, S[z][1].half - 5, 5)]) for z in (i, j)]; g = np.hypot(*(p[0][:, None] - p[1][None]).transpose(2, 0, 1)).min()
                if g < 13: hit.setdefault((S[j][0], S[i][0]), []).append((t, round(g, 1)))
    for p, h in hit.items(): print('digit', k, 'cars', p, 'too close', len(h), 'pictures', h[0], min(h, key=lambda e: e[1]), h[-1])
    return r, inner, rim, F
def full(k, f, inner, rim): i = inner[..., None]; return f * i + rim * (1 - i)
if __name__ == '__main__':
    if sys.argv[1] == 'ways':
        o = []
        for k in WAYS:
            r, i, m = road(k); p = full(k, r, i, m)
            for w in WAYS[k]: L = lane(k, w); q = L.round().astype(int); g = (q[:, 0] >= 0) & (q[:, 0] < CW) & (q[:, 1] >= 0) & (q[:, 1] < CH); p[q[g, 1], q[g, 0]] = {'d': (255, 80, 255), 'a': (0, 200, 255), 'b': (0, 255, 90), 'c': (255, 80, 255), 'o': (0, 200, 255), 'i': (0, 255, 90)}[w]; print(k, w, 'length', len(L) // 2)
            o.append(p)
        o.append(np.zeros((CH, CW, 3))); Image.fromarray(np.concatenate([np.concatenate(o[:4], 1), np.concatenate(o[4:], 1)]).clip(0, 255).astype('uint8')).resize((1408, 824), 0).save('build/ways.png')
    else:
        for k in map(int, sys.argv[2:]): r, i, m, F = movie(k); Image.fromarray(np.concatenate([np.concatenate([full(k, F[t], i, m) for t in range(a, a + 80, 16)], 1) for a in (0, 80)]).clip(0, 255).astype('uint8')).resize((1760, 824), 0).save(f'build/see-{k}.png')
