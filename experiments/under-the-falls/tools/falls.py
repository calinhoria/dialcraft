"""Under the Falls: water that finds its way over the digits. Every effect gives dict(plate, pictures, cells, over): still picture (514, 432, 3) 0..1, n pictures of it, the four places [(x, y, w)] of 240 high, over = (rgb, alpha) still on top or None.
The way of the water is traced on the mask of the digit: fall, slide along the outline to the side that goes down, let go where the outline turns in, or run down the front where it cannot get away (the bowl inside 0, 6, 8, 9). Every place is made on its own, so any digit can stand anywhere."""
import numpy as np, os
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter as G, binary_fill_holes, binary_opening, binary_closing, label, map_coordinates
HH, WW = 514, 432; Y, X = np.mgrid[0:HH, 0:WW].astype(float); c = lambda *v: np.array(v, float) / 15
WHITE, LIGHT, MID, BLUE, DEEP = c(15, 15, 15), c(12, 14, 14), c(8, 11, 12), c(4, 8, 9), c(2, 5, 6)
def art(n): return np.asarray(Image.open(f'art/{n}.png').convert('RGB').resize((WW, HH), Image.LANCZOS)) / 255.
def dry(scale=1, top=51):
    """the scene without water, its digits at top, and the mask of every digit"""
    a = art('dry'); a[-3:] = a[-6:-3]; ys = (Y - top) / scale + 61; xs = (X - 216) / scale + 216; a = np.dstack([map_coordinates(a[..., k], [ys, xs], order=1 if scale != 1 else 1, mode='nearest') for k in range(3)])
    m = (a[..., 0] - a[..., 2] > .035) & (a.mean(-1) > .17) | (a.mean(-1) > .5); m = binary_opening(binary_closing(m, iterations=2), iterations=2); L, k = label(m); n = np.bincount(L.ravel()); big = sorted((i for i in range(1, k + 1) if n[i] > 4000), key=lambda i: (np.nonzero(L == i)[0].mean() > 256, np.nonzero(L == i)[1].mean())); return a, [L == i for i in big]
def places(M, split):
    r = [[np.flatnonzero(m.any(0))[[0, -1]] for m in M[i:i + 2]] for i in (0, 2)]; s = [int(round((v[0][1] + v[1][0]) / 2)) + 1 for v in r]; return [(0, split - 240, s[0]), (s[0], split - 240, WW - s[0]), (0, split, s[1]), (s[1], split, WW - s[1])]
def trace(m, x, y0, r, lo, hi, front=.0, end=HH, side=0):
    """points (x, y, kind) 1 apart; kind 0 falls, 1 slides on the edge, 2 runs over the front. And the places where it lands."""
    P, land, y = [], [], y0; x = int(x)
    for _ in range(12):
        q = np.flatnonzero(m[y:end, x]); stop = y + q[0] if len(q) else end; P += [(x, v, 0) for v in range(y, stop)]
        if stop >= end: break
        y = stop; land.append((x, y)); a = [next((v for v in range(max(0, y - 12), min(end, y + 60)) if m[v, min(max(x + d * 7, 0), WW - 1)]), y + 60) for d in (-1, 1)]; d = side or (-1 if a[0] > a[1] + 1 else 1 if a[1] > a[0] + 1 else r.choice((-1, 1))); away = r.random() > front
        while away:
            nx = x + d
            if nx <= lo or nx >= hi: away = False; break
            if m[y - 1, nx]: # the edge goes up: a small step is taken, a wall is not
                away = False; break
            q = np.flatnonzero(m[y:min(y + 90, end), nx])
            if not len(q) or q[0] > 70: # the edge turns in here: the water lets go, a little outwards
                P += [(nx, y, 1)]; x = nx; break
            P += [(nx, v, 1) for v in range(y, y + max(q[0], 1))]; y += q[0]; x = nx
        if away:
            k = 0
            while k < 5 and lo + 1 < x + d < hi - 2 and r.random() < .8 and not m[y:y + 6, x + d].any(): P += [(x, v, 0) for v in range(y, y + 5 + 3 * k)]; y += 5 + 3 * k; x += d; k += 1
            continue
        y2 = y
        while y2 < end and m[y2, x]: # over the front, now and then a little aside
            P.append((x, y2, 2)); y2 += 1
            if r.random() < .03: nx = x + r.choice((-1, 1)); x = nx if m[min(y2, end - 1), nx] else x
        y = y2
        if y >= end: break
    return np.array(P), land
def times(P, v0=9, g=1.1, slide=8, run=7, most=22):
    t, v, o = 0, v0, []
    for k in P[:, 2]: v = min(most, v + g / v) if k == 0 else max(slide if k == 1 else run, v * .9); t += 1 / v; o.append(t)
    return np.array(o)
def put(o, x, y, w, h, col, clip): a, b = max(x, clip[0]), min(x + w, clip[2]); u, v = max(y, clip[1]), min(y + h, clip[3]); a < b and u < v and v > 0 and b > 0 and o.__setitem__((slice(u, v), slice(a, b)), col)
def silk(shape, W, cells, soft=(3, .8), glow=3, k=1.):
    """the same ways as a photograph with a long exposure: how much water is anywhere, 0..1"""
    d = np.zeros(shape)
    for P, w, a, cl in W:
        for i in range(w): x = P[:, 0] + i; g = (x >= cl[0]) & (x < cl[2]); np.add.at(d, (P[g, 1], x[g]), a)
    d = np.clip(G(d, soft) * 1.1 + G(d, glow * 2) * .5, 0, 1) * k; top = Y < 241; return d * np.where(top, np.clip((244 - Y) / 30, 0, 1), np.clip((Y - 240) / 9, 0, 1)) # the upper row fades before the lower one begins
class Water:
    def __init__(s, plate, clip, n, r): s.p, s.clip, s.n, s.r, s.dash, s.drop, s.foam = plate, clip, n, r, [], [], []
    def strand(s, P, every, w, long, cols, head=0, **kw): # dashes that follow one another on a way; the last of them meets the first when the movie starts again
        T = times(P, **kw); k = max(1, round(s.n / every)); t = (np.arange(k) + s.r.uniform(-.25, .25, k)) * s.n / k + s.r.uniform(0, s.n); s.dash += [(P, T, a, w, long * s.r.uniform(.7, 1.4), cols[s.r.integers(len(cols))], head) for a in t]
    def splash(s, x, y, k, up=(3, 7), out=3.5, size=(2, 3), cols=(WHITE, LIGHT)): # drops thrown off a place
        for _ in range(k): s.drop.append((x + s.r.uniform(-3, 3), y - 2, s.r.uniform(-out, out), -s.r.uniform(*up), s.r.uniform(0, s.n), int(s.r.integers(size[0], size[1] + 1)), cols[s.r.integers(len(cols))]))
    def crown(s, xs, top, high, step=2, k=16): s.foam.append((xs, top, high, step, s.r.uniform(0, 6, k)))
    def draw(s, o, t, m=None):
        N = s.n
        for P, T, t0, w, lg, col, head in s.dash:
            for a in ((t - t0) % N, (t - t0) % N + N):
                if a - lg > T[-1]: continue
                i, j = np.searchsorted(T, [a - lg, a]); Q = P[i:j]
                if not len(Q): continue
                cut = len(Q) * 2 // 5 if w > 1 else 0; e = np.flatnonzero(np.diff(Q[:, 0]) | np.diff(Q[:, 2]) | (np.diff(Q[:, 1]) > 1)) + 1
                for b0, b1 in zip([0, *e], [*e, len(Q)]):
                    for k0, k1, z in ((b0, min(b1, cut), w // 2), (max(b0, cut), b1, w)): # the tail is thinner
                        if k0 >= k1: continue
                        q = Q[k0:k1]; f = q[0, 2] == 2; x, y, h = q[0, 0], q[0, 1], q[-1, 1] - q[0, 1] + 1
                        if f and z == w: put(o, x + w, y, 1, h, c(8, 7, 6), s.clip) # its shadow on the stone
                        put(o, x, y, z, h, WHITE if f else col, s.clip)
                if head and j < len(P): x, y, k = P[j]; put(o, x - (head - w) // 2, y - head - 1, head, head + 1, WHITE, s.clip); put(o, x - (head - w) // 2 + 1, y - head - 3, head - 2, head + 4, WHITE, s.clip)
        for xs, top, high, step, ph in s.foam:
            for i in range(0, len(ph)): # a spike grows out of the edge and falls back, then it comes somewhere else
                p = 7; a = (t + i * 3) % N; k = a // p; u = (a % p) / p; z = np.random.default_rng(int(ph[i] * 1e6) + k); j = int(z.integers(0, len(xs) - step)); h = int(round(high * z.uniform(.5, 1.5) * np.sin(np.pi * (u + .1) / 1.1) * (.55 + .45 * np.sin(np.pi * j / len(xs))))); y = int(top[j:j + step].max())
                put(o, int(xs[j]), y - h, step, h + 1, WHITE if i % 3 else LIGHT, s.clip)
        for x, y, vx, vy, t0, z, col in s.drop:
            a = (t - t0) % N; yy = y + vy * a + .55 * a * a; xx = x + vx * a
            if a > 22 or yy > y + 26 or (m is not None and 0 <= int(yy) < HH and 0 <= int(xx) < WW and m[int(yy), int(xx)] and a > 2): continue
            put(o, int(xx), int(yy), z, z, col, s.clip)
def top_of(m): # the highest edge, its columns and heights, as far as it is flat enough to be hit
    xs = np.flatnonzero(m.any(0)); t = m[:, xs].argmax(0); return xs, t
def digits(n, seed, scale=1, top=51, split=240, ways=12, back=0, front=.18, look='strand'):
    r = np.random.default_rng(seed); a, M = dry(scale, top); C = places(M, split); ways_all, W = [], []
    for (x0, y0, w), m in zip(C, M):
        cl = (x0, y0, x0 + w, y0 + 240); u = Water(a, cl, n, r); u.m = m; xs, t = top_of(m); u.xs, u.tops = xs, t; u.P = []; lo, hi = x0, x0 + w - 1; good = xs[t < t.min() + 40]
        for i in range(ways): x = good[0] + (good[-1] - good[0]) * (i + r.uniform(.2, .8)) / ways; u.P.append(trace(m, x, y0, r, lo, hi, front, y0 + 240))
        W.append(u)
    return a, M, C, W, r
def lay(a, d, tint=c(11, 13.5, 14)): return a * (1 - d[..., None]) + tint * d[..., None]
def wet(a, stone, W, k=1.): # darker, wet ways over the stone
    d = np.zeros((HH, WW))
    for u in W:
        for P, land in u.P: q = P[P[:, 2] == 2]; d[q[:, 1], q[:, 0]] += 1
    d = np.clip(G(d, (6, 2.6)) * 3.6, 0, 1) * stone * k; return a * (1 - d[..., None] * np.array([.24, .20, .17]))
def arcs(u, r, k, reach): # water thrown off both shoulders, a little way from the outline
    m, (x0, y0, x1, y1) = u.m, u.clip; o = []; ys = np.flatnonzero(m.any(1)); ymid = ys[0] + 75
    for d in (-1, 1):
        xe = np.flatnonzero(m[:ymid].any(0))[0 if d < 0 else -1]; room = min(reach, (xe - x0 - 2) if d < 0 else (x1 - 4 - xe))
        for i in range(k):
            z = r.uniform(.15, 1) * room
            if room < 3: continue
            s = int(xe - d * r.uniform(12, 30)); y = float(m[:, s].argmax() - 2); x, vx, vy, P = float(s), 0, 1.2, []; vx = (abs(xe - s) + z) / 9.
            while y < y1 - 1 and len(P) < 600:
                n = max(1, int(vy)); xx = x + d * vx
                while m[min(int(y + n), y1 - 1), int(np.clip(xx, x0, x1 - 1))] and abs(xx - xe) < 60 and (xx - xe) * d < room: xx += d
                P += [(int(round(x + (xx - x) * q / n)), int(y) + q, 0) for q in range(n)]; x = xx; y = int(y) + n; vy += 1.5; vx *= .86
            P = np.array(P); P = P[P[:, 1] < y1]; o.append(P)
    return o
def ends(P, r, low=474): # no water over the date, and it ends at different heights
    date = (P[:, 0] > 148) & (P[:, 0] < 276) & (P[:, 1] > 448); k = np.flatnonzero(date | (P[:, 1] > low - r.integers(0, 26))); return P[:k[0]] if len(k) else P
def fade(d): return d * np.clip((486 - Y) / 60, 0, 1) * (1 - np.clip((Y - 436) / 14, 0, 1) * np.clip((74 - abs(X - 212)) / 10, 0, 1))
def jets(u, r, k, up, fan, n): # water thrown up from the top: ways of their own, each with a drop every two seconds
    g = np.flatnonzero(u.tops < u.tops.min() + 16); mid = u.xs[g].mean(); d = np.zeros((HH * 3, WW * 3))
    for i in range(k):
        j = g[int((i + r.uniform(.2, .8)) / k * len(g))]; x, y = u.xs[j], u.tops[j] - 3; vx, vy = (x - mid) / len(g) * fan + r.uniform(-.7, .7), -r.uniform(*up); t0 = r.uniform(0, n); z = int(r.choice((2, 2, 3)))
        for q in range(4): u.drop.append((x, y, vx, vy, t0 + q * n / 4 + r.uniform(-4, 4), z, WHITE if r.random() < .7 else LIGHT))
        for a in np.linspace(0, 8, 300): # only the way up
            yy, xx = (y + 1 + vy * a + .55 * a * a) * 3, (x + 1 + vx * a) * 3
            if 0 <= yy < HH * 3 - 1 and u.clip[0] * 3 < xx < u.clip[2] * 3 - 1 and not u.m[int(yy / 3), int(xx / 3)]: d[int(yy), int(xx)] += .6 * (1 - a / 8)
    o = G(np.clip(d, 0, 2), 3.2).reshape(HH, 3, WW, 3).mean((1, 3)) * 3.2; return np.clip(o * .12 + G(o, 3) * 1.1 + G(o, 7) * 1.1, 0, .8)
def foot(W, k): # soft white mist where water lands
    d = np.zeros((HH, WW))
    for u in W: g = u.tops < u.tops.min() + 26; d[np.maximum(u.tops[g] - 3, 0), u.xs[g]] += k
    return np.clip(G(d, (4, 6)) * 9, 0, .8)
def strands(n):
    """B: single glassy strands with beads, as in the proposal"""
    a, M, C, W, r = digits(n, 5, ways=10, front=.4); S = []; J = 0; stone = np.clip(G(np.any(M, 0).astype(float), .6), 0, 1)
    for u in W:
        for P, land in u.P:
            P = ends(P, r); S.append((P, 2, .33, u.clip)); u.strand(P, 18, 2, 2.4, [LIGHT, WHITE, LIGHT], head=4 if r.random() < .5 else 0)
            for x, y in land[1:]: u.splash(x, y, 2, up=(2, 5), out=2)
        for P in arcs(u, r, 4, 26): P = ends(P, r); S.append((P, 2, .5, u.clip)); u.strand(P, 15, 2, 1.8, [LIGHT, WHITE], head=int(r.choice((0, 3))), v0=7)
        g = u.tops < u.tops.min() + 22; u.crown(u.xs[g], u.tops[g], 20, 2, 12); mid = int(u.xs[g].mean())
        for i in range(6): x = mid - 24 + i * 8 + int(r.integers(0, 4)); P = np.array([(x, v, 0) for v in range(u.clip[1], u.m[:, x:x + 3].any(1).argmax())]); w = int(r.choice((2, 3, 4))); S.append((P, w, .55, u.clip)); u.strand(P, 14, w, 2.2, [LIGHT, MID, WHITE], v0=16)
        J += jets(u, r, 13, (5, 10), 6.5, n)
    d = fade(silk((HH, WW), S, C, k=.75)); plate = lay(lay(wet(a, stone, W, .75), d * (1 - stone * .6)), np.clip(foot(W, .55) + J * (1 - stone), 0, .92), WHITE); return dict(plate=plate, pictures=movie(plate, W, M, n), cells=C, over=None)
def movie(plate, W, M, n):
    o = []
    for t in range(n):
        p = plate.copy(); [u.draw(p, t, getattr(u, 'm', None)) for u in W]; o.append(p)
    return o
def sheet(r, soft=40): # a wide fall with a long exposure: fine threads, broad bands, slow changes on the way down
    f = lambda sx, sy: (lambda v: v / v.std())(G(r.normal(size=(HH + 200, WW)), (sy, sx))[100:-100]); return np.clip(.42 + .13 * f(.7, 90) + .12 * f(2.5, 120) + .13 * f(14, 150), 0, 1)
def curtain(n):
    """A: a broad fall behind the digits; it breaks on their tops, parts and leaves dark dry gaps under every stroke"""
    a, M, C, W, r = digits(n, 8, ways=8, front=.4); S = []; J = 0; allm = np.any(M, 0); stone = np.clip(G(allm.astype(float), .7), 0, 1); dry_ = np.ones((HH, WW)); xs = np.cumsum(r.integers(4, 12, 60)) + 6
    for u in W: # dry from the first stone down to the end of the place
        x0, y0, x1, y1 = u.clip; dry_[y0:y1, x0:x1] = ~(np.cumsum(u.m[y0:y1, x0:x1], 0) > 0)
    for u in W:
        x0, y0, x1, y1 = u.clip; m = u.m
        for i, x in enumerate(xs):
            w = (1, 2, 3, 2, 4, 2)[i % 6]
            if x < x0 or x + w > x1: continue
            hit = m[y0:y1, x:x + w].any(1); y = y0 + hit.argmax() if hit.any() else y1; P = ends(np.array([(x, v, 0) for v in range(y0, y)]), r); u.strand(P, 17, w, r.uniform(2.5, 5), [MID, MID, LIGHT, LIGHT, BLUE] if w < 4 else [BLUE, MID], v0=17)
        for P, land in u.P:
            k = int(np.flatnonzero(P[:, 2] > 0)[0]) if (P[:, 2] > 0).any() else 0; P = ends(P[k:], r); S.append((P, 2, .5, u.clip)); u.strand(P, 15, 2, 2, [LIGHT, WHITE])
            for x, y in land[1:]: u.splash(x, y, 2)
        for P in arcs(u, r, 2, 16): P = ends(P, r); S.append((P, 2, .5, u.clip)); u.strand(P, 15, 2, 2, [LIGHT, WHITE], v0=7)
        g = u.tops < u.tops.min() + 30; u.crown(u.xs[g], u.tops[g], 12, 2, 12)
        J += jets(u, r, 8, (4, 8), 6, n)
    f = G(dry_, (3, 1.5)); near = np.exp(-((Y - 241) / 7) ** 2); f = (f * (1 - near) + G(dry_, (12, 3)) * near) * sheet(r); plate = lay(a, fade(f * (1 - stone)) * .95, c(6, 10.5, 12)); plate = lay(plate, fade(silk((HH, WW), S, C, k=.7)) * (1 - stone * .7)); plate = lay(wet(plate, stone, W, .75), np.clip(foot(W, .4) + J * .7 * (1 - stone), 0, .9), c(14, 15, 15)); return dict(plate=plate, pictures=movie(plate, W, M, n), cells=C, over=None)

def text(a, t, y, size=25, col=(.84, .80, .70), font='Cinzel-SemiBold.ttf'):
    i = Image.new('L', (WW, HH)); d = ImageDraw.Draw(i); f = ImageFont.truetype('../../assets/fonts/' + font, size); w = [d.textlength(k, f) + 3 for k in t]; x = 216 - (sum(w) - 3) / 2
    for k, v in zip(t, w): d.text((x, y), k, 255, font=f, anchor='lm'); x += v
    m = np.asarray(i) / 255.; sh = np.roll(G(m, 1), (1, 1), (0, 1)); return lay(a * (1 - .6 * sh[..., None]), m, np.array(col))
def pool(n):
    """C: the quiet one: drops gather at every lower edge, let go, burst on the stone below and draw rings in a pool"""
    a, M, C, W, r = digits(n, 4, scale=.9, top=67, ways=6, front=.75); L = 414; stone = np.clip(G(np.any(M, 0).astype(float), .6), 0, 1)
    bg = a.copy(); bg[440:] = bg[425:440].mean((0, 1)); glow = np.exp(-((X - 216) / 190) ** 2 - ((Y - 400) / 90) ** 2); bg = bg + glow[..., None] * np.array([.05, .26, .29]) * (1 - .9 * stone[..., None])
    sy = np.clip(2 * L - Y - (Y - L) * .15, 0, L); wob = (np.sin(Y * .8) * 1. + np.sin(Y * .31 + 1) * 2) * np.clip((Y - L) / 30, 0, 1); ref = np.dstack([map_coordinates(bg[..., k], [sy, X + wob], order=1, mode='nearest') for k in range(3)]); deep = np.clip((Y - L) / 100, 0, 1)[..., None]
    water = G(ref, (1.5, 1.6, 0)) * np.array([.42, .60, .64]) * (1 - .55 * deep) + np.array([.02, .15, .17]) * (1 - .6 * deep); p = np.clip((Y - L + 2) / 4, 0, 1)[..., None]; p = np.where(stone[..., None] > .5, p * (Y > L)[..., None], p); plate = bg * (1 - p) + water * p
    plate = text(wet(plate, stone * (Y < L), W, .8), 'FRI 01', 42)
    for u in W:
        m = u.m; x0, y0, x1, y1 = u.clip; u.drips = []; low = y0 > 100; edge = []
        for x in range(u.xs[0] + 4, u.xs[-1] - 4): edge += [(x, y + 1) for y in np.flatnonzero(m[:-1, x] & ~m[1:, x]) if not m[y + 1:y + 14, x].any() and abs(int(m[y - 8:y + 9, x - 4].sum()) - int(m[y - 8:y + 9, x + 4].sum())) < 9]
        edge = np.array(edge)[r.permutation(len(edge))]; took = []
        for x, y in edge:
            if all(abs(x - b) > 9 or abs(y - d) > 30 for b, d in took) and len(took) < 11: took.append((x, y))
        for x, y in took:
            q = np.flatnonzero(m[y + 3:, x]); end = y + 3 + q[0] if len(q) else (L + int(r.integers(6, 48)) if low else y1)
            K = 3 if len(q) or not low else 2
            for k in range(K): u.drips.append((x, y, end, r.uniform(0, n / K) + k * n / K, 'stone' if len(q) else 'pool' if low else 'off'))
        g = np.flatnonzero((u.tops < u.tops.min() + 20) & (low | (abs(u.xs - 216) > 54)))
        for i in range(8): j = r.choice(g); [u.drips.append((u.xs[j], y0 - 24, int(u.tops[j]), r.uniform(0, n / 2) + k * n / 2, 'stone')) for k in range(2)]
        for P, land in u.P: P = ends(P[P[:, 1] < L - 2], r, 999); u.strand(P, 34, 1, 2.5, [LIGHT], head=3, run=3.2, slide=4)
    def draw(u, o, t):
        u.draw(o, t, u.m)
        for x, y, end, t0, kind in u.drips:
            k = (t - t0) % n; grow = 13 if y > u.clip[1] else 0
            if k < grow: h = 1 + int(k / 3); put(o, x - (k > 6), y, 2 if k < 7 else 3, h + 1, LIGHT, u.clip); continue
            f = k - grow; yy = y + 2 * f + .95 * f * f; yb = y + 2 * (f - 1) + .95 * (f - 1) ** 2; hit = (-2 + np.sqrt(4 + 3.8 * (end - y))) / 1.9
            if f < hit: h = int(np.clip((yy - yb) * .9, 4, 26)); put(o, x, int(yy) - h, 1, h, LIGHT, u.clip); put(o, x - 1, int(yy) - 5, 3, 5, WHITE, u.clip); continue
            f -= hit
            if kind == 'stone' and f < 7:
                for i, (vx, vy) in enumerate(((-2.4, -3.6), (-1, -5), (1.3, -4.6), (2.6, -3.2))): put(o, int(x + vx * f), int(end - 2 + vy * f + .7 * f * f), 2, 2, WHITE, u.clip)
                if f < 2: put(o, x - 4, end - 2, 9, 2, WHITE, u.clip)
            if kind == 'pool' and f < 17:
                if 1 < f < 6: h = int(12 * np.sin((f - 1) / 5 * np.pi)); put(o, x, end - h, 2, h, WHITE, u.clip)
                for rx, late in ((3 + 3 * f, 0), (3 + 3 * (f - 6), 6)):
                    if f < late or rx < 3: continue
                    ry = rx * .24; col = WHITE if f - late < 4 else LIGHT if f - late < 8 else MID if f - late < 13 else BLUE
                    for a0, a1 in ((0, .45), (.45, .7), (.7, .88), (.88, 1)): # flat pieces of the ellipse
                        yy = int(round(ry * np.sqrt(1 - ((a0 + a1) / 2) ** 2))); w = int(round(rx * (a1 - a0))); xa = int(round(rx * a0))
                        for sy_ in (-1, 1):
                            if end + sy_ * yy <= L - 4: continue
                            if a0 == 0: put(o, x - w, end + sy_ * yy, 2 * w, 1, col, u.clip)
                            else: put(o, x + xa, end + sy_ * yy, w, 1, col, u.clip); put(o, x - xa - w, end + sy_ * yy, w, 1, col, u.clip)
    F = []
    for t in range(n): o = plate.copy(); [draw(u, o, t) for u in W]; F.append(o)
    return dict(plate=plate, pictures=F, cells=C, over=None)
def cave(n):
    """D: we stand behind the fall: digits cut through a dark wet cliff, bright water comes down outside"""
    r = np.random.default_rng(11); a, M = dry(1, 51); hole = np.clip(G(np.any(M, 0).astype(float), 3) * 2.6 - .5, 0, 1); hole = np.clip((G(hole, .7) - .5) * 2.2 + .5, 0, 1); rock = art('rock') ** 1.1 * .72
    sh = sheet(r); lum = np.clip(.34 + (sh - .42) * 1.1, 0, 1)[..., None]; base = np.array([.20, .60, .68]) * (1 - lum) + np.array([.72, .95, .97]) * lum; C = [(0, 0, 216), (216, 0, 216), (0, 240, 216), (216, 240, 216)]; W = []
    cols = [(c(15, 15, 15), 4), (c(13, 15, 15), 4), (c(9, 13, 14), 3), (c(5, 11, 12), 3), (c(3, 8, 10), 2)]; cols = [q for q, k in cols for _ in range(k)]
    for x0, y0, w in C: W.append(Water(base, (x0, y0, x0 + w, y0 + 240), n, r))
    x = 26
    while x < 404:
        w = int(r.choice((2, 2, 3, 4, 5, 7))); P = np.array([(x, v, 0) for v in range(0, 480)]); u = Water(base, None, n, r); every = 18
        u.strand(P, every, w, r.uniform(3, 6), cols if w < 5 else cols[8:], v0=18, most=23); [v.dash.extend(u.dash) for v in W]; x += w + int(r.integers(1, 5))
    blur = G(hole, 5); inner = np.clip(1 - np.roll(blur, (6, 5), (0, 1)), 0, 1) * .8; lit = np.roll(G(hole, 1), (-2, -2), (0, 1)) - np.roll(G(hole, 1), (1, 1), (0, 1)); rim = np.clip(G(hole, 9), 0, 1) * .5
    rock = rock * (1 + 1.5 * rim[..., None] * np.array([.6, 1.1, 1.15])) ; rock = rock * (1 - .75 * np.clip(-lit, 0, 1))[..., None] + np.clip(lit, 0, 1)[..., None] * np.array([.12, .24, .26]); rock = text(rock, 'FRI 01', 472, 26, (.66, .88, .89))
    al = 1 - hole * (1 - inner); rgb = rock * ((1 - hole) / np.maximum(al, 1e-6))[..., None] + np.array([.0, .13, .17]) * (1 - (1 - hole) / np.maximum(al, 1e-6))[..., None]; return dict(plate=base, pictures=movie(base, [u for u in W], None, n), cells=C, over=(np.clip(rgb, 0, 1), al))
