"""Living cells: a few cells in every digit grow, push and divide until the digit is full. Light and grain from the clip, nuclei and dividing are worked out."""
import numpy as np; from scipy.ndimage import gaussian_filter as G, distance_transform_edt as edt, map_coordinates, zoom; from clip import clip; from digits import *; from film import film, SHOW, N as SHOWN, LOOP, OM; N = SHOW(0); from hues import ramp, tone
V = clip('cells', 320, 180, fps=8); g = V.mean(-1); g = G(g, (1, 2, 2)); g = ((g - g.min()) / (np.percentile(g, 99) - g.min())).clip(0, 1); yy, xx = np.mgrid[:CH, :CW].astype(float)
RAMP = np.array([[0, 0, 62, 48], [.3, 4, 120, 82], [.55, 18, 185, 118], [.78, 95, 240, 150], [1, 225, 255, 190]]); col = lambda i: np.stack([np.interp(i, RAMP[:, 0], RAMP[:, j]) / 255 for j in (1, 2, 3)], -1)
STEPS = [(0, .07), (.3, .14), (.55, .34), (.8, .62), (1, .88)]; HUES = [('emerald', 150, 1), ('violet', 282, .9), ('amber', 36, 1.15), ('sea blue', 196, 1), ('rose', 342, .95)]; SH = np.linspace(-1, 1, 7)
COLS = [[ramp(h + 15 * k, h + 15 * k - 10, STEPS, g * (1 + .22 * np.sin(k * 2.2))) for k in SH] for _, h, g in HUES] # seven shades of every hue
def render(c, r, place, g_=0):
    a = shape(c); ins = edt(a > .5); gy, gx = np.gradient(G(ins, 2)); at = lambda f, p: map_coordinates(f, [p[:, 1], p[:, 0]], order=1, mode='nearest'); area = (a > .5).sum(); full = 17.5; end = int(area / (full ** 2 * 2.75)); free = np.argwhere(ins > 15)
    n = max(4, end // 4); p = free[r.integers(len(free))][None, ::-1].astype(float)
    while len(p) < n: d = ((free[:, None, ::-1] - p[None]) ** 2).sum(-1).min(1); q = free[r.choice(np.argsort(d)[-max(5, len(d) // 60):])][::-1]; p = np.vstack([p, q])
    p = p + 0.; R = r.uniform(18, 21, n); size = r.uniform(.78, 1.3, n); goal = 25. * size; shade = r.permutation(np.linspace(-1, 1, n)); due = .1 + r.permutation(np.linspace(0, 1.1, n)); age = np.full(n, 9.); axis = r.uniform(0, 6.3, n); ph = r.uniform(0, 6.3, n); ph2 = r.uniform(0, 6.3, (4,)); out = []; ground = .2 + .07 * g[3][(yy * .7).astype(int), (xx * .7).astype(int)]; off = r.integers(0, 60, 2); H = 4; dt = 1 / 16 / H; pull = np.zeros((0, 2))
    for i in range(N):
        t = i / 16
        if i == SHOWN - 1: home = None
        for _ in range(H if i < SHOWN else 0):
            want = np.zeros_like(p)
            if len(pull): e = pull[:, None] - p[None]; m = np.hypot(e[..., 0], e[..., 1]); j = m.argmin(1); np.add.at(want, j, e[np.arange(len(j)), j] / (m[np.arange(len(j)), j, None] + 1) * 34)
            R += (goal - R) * 2.6 * dt; age += dt; D = p[:, None] - p[None]; L = np.hypot(D[..., 0], D[..., 1]) + 1e-6; np.fill_diagonal(L, 1e9); o = ((R[:, None] + R[None]) * .93 - L).clip(0); F = (D / L[..., None] * o[..., None]).sum(1) * 4.6; k = at(ins, p); push = (np.minimum(R * .8, 20) - k).clip(0, 14); F += np.stack([at(gx, p), at(gy, p)], 1) * push[:, None] * 9; F += 5 * np.stack([np.sin(t * 3 + ph), np.cos(t * 2.6 + ph * 2)], 1); p += (F + want.clip(-70, 70)) * dt
            if t < 4.2:
                for j in np.where(due < t)[0]:
                    if len(p) >= end: due[j] = 99; continue
                    u = np.array([np.cos(axis[j]), np.sin(axis[j])]); p = np.vstack([p, p[j] + u * 4]); p[j] = p[j] - u * 4; s = R[j] * .80; R[j] = s; R = np.append(R, s); sz = np.clip(size[j] * r.uniform(.72, 1.38, 2), .68, 1.42); size[j] = sz[0]; size = np.append(size, sz[1]); w = max(full, goal[j] * .84 / size[j]); goal[j] = min(23, w * sz[0]); goal = np.append(goal, min(23, w * sz[1])); shade = np.append(shade, np.clip(shade[j] + r.normal(0, .45), -1, 1)); due[j] = t + r.uniform(.8, 1.6); due = np.append(due, t + r.uniform(.8, 1.6)); age[j] = 0; age = np.append(age, 0); axis[j] += 1.57 + r.uniform(-.4, .4); axis = np.append(axis, axis[j] + r.uniform(-.5, .5)); ph = np.append(ph, r.uniform(0, 6.3))
        if i == SHOWN: home = p.copy()
        if i >= SHOWN: u = (i - SHOWN + 1) * 2 * np.pi / LOOP; p = home + 1.5 * np.stack([np.sin(u + ph) - np.sin(ph), np.cos(u + ph * 2) - np.cos(ph * 2)], 1); age += 1 / 16
        X = xx + 1.8 * np.sin(yy / 11 + t * OM + ph2[0]) + 1.1 * np.sin(yy / 6 - t * 2 * OM + ph2[1]); Y = yy + 1.8 * np.sin(xx / 12 - t * OM + ph2[2]) + 1.1 * np.sin(xx / 7 + t * 2 * OM + ph2[3])
        d = np.hypot(X[..., None] - p[:, 0], Y[..., None] - p[:, 1]); q = d - R; j = q.argmin(-1); two = np.partition(q, 1, -1) if len(p) > 1 else np.dstack([q, q + 99]); q1, q2 = two[..., 0], two[..., 1]; r1 = R[j]; d1 = np.take_along_axis(d, j[..., None], -1)[..., 0]
        wall = np.minimum(q2 - q1, np.where(1, -q1 * 2 + 4, 0)); inside = np.clip(3.5 - q1, 0, 1); T = g[min(i, SHOWN - 1) // 8 % len(g)][((yy * .8 + off[0]) % 179).astype(int), ((xx * .8 + off[1]) % 319).astype(int)]
        body = .36 + .13 * T + .12 * (d1 / r1).clip(0, 1) ** 2; m = np.clip(1.35 - wall / 3.6, 0, 1); body = np.maximum(body, body * (1 - m) + .80 * m); fresh = np.exp(-age[j] * 2.2); ready = np.clip(1 - (due[j] - t) / .3, 0, 1) * (due[j] < 50)
        nr = r1 * (.34 + .05 * fresh); nu = np.clip((nr - np.hypot(d1, 0)) / 1.6 + .5, 0, 1); halo = np.exp(-(d1 / (nr * 1.9)) ** 2); body = body + .13 * halo * (1 + fresh); body = body * (1 - nu) + nu * (.9 + .1 * np.maximum(fresh, ready))
        hole = np.argwhere((inside < .1) & (a > .5)); pull = hole[r.integers(len(hole), size=min(16, len(hole) // 20 + 1))][:, ::-1].astype(float) if len(hole) > 30 else np.zeros((0, 2)); empty = len(hole) / area
        I = ground * (1 - inside) + body * inside; sh = np.where(inside > .3, np.rint((shade[j] + 1) * 3), 3).astype(int); rgb = np.zeros(a.shape + (3,))
        for k in range(7): m = sh == k; rgb[m] = COLS[g_][k](I[m])
        out.append(np.dstack([rgb, a]))
    print(c, 'empty at the end', round(empty * 100, 1), '%', len(p), 'cells', flush=True); return np.stack(out), out[0]
b = zoom(G(V[10], (5, 5, 0))[:, 80:231], (514 / 180, 432 / 151, 1), order=1)[:514, :432]; b = b.mean(-1, keepdims=True) / .5
if __name__ == '__main__': film('living-cells', render, [b * tone(h, .05) * .5 for _, h, _ in HUES], ['1009', '1247', '2358', '0629', '1930'], shape=shape)
