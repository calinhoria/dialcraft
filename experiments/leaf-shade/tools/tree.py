"""Leaf Shade: a tree that is never seen. Twigs are chains of joints that bend in the wind (damped springs, every one with its own period), leaves hang on
them, turn and flutter. Only their shadow is drawn: near leaves with a narrow soft edge, the far crown as wide soft spots. tree.py -> build/film.npy (tones 0..4)"""
import numpy as np, sys, time; from PIL import Image, ImageDraw; from scipy.ndimage import gaussian_filter as G
W, H, N, FPS, S = 432, 514, 160, 16, 2; SUB = 8; R = np.random.default_rng(11)
class Tree:
    def __init__(t): t.par, t.len, t.rest, t.w, t.z, t.k, t.thick, t.root, t.late = ([] for _ in range(9)); t.leaf = []
    def joint(t, par, ln, rest, per, give, thick, root=None, late=0): # per: own period in s, give: how far the wind bends it (rad)
        for l, v in zip((t.par, t.len, t.rest, t.w, t.z, t.k, t.thick, t.root, t.late), (par, ln, rest, 2 * np.pi / per, .13, give, thick, root, late)): l.append(v)
        return len(t.par) - 1
    def leaves(t, j, at, side, size): t.leaf.append((j, at, side, size, R.uniform(.45, .7), R.uniform(0, 6.28), R.uniform(-.5, .5), R.uniform(.8, 1.15)))
    def twig(t, root, ang, n, step, curve, size, late, kids=True, par=-1, thick=5.):
        for i in range(n):
            par = t.joint(par, step, ang if i == 0 else curve + R.normal(0, .09), 2.1 - .8 * i / n + R.uniform(-.1, .1), .018 + .02 * i / n, max(1.6, thick * (1 - .75 * i / n)), root if i == 0 and root is not None else None, late + i * .05); 
            if i: t.leaves(par, .15 if i % 2 else .5, (-1) ** i, size * (1 - .25 * i / n))
            if kids and i in (1, 3): t.twig(None, (.75 if i == 1 else -.75) + R.normal(0, .1), 3, step * .8, -curve * .6, size * .9, late + i * .05, False, par, thick * .5)
        t.leaves(par, 1, 0, size * .85)
def wind(kind, T):
    """Strength 0..1 over the time; the round of N pictures is its period"""
    u = T / (N / FPS) * 2 * np.pi; w = .30 + .12 * np.sin(u + .4) + .09 * np.sin(2 * u + 2) + .07 * np.sin(3 * u + 4.1) + .05 * np.sin(7 * u + 1) + .03 * np.sin(11 * u)
    if kind == 'gust': x = (T % (N / FPS)) - 3.6; w = w + .62 * np.exp(-np.where(x < 0, x / .45, x / .95) ** 2) * (1 + .3 * np.sin(x * 9))
    return w
def shake(t, kind, extra=None):
    """Angles of all joints and the turn of all leaves for the N pictures. Two rounds are worked out, the second one is kept: it starts as it ends."""
    dt = 1 / FPS / SUB; n = 3 * N * SUB; w0, z, k, late = (np.array(v, float) for v in (t.w, t.z, t.k, t.late)); a = np.zeros(len(w0)); v = a.copy(); out = []
    L = len(t.leaf); lw = np.array([2 * np.pi / l[4] for l in t.leaf]); la = np.zeros((2, L)); lv = la.copy(); ph = np.array([l[5] for l in t.leaf]); ll = np.array([t.late[l[0]] for l in t.leaf]); lo = []
    for i in range(n):
        T = i * dt; f = wind(kind, T - late + 30) - .3
        if extra is not None and i >= 2 * N * SUB: f = f + extra((i - 2 * N * SUB) * dt)
        v += dt * (w0 ** 2 * (k * 3.2 * f - a) - 2 * z * w0 * v); a = a + dt * v
        g = wind(kind, T - ll + 30); u = T / (N / FPS) * 2 * np.pi; buf = np.stack([np.sin(np.round(6 + 5 * (ph / 6.28)) * u * 2 + ph * 3), np.sin(np.round(5 + 6 * (ph / 6.28)) * u * 2 + ph * 5)])
        lv += dt * (lw ** 2 * (np.stack([.5 * (g - .3) + .16 * g * buf[0], .9 * (g - .3) + .65 * g * buf[1]]) - la) - 2 * .18 * lw * lv); la = la + dt * lv
        if i >= 2 * N * SUB and i % SUB == 0: out.append(a.copy()); lo.append(la.copy())
    return np.array(out), np.array(lo)
def pose(t, a):
    p = np.zeros((len(t.par), 2, 2)); g = np.zeros(len(t.par))
    for j, q in enumerate(t.par): g[j] = (g[q] if q >= 0 else 0) + t.rest[j] + a[j]; p[j, 0] = t.root[j] if t.root[j] else p[q, 1]; p[j, 1] = p[j, 0] + t.len[j] * np.array([np.cos(g[j]), np.sin(g[j])])
    return p, g
LX = np.concatenate([np.linspace(0, 1, 12), np.linspace(1, 0, 12)]); LY = np.concatenate([np.sin(np.pi * np.linspace(0, 1, 12) ** .8) ** .9, -np.sin(np.pi * np.linspace(1, 0, 12) ** .8) ** .9])
def draw(t, a, la, bird=None):
    im = Image.new('L', ((W + 80) * S, (H + 80) * S)); d = ImageDraw.Draw(im); p, g = pose(t, a); o = lambda q: [tuple((np.asarray(v) + 40) * S) for v in q]
    for j in range(len(p)): d.line(o(p[j]), 255, int(t.thick[j] * S))
    for i, (j, at, side, size, _, _, turn, droop) in enumerate(t.leaf):
        b = p[j, 0] + (p[j, 1] - p[j, 0]) * at; h = g[j] + side * droop + la[0, i]; r = np.cos(turn + la[1, i]); w = size * .25 * (.28 + .72 * abs(r)); c, s = np.cos(h), np.sin(h); x = LX * size + 5; y = LY * w + 2.2 * np.sin(LX * 3.1) * side
        d.polygon(o(np.stack([b[0] + c * x - s * y, b[1] + s * x + c * y], 1)), 255); d.line(o([b, b + 6 * np.array([c, s])]), 255, 2 * S)
    return np.asarray(im.resize((W + 80, H + 80), Image.BOX), 'float32') / 255, p
