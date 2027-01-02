"""donuts.py: digits of dough on which sugar glaze runs down. d = Donut(c, place, hue): d.full (RGBA, finished), d.when (moment the glaze arrives at each point), d.frame(i) -> what the canvas must show, NaN = hole; d.spr sprinkles"""
import sys, os, numpy as np, cv2; HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.append(HERE + '/../square-digits/tools')
from digits import shape, X0, Y0, DW, DH; from scipy.ndimage import distance_transform_edt as edt, gaussian_filter as G; from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import dijkstra; from functools import lru_cache
PX, PAD, S = 12, 10, 3; BW, BH = DW + 2 * PX, DH + 2 * PAD; AX, AY = [44 - PX, 228 - PX] * 2, [32 - PAD] * 2 + [248 - PAD] * 2; FPS, SHOW = 16, 76
HUES = dict(strawberry=(.97, .36, .52), mint=(.20, .76, .68), lemon=(1, .80, .08), lilac=(.70, .48, .90), vanilla=(.98, .92, .82), chocolate=(.40, .18, .10), blue=(.30, .60, .98), cherry=(.90, .14, .24))
CANDY = [(1, .84, .10), (.98, .97, .95), (.10, .70, .74), (.50, .26, .80), (1, .36, .54), (.30, .78, .28)]
rd = lambda n: cv2.imread(f'{HERE}/art/{n}.png')[..., ::-1].astype('float32') / 255; e = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1)); big = lambda a: cv2.resize(a.astype('float32'), (BW * S, BH * S), interpolation=cv2.INTER_CUBIC); small = lambda a: cv2.resize(a, (BW, BH), interpolation=cv2.INTER_AREA)
LIGHT = np.array([-.42, -.62, .66]); LIGHT /= np.linalg.norm(LIGHT)
def wall(): yy, xx = np.mgrid[:514, :432]; r = np.hypot((xx - 216) / 300, (yy - 235) / 330); return np.array([.235, .085, .055]) * (1.12 - .45 * np.clip(r, 0, 1) ** 2)[..., None]
def dome(m, R, soft): d = np.clip(edt(m) / R, 0, 1); return G(np.sqrt(1 - (1 - d) ** 2) * R, soft) # a rounded body over a shape
def lit(h, k=1.): gy, gx = np.gradient(h); n = np.dstack([-gx * k, -gy * k, np.ones_like(h)]); n /= np.linalg.norm(n, axis=-1, keepdims=True); dif = (n @ LIGHT); hv = LIGHT + np.array([0, 0, 1]); hv /= np.linalg.norm(hv); return dif, np.clip(n @ hv, 0, 1)
@lru_cache(None)
def candy(c, k): # a sprinkle, 24 x 24 points: colour c in one of 8 directions; (picture with transparency, shadow)
    n = 24 * S; yy, xx = np.mgrid[:n, :n] - n / 2 + .5; a = np.radians(k * 22.5 + 8); u, v = xx * np.cos(a) + yy * np.sin(a), -xx * np.sin(a) + yy * np.cos(a); L, R = 5.4 * S, 3.3 * S; d = R - np.hypot(np.maximum(np.abs(u) - L, 0), v); m = d > 0; h = np.sqrt(np.clip(R * R - (R - d.clip(0, R)) ** 2, 0, None)); dif, _ = lit(G(h, 1.2), .9); col = np.array(CANDY[c]) * (.50 + .66 * np.clip(dif, 0, 1))[..., None]; al = np.clip(d + .5, 0, 1); sh = G(np.roll(al, (int(1.6 * S), int(1.1 * S)), (0, 1)), 2.6) * .45
    f = lambda q: cv2.resize(q.astype('float32'), (24, 24), interpolation=cv2.INTER_AREA); A = f(al); return np.dstack([f(col * al[..., None]) / np.maximum(A, 1e-3)[..., None], A]).clip(0, 1), f(sh)
class Donut:
    tone = staticmethod(lambda v: v)
    def __init__(d, c, place, hue, seed=0):
        d.hue, d.place = hue, place; r = np.random.default_rng(ord(c) * 13 + place); d.m = np.pad(shape(c)[Y0:Y0 + DH, X0:X0 + DW], ((PAD, PAD), (PX, PX))).astype('float32'); M = big(d.m) > .5; dist = edt(M) / S; H, W = M.shape; noise = lambda s: (lambda q: (q - q.mean()) / q.std())(G(r.standard_normal((H, W)), s))
        g = dist > 7.5 + 1.1 * noise(26).clip(-2, 2) + .5 * noise(11); g &= np.vstack([(dist > 5.5 + .8 * noise(20).clip(-2, 2))[9 * S:], np.zeros((9 * S, W), bool)]); n, lab, st, _ = cv2.connectedComponentsWithStats(g.astype('uint8')); g = lab == 1 + st[1:, 4].argmax() # the glaze leaves a rim of dough
        low = np.array([np.nonzero(g[:, x])[0].max() if g[:, x].any() else -1 for x in range(W)]); slope = np.abs(np.gradient(G(low.astype(float), 6))); ok = (low > 0) & (slope < .75) & (low > H * .45); xs = [x for x in np.nonzero(ok)[0]]; drips = []; x = (xs[0] if xs else 0) + r.uniform(5, 10) * S
        while xs and x < xs[-1] - 5 * S:
            k = int(x)
            if ok[k]:
                bot = np.nonzero(M[:, k])[0].max(); w = r.uniform(5, 6.6) * S; end = min(low[k] + r.choice([5, 8, 11, 13]) * S, bot - w - 1.2 * S); drips.append((k, low[k], end, w))
            x += r.uniform(23, 36) * S
        yy, xx = np.mgrid[:H, :W]; q = g.copy()
        for k, a, b, w in drips: f = np.clip((yy - a) / max(1, b - a), 0, 1); ww = w * (.80 + .20 * f); q |= (np.abs(xx - k) < ww) & (yy > a - 6 * S) & (yy < b); q |= (xx - k) ** 2 + (yy - b) ** 2 < (w * 1.06) ** 2
        g = (G(q.astype('float32'), 1.7 * S) > .5) & (dist > .8); d.glaze = g
        tex = cv2.resize(rd('dough'), (760, 760), interpolation=cv2.INTER_AREA); oy, ox = r.integers(0, 100, 2); tex = tex[oy:oy + H, ox:ox + W]; tex = tex * .6 + G(tex, (40, 40, 0)) * .4; dif, _ = lit(dome(M, 17 * S, 5) + noise(5) * .35, 1.); belt = np.exp(-((dist - 3.6) / 1.8) ** 2) * .16; dough = tex * np.array([1.08, 1.24, 1.7]) * (.52 + .76 * np.clip(dif, 0, 1))[..., None]; dough = dough * (1 - belt[..., None]) + np.array([1, .80, .46]) * belt[..., None]
        gd, sp = lit(dome(g, 7.5 * S, 3) + G(dome(M, 24 * S, 8), 6) * .45 + noise(18) * .7, 1.05); col = np.array(HUES[hue]); ao = np.clip(edt(g) / (3 * S), 0, 1) ** .6; gl = col ** (1.35 - .5 * np.clip(gd, 0, 1))[..., None] * (.52 + .60 * np.clip(gd, 0, 1))[..., None] * (.80 + .20 * ao)[..., None]; gl = gl + (1 - gl) * (.20 * sp ** 26)[..., None]
        sh = G(np.roll(g.astype('float32'), (int(2 * S), S), (0, 1)), 1.6 * S); soft = np.clip(G(g.astype('float32'), .55), 0, 1)[..., None]; bare = np.clip(dough, 0, 1); done = bare * (1 - .55 * sh)[..., None] * (1 - soft) + gl * soft; body = np.clip(G((M | g).astype('float32'), .6), 0, 1); under = .62 * G(np.roll(M.astype('float32'), (5 * S, 3 * S), (0, 1)), 4 * S); al = body + under * (1 - body)
        # drips that hang over the dough cast their shadow on the wall through the same picture
        d.sugar = small(gl.astype('float32')).clip(0, 1); d.drips = drips; d.body = small(body); d.al = small(al); pm = lambda a: small((a * body[..., None]).astype('float32')) / np.maximum(d.al, 1e-3)[..., None]; d.done, d.dough, d.pure = pm(done), pm(bare), pm(done)
        gs = small(g.astype('float32')); d.g = gs > .5; d.sweet = gs > .04; d.when = d.flow(r, gs > .04, drips); d.sprinkle(r); d.full = np.dstack([d.done, d.al]).clip(0, 1); d.calm = (cv2.pyrMeanShiftFiltering((d.dough.clip(0, 1) * 255).astype('uint8'), 5, 22) / 255.).astype('float32')
    def flow(d, r, g, drips): # moment of arrival: down is easy, sideways harder, up hardest; some columns run ahead
        ids = np.full(g.shape, -1); ids[g] = np.arange(g.sum()); col = G(r.standard_normal(BW), 4.5); col = np.exp(-.42 * col / col.std())[None] * np.exp(.10 * (lambda q: q / q.std())(G(r.standard_normal(g.shape), 7))); I, J, C = [], [], []
        for dy, dx, k in ((1, 0, 1.), (1, 1, 1.5), (1, -1, 1.5), (0, 1, 1.35), (0, -1, 1.35), (-1, 0, 2.6), (-1, 1, 3), (-1, -1, 3)):
            a = ids[max(0, -dy):BH - max(0, dy), max(0, -dx):BW - max(0, dx)]; b = ids[max(0, dy):BH + min(0, dy), max(0, dx):BW + min(0, dx)]; w = col[max(0, dy):BH + min(0, dy), max(0, dx):BW + min(0, dx)]; on = (a >= 0) & (b >= 0); I.append(a[on]); J.append(b[on]); C.append(k * w[on])
        A = coo_matrix((np.concatenate(C), (np.concatenate(I), np.concatenate(J))), shape=(ids.max() + 1,) * 2).tocsr(); yy = np.nonzero(g)[0]; src = np.nonzero(yy <= yy.min() + 5)[0]; t = dijkstra(A, indices=src, min_only=True); t[~np.isfinite(t)] = t[np.isfinite(t)].max(); T = np.full(g.shape, np.nan); T[g] = .12 + 2.75 * (t / np.percentile(t, 98)).clip(0, 1.1) ** .92
        d.tips = []
        for k, a, b, w in drips: # the drips stretch slowly at the end
            x, y, y2, w = k / S, a / S, b / S, w / S; yy, xx = np.mgrid[:BH, :BW]; z = g & (np.abs(xx - x) < w + 2.5) & (yy > y + 1); base = np.nanmin(np.where(z & (yy < y + 4), T, np.nan)) if (z & (yy < y + 4)).any() else 2.8; f = np.clip((yy - y) / max(1, y2 + w - y), 0, 1); T[z] = (base + .15 + 1.5 * f ** 1.5 + .05 * (xx - x) ** 2 / w ** 2)[z]
        return T
    def sprinkle(d, r):
        dist = edt(d.g); q = np.argwhere(dist > 9); q = q[r.permutation(len(q))]; P = []
        for y, x in q:
            if all((x - a) ** 2 + (y - b) ** 2 > 27 ** 2 for a, b in P): P.append((x, y))
        d.spr = []; last = -1
        for x, y in P[:10]:
            c = int(r.integers(len(CANDY)))
            while c == last or np.abs(np.array(CANDY[c]) - np.array(HUES[d.hue])).sum() < .55: c = (c + 1) % len(CANDY)
            last = c; k = int(r.integers(8)); a, sh = candy(c, k); z = np.s_[y - 12:y + 12, x - 12:x + 12]; u = d.done[z]; u[:] = u * (1 - sh[..., None]) * (1 - a[..., 3:]) + a[..., :3] * a[..., 3:]; d.spr.append([x, y, c, k, max(1.1, d.when[y, x] + .4) + r.uniform(0, .5), (a[..., 3] > .02) | (sh > .03)])
        d.spr.sort(key=lambda q: q[4]); at = .9 + .06 * d.place
        for q in d.spr: at = q[4] = max(q[4], at + .21) # one after the other, two in the air at most
    def frame(d, i): # NaN where the finished picture shows
        t = i / FPS; o = np.full((BH, BW, 3), np.nan, 'float32'); wide = np.isfinite(d.when)
        if not hasattr(d, 'w2'): far, ix = edt(~wide, return_indices=True); d.w2 = np.where(far <= 4.5, d.when[ix[0], ix[1]], -1); d.w2[d.body < .96] = -1; d.ccalm = np.array([HUES[d.hue]])
        wait = d.w2 > t; o[wait] = d.calm[wait]; w = wait & wide
        for x, y, c, k, at, m in d.spr: # where a sprinkle will lie: plain glaze until it lands
            if t < at: z = np.s_[y - 12:y + 12, x - 12:x + 12]; q = m & ~wait[z]; o[z][q] = d.tone(d.pure)[z][q]
        if w.any(): far = edt(~w); lip = ~wait & wide & (far < 4.6); o[lip & (far < 1.8)] = d.tone(d.pure * .74)[lip & (far < 1.8)]; q = lip & (far >= 1.8); o[q] = d.tone(d.pure * .90 + .14)[q]; q = wait & (edt(~(~wait & wide)) < 2.9) & (d.m > .5); o[q] = (d.calm * .62)[q]
        return o.clip(0, 1)
def place(o, p, rgba): z = np.s_[AY[p]:AY[p] + BH, AX[p]:AX[p] + BW]; o[z] = o[z] * (1 - rgba[..., 3:]) + rgba[..., :3] * rgba[..., 3:]
def over(d, f): q = d.full.copy(); on = np.isfinite(f[..., 0]); q[on] = np.dstack([f, np.ones(f.shape[:2])])[on]; return q
