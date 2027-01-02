"""Colour smoke: two colours of smoke pour into the digit, curl and mix. Show 0 comes from the left, 1 from the right, 2 from below. The colours are a variable: the movie only knows how bright the smoke is and which of the two colours it has."""
import sys, os, numpy as np; HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.append(HERE + '/../sun-smoke/tools'); import flow as fl
from scipy.ndimage import gaussian_filter as G; from digits import *; from film import film, SHOW, LOOP, back as again; N = SHOW(0); U = np.zeros(3)
def parts():
    a = fl.load(HERE + '/../sun-smoke/art/smoke.png'); l = a.max(-1) * .65 + a.mean(-1) * .35; l = ((l - np.percentile(l, 2)) / (np.percentile(l, 99) - np.percentile(l, 2))).clip(0, 1); w = a[..., 0] / (a[..., 0] + a[..., 1] + 1e-3); return np.dstack([G(l, .8), G(np.clip((w - .18) / .62, 0, 1), 2)]).astype('float32')
TEX = parts(); P = 30; fl.H, fl.W = CH + 2 * P, CW + 2 * P; fl.Y, fl.X = np.mgrid[:fl.H, :fl.W].astype('float32'); h = lambda s: np.array([int(s[i:i + 2], 16) for i in (0, 2, 4)]) / 255
PAIRS = [[h(c) for c in t.split()] for t in ('00e5e0 8a4bff ff1f9c', 'ffb000 ff5a3c b02cff', '3dff8a 19c8d8 4274ff', 'ffdc46 ff8a2c ff2d4a', '8cf0ff 4cb0ff 6a5cff', 'ffe04a 6fe07a 16c6cc')]
DIM = .18 # the digit before the smoke arrives: the middle colour, as bright as dark smoke
def col(k, w, l): # which of the two colours (0..1), how bright (0..1)
    c = np.stack([np.interp(w, [0, .5, 1], [p[i] for p in PAIRS[k]]) for i in range(3)], -1); hi = np.clip((l - .72) * 1.5, 0, .5)[..., None]; return ((c * (1 - hi) + hi) * (.40 + .70 * l)[..., None]).clip(0, 1)
def sets(): w, l, a = (v.ravel() for v in np.meshgrid(np.linspace(0, 1, 25), np.linspace(0, 1, 21), np.linspace(.1, 1, 10), indexing='ij')); return [col(k, w, l) * a[:, None] for k in range(len(PAIRS))]
e = lambda u: (lambda q: q * q * (3 - 2 * q))(np.clip(u, 0, 1)); yy, xx = np.mgrid[:CH, :CW].astype('float32')
def render(c, r, place, g=0, side=0):
    m = shape(c); tex = []
    for k in range(3): y, x = r.integers(0, 514 - fl.H + 1), r.integers(0, 432 - fl.W + 1); t = TEX[:, ::-1] if k % 2 else TEX; tex.append(t[y:y + fl.H, x:x + fl.W].copy())
    v0, v1, v2 = fl.curl(r, 30), fl.curl(r, 16), fl.curl(r, 22); push = np.zeros_like(v0); push[0] = -1.1; S = fl.carried(tex, lambda t: (v0 * .85 + v2 * .45 * np.sin(t / 15) + v1 * .22) * np.interp(t, [0, 24, 79], [1.5, 1.1, .9]) + push, N, 26)[:, P:-P, P:-P]
    n1 = G(r.normal(size=(CH, CW)), 18, mode='wrap'); n1 /= np.abs(n1).max(); far = [(xx - X0) / DW, 1 - (xx - X0) / DW, 1 - (yy - Y0) / DH][side] * .78 + .22 * (1 - (yy - Y0) / DH)
    out = []; dim = col(g, np.float64(.5), np.float64(DIM)).reshape(3)
    for i in range(N):
        t = i / 16; l, w = S[i][..., 0], S[i][..., 1]; f = np.clip((t * 1.7 + .12 - far + n1 * .25 + (l - .5) * .22) * 5, 0, 1); f = f if t < .85 else np.maximum(f, e((t - .85) / .25)); k = col(g, w, l); inside = dim * (1 - f[..., None]) + k * f[..., None]
        o = np.dstack([inside, m]); b = again(i); out.append(o if not b else o * (1 - b) + out[i - LOOP] * b)
    return np.stack(out), np.dstack([np.broadcast_to(dim, (CH, CW, 3)), m])
if __name__ == '__main__': film('smoke', render, [np.zeros((514, 432, 3))] * 6, ['1009'] * 6, shape=shape)
