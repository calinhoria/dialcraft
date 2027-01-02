"""Tide Pools: the fish. For every digit a round trip in its groove and a movie of one or two fish on it -> assets/fish.loop (ready rectangles, key = digit). swim.py [rectangles]"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); B = os.path.abspath('build/enc'); os.makedirs(B, exist_ok=True); os.environ['BUILD'] = B
import subprocess, json, cells, tide; from sand import *; from scipy.ndimage import map_coordinates
ring = lambda x, y, a, b: [(x + a * np.cos(v), y + b * np.sin(v)) for v in np.linspace(0, 2 * np.pi, 24, endpoint=False)]; back = lambda p: p + p[-2:0:-1]
# places in the box of each digit, 0..1, a round trip: back() swims to the end, turns and comes back on the other side of the groove
SIX = [(.80, .14), (.50, .12), (.20, .38), (.16, .62), (.30, .84), (.55, .89), (.83, .67), (.55, .46), (.26, .54), (.20, .38), (.50, .12)]
WAY = {0: ring(.5, .5, .33, .37), 1: back([(.20, .12), (.66, .14), (.68, .5), (.68, .9)]), 2: back([(.15, .2), (.45, .12), (.8, .3), (.6, .55), (.28, .86), (.88, .86)]), 3: back([(.15, .13), (.72, .13), (.5, .42), (.84, .66), (.5, .88), (.1, .82)]), 4: back([(.58, .1), (.15, .68), (.7, .7), (.7, .92)]),
  5: back([(.82, .13), (.3, .13), (.24, .42), (.6, .45), (.85, .67), (.5, .88), (.1, .82)]), 6: SIX, 7: back([(.1, .13), (.82, .13), (.6, .55), (.4, .92)]), 8: [(.5, .47), (.2, .35), (.2, .2), (.5, .1), (.8, .2), (.8, .35), (.5, .47), (.15, .6), (.12, .75), (.5, .9), (.88, .75), (.85, .6)], 9: [(1 - x, 1 - y) for x, y in SIX]}
SIDE = {0: 0, 8: 0}; BIG, SMALL = 1.55, 1.15
def lane(P, g, side=4.):
    """The round trip as points half a pixel apart: in the middle of the groove, and 'side' to the right of it where the way comes back"""
    def even(q, step): q = np.vstack([q, q[:1]]); l = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))]); k = np.linspace(0, l[-1], int(l[-1] / step), endpoint=False); return np.dstack([np.interp(k, l, q[:, i]) for i in (0, 1)])[0]
    soft = lambda q, s: np.dstack([G(q[:, i], s, mode='wrap') for i in (0, 1)])[0]; norm = lambda d: d / np.maximum(np.hypot(*d.T), 1e-6)[:, None]; gy, gx = np.gradient(G(EDT(g > .5), 2)); q = soft(even(np.array(P, float), 1.), 3)
    for _ in range(50): d = norm(np.roll(q, -3, 0) - np.roll(q, 3, 0)); n = np.dstack([-d[:, 1], d[:, 0]])[0]; f = np.dstack([map_coordinates(v, q.T[::-1], order=1, mode='nearest') for v in (gx, gy)])[0]; q = q + .5 * n * (n * f).sum(1)[:, None]; q = soft(q, 2) if _ % 5 == 4 else q
    d = norm(np.roll(q, -3, 0) - np.roll(q, 3, 0)); n = soft(np.dstack([-d[:, 1], d[:, 0]])[0], 5); return even(soft(soft(even(q + n * side, 1.), 9), 6), .5)
SKIN = [(C(1, .45, .07), C(1, 1, .93)), (C(1, .87, .2), C(1, 1, .8))]; UNDER = C(.05, .57, .63); DEEP = C(0, .33, .40)
N, GO = 192, 18  # every movie has N pictures; a fish that leaves one digit comes up in its neighbour GO pictures later
def gate(g, right):
    """Where the groove comes nearest to the neighbour: the point on its edge"""
    m = g > .5; r = [(np.nonzero(l)[0].max() if right else -np.nonzero(l)[0].min()) if l.any() else -999 for l in m]; y = [i for i, v in enumerate(r) if v >= max(r) - 3]; i = min(y, key=lambda q: abs(q - DH / 2)); return np.array([abs(r[i]), i], float)
def scene(D, key):
    """key: a4 = the 4 on the left, its orange fish swims out to the right and another one comes in from there; b4 = on the right, out to the left"""
    k, right = int(key[1]), key[0] == 'a'; d = D[k]; a, b, c_, e_ = d['hole']; pts = [((a + x * (c_ - a) - d['box'][0]) * d['z'], (b + y * (e_ - b) - d['box'][1]) * d['z']) for x, y in WAY[k]]; w = lane(pts, d['g'], SIDE.get(k, 9.)); L = len(w); out = np.array([1. if right else -1., 0])
    p = gate(d['g'], right); i = int(np.hypot(*(w - p).T).argmin()); ring_ = np.roll(w, -i, 0)[24:-24]; line = lambda q, r: q + (r - q) * np.linspace(0, 1, max(2, int(np.hypot(*(r - q)) * 2)), endpoint=False)[:, None]; far = p + out * 150; o_ = np.vstack([line(far, ring_[0]), ring_, line(ring_[-1], far)]); o_ = np.dstack([G(o_[:, q], 14, mode='nearest') for q in (0, 1)])[0]
    past = (o_[:, 0] - p[0]) * out[0] > 0; inside = np.nonzero(~past)[0]; e0, e1 = inside[0], inside[-1]; turn = 2 * np.pi * round(1.15 * N / 2 / np.pi) / N; nose = lambda t: e0 + (t - GO) / (N - GO) * (e1 - e0)
    at = lambda t, back: o_[np.clip(np.round(nose(t) - back).astype(int), 0, len(o_) - 1)]; T = np.arange(N); me = at(T, 56); yel = lambda gap: w[np.round(L * gap + L * T / N + 10 * np.sin(4 * np.pi * T / N) - 41).astype(int) % L]; near = [(np.hypot(*(me - yel(q)).T) < 34).mean() for q in np.arange(0, 1, .02)]; gap = .02 * int(np.argmin(near)); F = []; X, Y = tide.X, tide.Y
    wet = np.zeros((HH, WW), bool); wet[:DH, :DW] = binary_dilation(d['g'] > .5, iterations=3)
    for t in range(N):
        o = np.broadcast_to(UNDER, (HH, WW, 3)).copy(); i = L * gap + L * t / N + 10 * np.sin(4 * np.pi * t / N); fish(o, w[np.round(i - np.arange(int(72 * SMALL))).astype(int) % L], t * turn / 1.15 + 2, SMALL, *SKIN[1])
        for q in (t, t + N):
            if nose(q) - 72 * BIG < e1: fish(o, at(q, np.arange(int(72 * BIG))), t * turn / 1.15, BIG, *SKIN[0])
        o[~wet] = UNDER; F.append(o[PY:PY + PH, PX:PX + PW])
    print(key, 'gate', p.round(), 'step', round((e1 - e0) / (N - GO) / 2, 1), 'of the time close', round(min(near), 2)); return o_[max(0, e0 - 30):e1 + 30], F
def fish(o, trail, t, z, body, band): # like tide.fish, a shadow of its own on the bottom, no edge of the groove: the sand lies over it
    X, Y = tide.X, tide.Y; n = len(trail); d = np.gradient(trail, axis=0); d /= np.maximum(np.hypot(*d.T), 1e-6)[:, None]; side = np.dstack([-d[:, 1], d[:, 0]])[0]; u = np.arange(n) / n; way = trail + side * (3.2 * z * u ** 1.6 * np.sin(t * 1.15 - u * 4.2))[:, None]
    r = z * np.where(u < .74, 7.2 * np.sin(np.pi * np.clip(u / .78, 0.03, 1) ** .62) + .4, 1.3 + (u - .74) * 14); a, b = np.maximum(np.floor(way.min(0) - 14), 0).astype(int), np.ceil(way.max(0) + 14).astype(int); ys, xs = slice(a[1], b[1]), slice(a[0], b[0]); q = np.dstack([X[ys, xs], Y[ys, xs]]); p = o[ys, xs]
    for off, paint in ((C(4, 5), 0), (C(0, 0), 1)):
        e = np.hypot(q[..., None, 0] - way[:, 0] - off[0], q[..., None, 1] - way[:, 1] - off[1]) - r; i = e.argmin(-1); hit = e.min(-1) < 0
        if not paint: p[hit] = DEEP; continue
        p[hit] = body; v = u[i]; eye = np.hypot(q[..., 0] - way[int(.09 * n), 0], q[..., 1] - way[int(.09 * n), 1]) < 1.6 * z; p[hit & (((v > .2) & (v < .30)) | ((v > .5) & (v < .6)))] = band; p[eye & hit] = C(.05, .05, .1)
IN = 12; KEYS = ['a%d' % i for i in range(6)] + ['b%d' % i for i in range(10)]
if __name__ == '__main__':
    from concurrent.futures import ProcessPoolExecutor; D = dig(); calls = int(sys.argv[1]) if len(sys.argv) > 1 else 55
    with ProcessPoolExecutor() as ex: S = list(ex.map(scene, [D] * len(KEYS), KEYS))
    show = []
    for key, (w, F) in zip(KEYS, S): k = int(key[1]); o = np.repeat(D[k]['g'][..., None], 3, 2) * .5; x = w.round().astype(int); o[x[:, 1].clip(0, DH - 1), x[:, 0].clip(0, DW - 1)] = np.dstack([np.linspace(0, 1, len(w)), np.linspace(1, 0, len(w)), np.zeros(len(w))])[0]; f = o.copy(); f[PY:PY + PH, PX:PX + PW] = F[GO + 14]; f[D[k]['g'] < .5] *= .4; show.append(np.concatenate([o, f]))
    Image.fromarray((np.concatenate([np.concatenate(show[:8], 1), np.concatenate(show[8:], 1)]) * 255).astype('uint8')).save('build/ways.png'); print('pictures', [len(F) for _, F in S])
    cells.encode(B + '/fish.loop', {k: dict(plate=np.broadcast_to(UNDER, (PH, PW, 3)).copy(), arrive=F[:IN], branches=[F[IN:] + F[:IN]]) for k, (w, F) in zip(KEYS, S)}, (PW, PH), calls, fps=16, ahead=2, ming=300, label='Fish'); os.makedirs('assets', exist_ok=True); subprocess.run([sys.executable, '../burning-timber/tools/ready.py', B + '/fish.loop', 'assets/fish.loop'], check=True)
