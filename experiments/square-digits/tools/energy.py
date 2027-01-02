"""Flowing energy: streams of the clip, straightened and laid along the strokes; they race, pulses run over them."""
import numpy as np; from scipy.ndimage import map_coordinates, gaussian_filter as G, zoom; from clip import clip; from digits import *; from film import film, SHOW, N as SHOWN, LOOP; N = SHOW(0); from hues import ramp
V = clip('energy', 1000, 562); g = V.max(-1) * .5 + V[..., 1] * .5; print(g.shape)
def strip(pts, half, length, rows=28):
    p = np.array(pts, float); d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; from scipy.interpolate import CubicSpline; s = np.linspace(0, d[-1], length); q = CubicSpline(d, p)(s); t = np.gradient(q, axis=0); t /= np.hypot(*t.T)[:, None]; h = np.interp(s, d, half)
    o = np.linspace(-1, 1, rows)[:, None]; X = q[:, 0] - t[:, 1] * h * o; Y = q[:, 1] + t[:, 0] * h * o; return np.stack([map_coordinates(f, [Y, X], order=1, mode='nearest') for f in g])
A = strip([(310, 548), (500, 470), (700, 388), (850, 305), (935, 225)], [34, 32, 30, 30, 26], 300); B = strip([(5, 385), (150, 378), (300, 360), (420, 335), (520, 305)], [44, 40, 34, 28, 22], 300)
def tile(a, over=60): w = np.linspace(0, 1, over); o = a[..., :-over].copy(); o[..., :over] = a[..., :over] * w + a[..., -over:] * (1 - w); return o
A, B = tile(A), tile(B); A = A / np.percentile(A, 99); B = B / np.percentile(B, 99); L = A.shape[-1]
T = np.maximum(A, .8 * B[:, ::-1]); T = G(T, (1.5, 1.1, 9), mode=('wrap', 'nearest', 'wrap')); T = (T - G(T, (0, 6, 40), mode=('wrap', 'nearest', 'wrap')) * .8); T = (T / np.percentile(T, 97)).clip(0, 1.1)
RAMP_OLD = np.array([[0, 0, 40, 150], [.2, 0, 70, 215], [.45, 10, 120, 255], [.7, 50, 200, 255], [.9, 190, 245, 255], [1.05, 255, 255, 255]])
STEPS = [(0, .04), (.2, .10), (.45, .22), (.75, .40), (1.1, .62)]
GLOW = [('Cherenkov blue', 216, 192, 1), ('uranium green', 132, 88, 1.3), ('radium yellow', 76, 62, 2.2), ('plutonium ember', 8, 34, 1.05), ('ultraviolet', 272, 300, .95)]; COL = [ramp(a, b, STEPS, g) for _, a, b, g in GLOW]
def render(c, r, place, g=0):
    col = COL[g]
    a = shape(c); f = flow(c); out = []; way = r.choice([-1, 1]); plan = []
    for s, v, w in f:
        if c in '69' and plan: e1 = max(plan[0][0], s[(w > .5) & (a > .5)].max()); plan = [(e1,) + plan[0][1:]] * 2; break
        e = s[(w > .5) & (a > .5)].max(); first = [(.02 + .09 * j + r.uniform(0, .05), l) for j, l in enumerate(r.permutation([-.55, 0, .55]))]; more = [(t + r.uniform(0, .3), r.choice([-.6, -.2, .2, .6])) for t in np.arange(.8, 3.7, .5)]
        ring = s[w > .5].min() < 1.5 and c in '08'; plan.append((e, ring, max(1, round(.8 * e / L)) * L / e if ring else .8, r.uniform(0, L), [(t, l, r.uniform(420, 620), r.uniform(.14, .2)) for t, l in first + more] + [(SHOWN / 16 + .1, r.choice([-.4, 0, .4]), 500, .2)]))
    for i in range(N):
        t = i / 16; calm = np.interp(t, [0, 3.5, 5], [1, .95, .6]); I = np.zeros(a.shape); fr = (i if i < SHOWN else SHOWN + min(i - SHOWN, LOOP - (i - SHOWN))) // 2 % len(T)
        for (s, v, w), (e, ring, z, off, runs) in zip(f, plan):
            S = s if way > 0 else e - s; x = map_coordinates(T[fr], [(v.clip(-1, 1) + 1) / 2 * (T.shape[1] - 1), (S * z - t * 2 * L / (LOOP / 16) + off) % L], order=1, mode='grid-wrap'); J = .14 + .17 * (1 - v.clip(-1, 1) ** 2) + .5 * x * calm
            for t0, l, sp, wd in runs:
                d = (t - t0) * sp - S
                if t >= t0: J = J + (.7 if t0 < 5 else .3) * (np.interp(t - t0, [.7, 1.15], [1, 0]) if ring else 1) * sum(np.where(D >= 0, np.exp(-D.clip(0) / 95), np.exp(D.clip(-60, 0) / 3)) for D in ((d, d - e, d - 2 * e) if ring else (d,))).clip(0, 1) * np.clip(1.5 - np.abs(v - l) / wd, 0, 1)
            I += w * J
        out.append(np.dstack([col(I), a]))
    return np.stack(out), out[0]
yy, xx = np.mgrid[:514, :432]; b = zoom(G(V[20], (14, 14, 0))[230:562, 200:479], (514 / 332, 432 / 279, 1), order=1)[:514, :432]; b = b[..., 2:] / b[..., 2].max(); from hues import tone
if __name__ == '__main__': film('flowing-energy', render, [b * tone(h, .05) * .3 for _, h, _, _ in GLOW], ['1009', '1247', '2358', '0629', '1930'], shape=shape)
