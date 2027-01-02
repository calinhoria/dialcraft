"""Beer digits: every digit is a glass. Beer of the clips: 'pour' while it churns, 'bubbles' when it is calm, 'foam' on top; it runs over the edge here and there."""
import numpy as np; from scipy.ndimage import gaussian_filter as G, gaussian_filter1d as G1, zoom, distance_transform_edt as edt; from clip import clip; from digits import *; from film import film, SHOW, OM, LOOP, back; N = SHOW(0)
turb = clip('pour', 270, 480)[:, 275:400, 25:245]; calm = clip('bubbles', 330, 186); foam = clip('foam', 330, 186)[:, 62:140]
yy, xx = np.mgrid[:CH, :CW].astype(float); hash(0)
def tint(c, lo, mid, hi): # the light of a clip in the colours of a lager
    l = c.mean(-1); a, b = np.percentile(l, [4, 97]); l = ((l - a) / (b - a)).clip(0, 1); return np.stack([np.interp(l, [0, .5, 1], [lo[j], mid[j], hi[j]]) / 255 for j in range(3)], -1)
turb = G(turb, (2, 5, 7, 0)); turb = tint(turb, (205, 105, 0), (250, 165, 15), (255, 225, 110)); calm = tint(calm, (225, 120, 0), (245, 155, 5), (255, 235, 150)); foam = tint(foam, (248, 228, 188), (255, 245, 222), (255, 255, 250))
def look(c, oy, ox, h=CH, w=CW): i = np.arange(h); j = np.arange(w); p = lambda q, n: n - 1 - np.abs(q % (2 * n - 2) - (n - 1)); return c[p(i + oy, c.shape[0])][:, p(j + ox, c.shape[1])]
def render(c, r, place, g=0):
    a = shape(c); ins = edt(a > .5); rim = np.clip(1.5 - np.abs(ins - 2), 0, 1) * (a > .5); glass = np.stack([.45 + .5 * rim, .29 + .48 * rim, .09 + .4 * rim], -1); glass += .10 * ((ins > 6) & (ins < 10))[..., None]
    top = Y0 + 1; cols = np.array([np.argmax(a[:, x] > .5) if (a[:, x] > .5).any() else CH for x in range(CW)]); open_ = np.where(cols < Y0 + 30)[0]; lo, hi = open_.min() + 14, open_.max() - 14
    if c == '4': lo, hi = open_.mean() - 6, open_.mean() + 6
    rise = [(r.uniform(X0 + 6, X0 + DW - 6), r.uniform(0, 170), r.uniform(42, 85), r.uniform(1.7, 3), r.uniform(0, 6)) for _ in range(30)]; T = r.uniform(1.3, 1.75); k = r.uniform(0, 6.3, 6); o = r.integers(0, 90, 8); full = Y0 + 20; out = []; outline = np.where(a > .5, 1, 0)
    spill = [(x, r.uniform(1.5, 1.95), r.uniform(28, 75), r.uniform(5, 8)) for x in r.choice(open_[cols[open_] < Y0 + 9][4:-4], 3, replace=False)]
    for i in range(N):
        t = (i + 1.6) / 16; u = np.clip(t / T, 0, 1); lev = (Y0 + DH) + (full - Y0 - DH) * (1 - (1 - u) ** 1.5); churn = np.interp(t, [0, T, T + .9], [1, 1, 0]); sl = np.interp(t, [0, T, T + 1.5, 5], [9, 8, 2, 1])
        X = xx[0]; surf = lev + sl * (np.sin(X / 31 + t * 3 * OM + k[0]) * .7 + np.sin(X / 15 - t * 4 * OM + k[1]) * .3)
        th = np.interp(t, [0, .3, T, T + .5, 5], [7, 14, 24, 32, 27]); ftop = surf - th - 3 * G1(np.sin(X / 5 + k[2]) + np.sin(X / 8.3 + k[3] + t * OM), 1)
        depth = yy - surf; C = lambda q: look(calm[int(q * 22 + o[3]) % len(calm)], o[4], o[5]); bk = back(i); body = C(t) if not bk else C(t) * (1 - bk) + C(t - LOOP / 16) * bk; body = body + (look(turb[int(t * 6 + o[0]) % len(turb)], o[1] + int(lev * .5), o[2]) - body) * .6 * churn
        for bx, b0, sp, br, bp in rise: by = Y0 + DH - (b0 + t * sp * 1.25) % (sp * 1.25 * LOOP / 16 * max(1, round(DH / (sp * 1.25 * LOOP / 16)))); body = body + (np.array([1, .95, .7]) - body) * (np.clip(br + .5 - np.hypot(xx - bx - 2 * np.sin(t * 5 + bp), yy - by), 0, 1) * .9)[..., None]
        body = body * (1.06 - .22 * ((yy - Y0) / DH))[..., None]; pic = glass.copy(); w = (np.clip(depth + .5, 0, 1))[..., None]; pic = pic * (1 - w) + body * w
        C = lambda q: look(foam[int(q * 16 + o[6]) % len(foam)], o[7], o[1]); F = (C(t) if not bk else C(t) * (1 - bk) + C(t - LOOP / 16) * bk) * (.97 - .1 * np.clip((yy - ftop) / 40, 0, 1))[..., None]; w = (np.clip(yy - ftop + .5, 0, 1) * np.clip(surf + 2 - yy + .5, 0, 1))[..., None]; pic = pic * (1 - w) + F * w
        cov = a.copy()
        # foam swells over the edge and runs down the outside
        over = np.clip((t - T + .1) / .5, 0, 1) * np.interp(t, [0, 3.5, 5], [1, 1, .7]); head = np.where(cols < Y0 + 20, cols, 999) - over * (5 + 4 * G1(np.sin(X / 9 + k[4]) + np.sin(X / 4.7 + k[5]), 2)) ; f = np.clip(yy - head, 0, 1) * (yy < np.where(cols < 900, cols + 14, 0)) * (over > 0)
        for x, t0, ln, wd in spill:
            z = cols[x] + ln * np.clip((t - t0) / 1.6, 0, 1) ** .7; 
            if t > t0: f = np.maximum(f, np.clip(wd * (1 - .25 * np.sin((yy - Y0) / 9 + k[0])) - np.hypot(xx - x, np.clip(yy - z, 0, None)), 0, 1) * (yy > cols[x] - 2))
        f3 = f[..., None]; pic = pic * (1 - f3) + F * f3; cov = np.maximum(cov, f); out.append(np.dstack([pic.clip(0, 1), cov]))
    return np.stack(out), np.dstack([glass, a])
r = np.random.default_rng(3); b = np.zeros((514, 432, 3)); Y, X = np.mgrid[:514, :432]
for _ in range(26):
    x, y, q = r.uniform(0, 432), r.uniform(0, 514) ** 1, r.uniform(16, 42); b += np.clip(q - np.hypot(X - x, Y - y), 0, 3)[..., None] / 3 * np.array([.07, .032, .008]) * r.uniform(.3, 1)
b = G(b, (5, 5, 0)) + np.array([.022, .011, .004])
if __name__ == '__main__': film('beer-digits', render, b, ['1009', '1247', '2358'], shape=shape)
