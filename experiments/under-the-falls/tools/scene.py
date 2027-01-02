"""scene.py -> build/water.gif (10:09, then 23:46), build/stills.png, build/neighbours.png. All from the rectangles in build/water, as the watch would draw them:
still picture, four canvases, spray pictures (two swapped a tick: above, below, above ..), date."""
import sys, os, pickle, io; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from stone import *; import film, stream; from film import LOOP, LAG, X0, WIDE, FLOW, GR; from water import play, B; from PIL import Image
SW, SH, SN = 100, 50, 24
def spray():
    """two sets (usual, surge) of SN small pictures from the real clip, 0..1 in 16 steps"""
    stream.LOOP, stream.SEAM = SN, 8; out = []
    for gain, high, first in ((4.2, 17, 330), (7.5, 27, 60)):
        stream.LOOP = SN; f = stream.film.__wrapped__ if 0 else None; stream.film.__defaults__ = (2, SN); out.append(stream.splash(SW, SH - 9, .19, first, gain, lambda d: np.abs(d) ** 2 / 260, 6, high, 30, 0, body=.5, seed=8)[:, :SH])
    return out
SPRAY = None
def extras(up, low, k):
    """what the code draws itself on a lower canvas at picture k: drops of the digit above on their last rows, rings in the pool. (x, y, w, h, tone)"""
    E = []; t = k % LOOP; st = film.shape_ok(low['c'])
    for s in up['sites']: # drops that left the upper canvas
        if s['main'] or s['land']: continue
        x = s['x']; c = np.flatnonzero(st[:, x]); g = int(c[0]) if len(c) else POOL - 256; 
        for k0 in np.flatnonzero(s['w'] > 0):
            a = (t - k0) % LOOP; y = GR * a * a / 2 - (CH - s['y']); e = np.sqrt((g + CH - s['y']) * 2 / GR)
            if y > 0 and a < e: n = min(int(y), 9); E.append((x, int(y) - n, 1 + (n > 4), n, 6))
            elif e <= a < e + 3: v = a - e + 1; E += [(x - int(2.5 * v), g - int(3 * v) + int(v * v), 1, 2, 6), (x + int(3 * v), g - int(2.4 * v) + int(v * v), 1, 2, 6)]
    p = POOL - 256; m = (k - LAG) % LOOP
    for s in low['sites']:
        if s['land']: continue
        w = np.roll(WIDE, LAG) if s['main'] else s['w']; fall = np.sqrt((p - s['y']) * 2 / GR); q = (m - fall); run = [i for i in range(24) if w[int(q - i) % LOOP] > 0 and (not s['main'] or int(q - i) % 11 == 0 or w[int(q - i - 1) % LOOP] == 0)]
        for v in run[:2 if s['main'] else 1]: a = 4 + int(v * (1.1 if s['main'] else .8)); b = 1 - v / 24; E += [(s['x'] + x, p + 3 + y, ww, hh, -max(.25, b * g)) for x, y, ww, hh, g in stream.ring(a, 1, 0) if p + 3 + y < CH]
    return [(int(x), int(y), int(w), int(h), c) for x, y, w, h, c in E if w > 0 and h > 0 and y >= 0]
film.shape_ok = lambda c, _m={}: _m.setdefault(c, film.shape(c) > .5)
def load(c): r = pickle.load(open(f'{B}/{c}.pkl', 'rb')); r['c'] = c; r['P'] = play(r['R'], r['start']); return r
def scene(t, D, ks):
    """-> pictures, rectangles of every picture"""
    base, over, al = still(t, {c: D[c]['wet'] for c in t}); out, N = [], []
    for k in ks:
        o = base.copy(); n = 0
        for i, c in enumerate(t):
            r = D[c]; m = (k - (LAG if i > 1 else 0)) % LOOP; x, y = XS[i % 2], YS[i // 2]; T = r['P'][m]; h = min(CH, HH - y); q = o[y:y + h, x:x + CW]; T = T[:h].copy(); n += len(r['R'][m])
            if i > 1: T[POOL - 256:] = 0
            q[:] = np.where(T[..., None] > 0, film.TONES[T] / 255, q)
            if i > 1:
                E = extras(D[t[i - 2]], r, k); n += len(E) + sum(c2 > 0 for *_, c2 in E) + sum(not s['land'] for s in r['sites'])
                for a, b, w, hh, c2 in E: q[b:b + hh, max(0, a):a + w] = film.TONES[c2] / 255 if c2 > 0 else np.round(np.array([.45, .62, .68]) * -c2 * 15) / 15
        o = o * (1 - al) + over * al # grain and bevel of the stone and the date lie above the canvases
        for i, c in enumerate(t): # the spray, its picture every second tick
            kk = k - (k + i // 2) % 2; m = (kk - (LAG if i > 1 else 0)) % LOOP; g = int(np.flatnonzero(film.shape_ok(c)[:, X0])[0]); u = int(m - np.sqrt((g + 29) * 2 / GR)) % LOOP
            if WIDE[u] <= 0: continue
            a = SPRAY[int(FLOW[u] > 1.35)][(kk // 2 + i * 5) % SN]; x, y = XS[i % 2] + X0 - SW // 2, YS[i // 2] + g + 2 - (SH - 7); y0 = max(0, y); a = a[y0 - y:]; q = o[y0:y0 + len(a), x:x + SW]; q[:] = q * (1 - a[..., None]) + np.array([.93, 1, 1]) * a[..., None]
        out.append((o * SCREEN * 255).round().clip(0, 255).astype('uint8')); N.append(n)
    return out, N
if __name__ == '__main__':
    SPRAY = spray(); print('spray KB', [round(stream.weight(a)) for a in SPRAY], SPRAY[0].shape); D = {c: load(c) for c in '1092346'}; G_ = []
    for t in ('1009', '2346'):
        f, n = scene(t, D, range(LOOP)); G_.append(f); d = [np.abs(f[i].astype(int) - f[i - 1]).mean() for i in range(LOOP)]; print(t, 'rectangles of all four: mean', round(np.mean(n)), 'most', max(n), '| change a picture: mean %.2f, most %.2f, at the join %.2f' % (np.mean(d), max(d[1:]), d[0]))
    stream.gif(G_[0] + G_[1], 'build/water.gif'); big = lambda a, m: Image.fromarray(a).resize((a.shape[1] * m, a.shape[0] * m), Image.NEAREST)
    big(np.concatenate([G_[0][60], G_[1][76]], 1), 2).save('build/stills.png'); big(np.concatenate([np.concatenate([G_[j][64 + i][(20, 256)[j]:(276, 512)[j], (216, 40)[j]:(392, 216)[j]] for i in range(4)], 1) for j in range(2)]), 3).save('build/neighbours.png')
    Image.fromarray(np.concatenate([np.concatenate([G_[j][i] for i in (0, 30, 56, 100)], 1) for j in (0, 1)])).save('build/times.png')
