"""movies.py [digits] [rectangles]: the movies of every digit -> build/movies.pkl (rectangles) . A movie starts and ends on the smooth still picture that lies under the canvas.
Colours are steps, not colours: 0..9 jelly dark to bright, 10..12 tint, 13 bare surface, 14..16 mixed edge, so one movie serves all four places."""
import sys, os, subprocess, ctypes, pickle; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from jelly import *; from concurrent.futures import ThreadPoolExecutor
B = HERE + '/build/enc'; os.makedirs(B, exist_ok=True); W, H, FPS = 432, 240, 16; JT = [0, .12, .25, .33, .41, .5, .6, .7, .8, 1]; NJ, NT = len(JT), 3
def watch(c): return np.rint(np.clip(c, 0, 255) / 17).astype(int) * 17
def table(k, still=False):
    j = ramp(k, np.array(JT)); t = CREAM + (TINT[k] - CREAM) * (np.arange(1, NT + 1) / NT * .8)[:, None]; e = ramp(k, .3) * (1 - np.array([.25, .5, .75]))[:, None] + CREAM * np.array([.25, .5, .75])[:, None]
    return watch(np.concatenate([j, t, CREAM[None], e]))
# name: speed of every point (x, y in points of the cell), farthest move in points, pictures, slosh of the light (tilt, swell), its swings a second
def kinds(b): 
    top = [p for p in b.P[b.used] if p[1] < 110]; px = max(p[0] for p in top) if top else b.cx
    return {'wake': (lambda x, y: (1, .25), 10, 22, (26, 6), 1.9), 'plop': (lambda x, y: (.12, 1), 10, 20, (5, 12), 2.1), 'poke': (lambda x, y: (-np.exp(-((x - px) ** 2 + (y - 75) ** 2) / 45 ** 2), .1), 9, 20, (-28, 8), 1.9), 'tremble': (lambda x, y: (-1, -.1), 3, 12, (-12, 3), 2.2)}
def frames(b, kind, size=1.):
    v, far, n, sl, f = kinds(b)[kind]; q = b.kick(v); pk = max(np.abs(np.hypot(*b.field(q, s)))[b.d['sd'] > 0].max() for s in np.arange(1, 9) / 32); q = q * far * size / pk; out = []; first = {1: .6, 2: .9}
    for i in range(1, n + 1):
        s = i / FPS; fade = np.clip((n - 1 - i) / 6, 0, 1); e = np.exp(-s / .42) * fade; w = 2 * np.pi * f * s
        u = [u * fade * first.get(i, 1) for u in b.field(q, s)]; out.append((b.spots(u),) + b.picture(u, (sl[0] * e * np.sin(w), sl[1] * e * np.sin(w * 1.25))) if fade > 0 else (b.spots(),) + b.picture())
    return out
LIB = None
def bubble(x, y, R, lo, hi):
    "three rectangles: a rounded dark spot and the light in it"
    j = lambda v: int(np.argmin(np.abs(np.array(JT) - v))); q = 2 if R > 3 else 1
    return [(x - R + q, y - R, x + R + 1 - q, y + R + 1, j(lo)), (x - R, y - R + q, x + R + 1, y + R + 1 - q, j(lo)), (x - 2, y - 2, x + R - 2, y + R - 2, j(hi))]
def encode(still, goal, bub, calls, least, dead=4., spill=25.):
    """still, goal: (a, t, g) planes without the bubbles, which are drawn last in every picture. The mistake is the mean over the four colours of the places, so that one movie serves them all."""
    TB = [table(k).astype(float) for k in range(4)]; n = len(TB[0]); rgb = lambda p: np.stack([colour(k, *p) for k in range(4)]); w = np.array([.3, .5, .2]); st = rgb(still); c = st.copy(); F = []; G = [rgb(p[1:]) for p in goal]; was = [None] * len(bub)
    def soft(e): e = e - dead * dead; return np.where(e > 0, e, 0)
    def dist(a, b): return ((a - b) ** 2 @ w).mean(0)
    for i, g in enumerate(G):
        at = goal[i][0]; r = []; move = [at[j] != was[j] for j in range(len(bub))]
        for j, b in enumerate(bub):
            if move[j] and was[j]: x, y = was[j]; R = b[2]; r.append((x - R, y - R, x + R + 1, y + R + 1, 255))
        for k in range(4): draw(c[k], r, st[k], TB[k])
        cost = lambda p: soft(dist(p, g))   # only this picture: a mean with the next one leaves pale ghosts
        err = np.stack([cost(np.broadcast_to(np.stack([T[k] for T in TB])[:, None, None], g.shape)) + spill for k in range(n)] + [cost(st)]).astype('f4'); now = cost(c).astype('f4').copy()
        for j, b in enumerate(bub): x, y = at[j]; R = b[2]; now[y - R:y + R + 1, x - R:x + R + 1] = 0; err[:, y - R:y + R + 1, x - R:x + R + 1] = 0
        most = calls - len(r) - 3 * len(bub); out = np.zeros((most, 5), 'i4')
        m = LIB.best(CW, CH, n + 1, err.ctypes.data_as(ctypes.c_void_p), now.ctypes.data_as(ctypes.c_void_p), most, ctypes.c_float(least), out.ctypes.data_as(ctypes.c_void_p)); q = [tuple(int(v) for v in o[:4]) + (255 if o[4] == n else int(o[4]),) for o in out[:m]]
        for j, b in enumerate(bub):
            x, y = at[j]; R = b[2]
            if move[j] or any(o[0] <= x + R and o[2] > x - R and o[1] <= y + R and o[3] > y - R for o in q): q += bubble(x, y, *b[2:])
            was[j] = at[j]
        for k in range(4): draw(c[k], q, st[k], TB[k])
        F.append(r + q)
    return F
def draw(c, rects, still, tab):
    "the canvas like the watch: whole points, flat colours, 255 is a hole"
    for x, y, x2, y2, k in rects: c[y:y2, x:x2] = still[y:y2, x:x2] if k == 255 else tab[k]
if __name__ == '__main__':
    which = [int(c) for c in (sys.argv[1] if len(sys.argv) > 1 else '0123456789')]; calls = int(sys.argv[2]) if len(sys.argv) > 2 else 70; ming = float(os.environ.get('LEAST', 2500)); K = (os.environ.get('KINDS') or 'wake,plop,poke,tremble').split(','); HUE = 1
    subprocess.run(['cc', '-O3', '-march=native', '-ffast-math', '-shared', HERE + '/tools/best.c', '-o', B + '/best.so'], check=True); LIB = ctypes.CDLL(B + '/best.so'); D = cut()
    def one(a):
        i, kind = a; b = Body(D[i]); st = b.picture(); pics = frames(b, kind); still = colour(HUE, *st); goal = [colour(HUE, *p[1:]) for p in pics]; F = encode(st, pics, D[i]['bub'], calls, ming); c = still.copy(); tab = table(HUE); er = []
        for g, r in zip(goal, F): draw(c, r, still, tab); er.append(((c - g) ** 2).mean())
        return a, dict(rects=F, err=er, last=float(np.abs(c - still).mean())), (st, pics)
    with ThreadPoolExecutor(8) as ex: R = list(ex.map(one, [(i, k) for i in which for k in K]))
    M = {a: m for a, m, _ in R}; pickle.dump(M, open(HERE + '/build/movies.pkl', 'wb')); n = [len(r) for m in M.values() for r in m['rects']]
    for a, m, _ in R: print(a, 'rects', round(np.mean([len(r) for r in m['rects']])), max(len(r) for r in m['rects']), 'rms', round(np.mean(m['err']) ** .5, 1), round(max(m['err']) ** .5, 1), 'last', round(m['last'], 2))
    print('mean', round(np.mean(n), 1), 'most', max(n), 'KB', round(sum(2 + 5 * k for k in n) / 1024), 'rms', round(np.mean([e for m in M.values() for e in m['err']]) ** .5, 1))
    if os.environ.get('LOOK'):  # goal above, watch below
        a, m, (st, pics) = R[0]; rows = []; k = int(os.environ.get('HUE', 1)); still = colour(k, *st); c = still.copy(); pick = [1, 2, 4, 6, 9, 12, 16]; up, dn = [], []
        for i, r in enumerate(m['rects']):
            draw(c, r, still, table(k))
            if i + 1 in pick: up.append(colour(k, *pics[i][1:])); dn.append(c.copy())
        im = np.concatenate([np.concatenate(up, 1), np.concatenate(dn, 1)]).clip(0, 255).astype('uint8'); Image.fromarray(im).save(HERE + '/build/look.png')
