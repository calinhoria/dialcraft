"""Colour Smoke: two colours of smoke pour into the digits, curl and mix; another pair of colours at every waking."""
import sys, colorsys; from multiprocessing import get_context; from screen import *; from flow import *; from scipy.ndimage import distance_transform_edt as edt
def parts(f): # how bright the smoke is, and which of the two colours it has (0..1)
    a = load(HERE + '/art/smoke.png', f); l = a.max(-1) * .65 + a.mean(-1) * .35; l = ((l - np.percentile(l, 2)) / (np.percentile(l, 99) - np.percentile(l, 2))).clip(0, 1); w = a[..., 0] / (a[..., 0] + a[..., 1] + 1e-3); w = np.clip((w - .18) / .62, 0, 1); return np.dstack([G(l, .8), G(w, 2)]).astype('float32')
T = [parts(0), parts(1)]; h = lambda s: np.array([int(s[i:i + 2], 16) for i in (0, 2, 4)]) / 255
PAIRS = [('00e5e0', '8a4bff', 'ff1f9c'), ('ffb000', 'ff5a3c', 'b02cff'), ('3dff8a', '19c8d8', '2f6bff')]
e = lambda u: (lambda q: q * q * (3 - 2 * q))(np.clip(u, 0, 1))
def glance(a):
    time, seed, pair, side = a; r = np.random.default_rng(seed); m = mask(time); ins = edt(m > .5); P = np.stack([h(c) for c in PAIRS[pair]]); v0, v1, v2 = curl(r, 34), curl(r, 17), curl(r, 24)
    push = np.zeros_like(v0); push[0] = -1.1 ; V = lambda t: (v0 * .85 + v2 * .45 * np.sin(t / 15) + v1 * .22) * np.interp(t, [0, 30, 79], [1.5, 1.1, .9]) + push; S = carried(T, V, N, 26)
    n1 = G(r.normal(size=(514, 432)), 22, mode='wrap'); n1 /= np.abs(n1).max(); far = {'left': xx / 432, 'right': 1 - xx / 432, 'below': 1 - yy / 514}[side] * .75 + .25 * (1 - yy / 514); out = []
    w1 = G(r.normal(size=(514, 432)), 7, mode='wrap'); w1 /= np.abs(w1).max(); near = np.zeros_like(m); top = np.zeros_like(m)
    for x0 in range(432): # smoke leaves only over the upper edge of a digit
        c = m[:, x0] > .5; d = 99.
        for y0 in range(513, -1, -1): d = 0 if c[y0] else d + 1; top[y0, x0] = d
    for i in range(N):
        t = i / 16; l, w = S[i][..., 0], S[i][..., 1]; fill = np.clip((t * 1.55 + .30 - far + n1 * .28 + (l - .5) * .22) * 5, 0, 1); fill = fill if t < 1.1 else np.maximum(fill, e((t - 1.1) / .3)); L = .40 + .70 * l
        c = np.stack([np.interp(w, [0, .5, 1], P[:, k]) for k in range(3)], -1); hi = np.clip((l - .72) * 1.5, 0, .5)[..., None]; c = (c * (1 - hi) + hi) * L[..., None]; dim = P[1] * .5; o = (dim * (1 - fill[..., None]) + c * fill[..., None]) * m[..., None]
        lift = np.clip(1 - top / (34 * e((t - .3) / 1.1) + 1), 0, 1) * (m < .5) * (top > 0) * (top < 90); sway = 5 * np.sin(yy / 9 - t * 3); wisp = R(w1.astype('float32'), yy * .55 + t * 24, xx + sway); u = np.clip((.16 - np.abs(wisp)) / .16, 0, 1) ** 1.5 * lift * .62; u[u < .09] = 0
        out.append(np.maximum(o, c * u[..., None]))
    return np.stack(out).astype('float32').clip(0, 1), m
if __name__ == '__main__':
    J = [('1009', 2, 0, 'left'), ('0836', 5, 1, 'below'), ('2147', 9, 2, 'right')][:int(sys.argv[1]) if len(sys.argv) > 1 else 3]
    with get_context('fork').Pool(3) as p: gl = p.map(glance, J, 1)
    film('smoke', gl, 82)
