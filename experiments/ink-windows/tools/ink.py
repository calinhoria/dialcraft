"""Four movements of ink, each gives n pictures (462, 352, 3) of 0..1: the field under the four digits (x 40..392, y 26..488)."""
import numpy as np
from scipy.ndimage import gaussian_filter as G, map_coordinates as M, zoom
from PIL import Image
HH, WW = 462, 352; NAVY = np.array([.02, .03, .13]); BLUE, RED, GOLD = np.array([.03, .25, .95]), np.array([.93, .10, .07]), np.array([1, .64, .03]); Y, X = np.mgrid[0:HH, 0:WW].astype('float32')
def look(D): # densities of the three inks (3, h, w) -> colour with volume, light from the top left
    s = D.sum(0); a = 1 - np.exp(-2.2 * s); D = D ** 4; c = np.einsum('ihw,ic->hwc', D, np.stack([BLUE, RED, GOLD])) / (D.sum(0)[..., None] + 1e-9); h = G(np.sqrt(s), 3.5); gy, gx = np.gradient(h); l = np.clip(.62 + .38 * np.clip(s, 0, 1) + 5 * (gx + gy), .35, 1.35); return np.clip(NAVY * (1 - a[..., None]) + c * (a * l)[..., None], 0, 1)
def curl(seed, size, h=HH, w=WW): r = np.random.default_rng(seed); p = G(r.normal(size=(h, w)), size, mode='wrap'); gy, gx = np.gradient(p); v = np.stack([gx * -1, gy]); return v / np.sqrt((v ** 2).mean()) # (vy, vx)
def billow(n, art='art/ink.png', speed=1.0, half=40):
    """The artwork itself flows: two copies, each carried along by a stream for 2 * half pictures, fading into each other"""
    im = Image.open(art).convert('RGB'); k = max(WW / im.width, HH / im.height); im = im.resize((round(im.width * k) + 1, round(im.height * k) + 1), Image.LANCZOS).crop((0, 0, WW, HH)); a = np.asarray(im) / 255.; src = [a, a[:, ::-1], a[::-1]]; out = []; state = {}
    for t in range(n):
        o = np.zeros((HH, WW, 3)); 
        for c in (t // half, t // half + 1):
            age = t - (c - 1) * half; w = np.sin(np.pi * age / (2 * half)) ** 2
            if w < 1e-4 and age > 0: continue
            if c not in state: v = curl(40 + c, 34) * .75 + curl(80 + c, 15) * .3; v[0] -= .35; state[c] = [v * speed, np.stack([Y, X]), 0]
            s = state[c]
            while s[2] < age: p = s[1]; b = np.stack([Y - s[0][0], X - s[0][1]]); s[1] = np.stack([M(p[i], b, order=1, mode='nearest') for i in (0, 1)]); s[2] += 1
            o += w * np.stack([M(src[c % 3][..., i], s[1], order=1, mode='reflect') for i in range(3)], -1)
        out.append(o)
    return out
class Tank: # a small fluid: speed at half size, the inks at full size
    def __init__(s, seed): s.h, s.w = HH // 2, WW // 2; s.v = np.zeros((2, s.h, s.w)); s.D = np.zeros((3, HH, WW)); ky, kx = np.fft.fftfreq(s.h * 2)[:, None], np.fft.rfftfreq(s.w * 2)[None]; s.k = ky, kx, ky ** 2 + kx ** 2 + 1e-9; s.y, s.x = np.mgrid[0:s.h, 0:s.w].astype(float); s.r = np.random.default_rng(seed); s.t = 0
    def step(s, grow=None, fall=0., swirl=.28, calm=.995):
        v = s.v; b = [s.y - v[0], s.x - v[1]]; v = np.stack([M(v[i], b, order=1, mode='nearest') for i in (0, 1)]) * calm; d = zoom(s.D.sum(0), .5, order=1)[:s.h, :s.w]; v[0] += fall * np.clip(d, 0, 1.5)
        wz = np.gradient(v[1], axis=0) - np.gradient(v[0], axis=1); e = np.gradient(np.abs(wz)); m = np.sqrt(e[0] ** 2 + e[1] ** 2) + 1e-4; v[0] += swirl * -e[1] / m * wz; v[1] += swirl * e[0] / m * wz # keeps the small curls
        P = np.zeros((2, s.h * 2, s.w * 2)); P[:, :s.h, :s.w] = v; P[:, s.h:, :s.w] = v[:, ::-1] * np.array([-1, 1])[:, None, None]; P[:, :, s.w:] = P[:, :, :s.w][:, :, ::-1] * np.array([1, -1])[:, None, None] # walls
        f = np.fft.rfft2(P); q = (f[0] * s.k[0] + f[1] * s.k[1]) / s.k[2]
        if grow is not None: g = np.zeros((s.h * 2, s.w * 2)); g[:s.h, :s.w] = grow; g[s.h:, :s.w] = grow[::-1]; g[:, s.w:] = g[:, :s.w][:, ::-1]; q = q - np.fft.rfft2(g) / (2j * np.pi * s.k[2])
        s.v = np.fft.irfft2(np.stack([f[0] - s.k[0] * q, f[1] - s.k[1] * q]), s=P.shape[1:])[:, :s.h, :s.w]
        u = np.stack([zoom(c, 2, order=1) * 2 for c in s.v]); s.D = np.clip(np.stack([M(c, [Y - u[0], X - u[1]], order=3, mode='nearest', prefilter=True) for c in s.D]), 0, 2.2) * .999; s.t += 1
def pour(n, seed=4):
    """Ink poured in from above: three streams that fall, roll up and mix"""
    T = Tank(seed); out = []; jets = [(.20, 0), (.52, 2), (.80, 1), (.35, 1), (.68, 0)]
    for t in range(n * 2):
        for j, (x, c) in enumerate(jets):
            if t < j * 7: continue
            x = (x + .05 * np.sin(t / 17 + j * 2)) * WW; g = np.exp(-((X - x) ** 2 + (Y - 4) ** 2) / (2 * 17 ** 2)); T.D[c] = np.maximum(T.D[c], g * 1.5); q = np.exp(-((T.x - x / 2) ** 2 + (T.y - 4) ** 2) / (2 * 8 ** 2)); T.v[0] += q * (3 - T.v[0]) * .6; T.v[1] += q * .5 * np.sin(t / 7 + j)
        T.step(fall=.13, swirl=.4, calm=.998)
        if t % 2: out.append(look(T.D))
    return out
def blossom(n, seed=7):
    """Drops that open like flowers, one after another, each pushes the others aside"""
    T = Tank(seed); out = []; L = [(.27, .22, 0), (.72, .20, 1), (.25, .74, 2), (.74, .75, 0), (.50, .46, 2), (.80, .48, 1), (.18, .46, 1), (.50, .90, 1), (.50, .06, 0), (.28, .25, 2), (.72, .72, 2), (.3, .75, 0), (.7, .25, 0)]
    for t in range(n * 2):
        g = np.zeros((T.h, T.w))
        for j, (x, y, c) in enumerate(L):
            a = t - j * 11
            if not 0 <= a < 60: continue
            x, y = x * WW, y * HH; f = np.sin(np.pi * (a + 1) / 61); an = np.arctan2(Y - y, X - x); R = 17 * (1 + .3 * np.sin(5 * an + j + a / 9) + .25 * np.sin(8 * an + 2 * j - a / 7)); k = np.clip(1.4 - np.hypot(X - x, Y - y) / R, 0, 1); T.D[c] = np.maximum(T.D[c], k * (.75 + .5 * np.sin(a / 5) ** 2)); T.D[[i for i in range(3) if i != c]] *= 1 - k * .8
            q = np.exp(-((T.x - x / 2) ** 2 + (T.y - y / 2) ** 2) / (2 * 7.5 ** 2)); g += q * f * .5
        if t % 6 == 0: T.v += curl(t, 7, T.h, T.w) * .13
        T.step(grow=g, swirl=.5)
        if t % 2: out.append(look(T.D))
    return out
def marble(n, seed=2):
    """Marbling: drops of ink on water, rings in rings, then a comb drawn through them"""
    r = np.random.default_rng(seed); C = [BLUE, GOLD, RED, NAVY * 1.6, BLUE * .55 + .02, np.array([1, .86, .62])]; ops = []; N = 20
    for j in range(N): ops.append(('drop', r.uniform(.1, .9) * WW, r.uniform(.08, .92) * HH, r.uniform(50, 88), C[[0, 2, 1, 3, 0, 2, 1, 4][j % 8]], -44 + j * 4.6, 40))
    for j, (ax, at) in enumerate([('x', .25), ('x', .75), ('y', .3), ('y', .7), ('x', .5)]): ops.append(('comb', ax, at * (WW if ax == 'x' else HH), 62 * (-1) ** j, None, 44 + j * 13, 46))
    out = []; S = 2; yy, xx = np.mgrid[0:HH * S, 0:WW * S].astype('float32') / S; e = lambda u: u * u * (3 - 2 * u)
    for t in range(n):
        x, y = xx + 5 * np.sin(yy / 47 + t / 19), yy + 5 * np.sin(xx / 53 - t / 23); col = np.broadcast_to(NAVY, x.shape + (3,)).copy(); free = np.ones(x.shape, bool)
        for k, a, b, c, h, t0, dur in reversed(ops):
            u = (t - t0) / dur
            if u <= 0: continue
            u = e(min(1, u))
            if k == 'drop': q = (x - a) ** 2 + (y - b) ** 2; rr = (c * u) ** 2; m = free & (q < rr); col[m] = h; free &= ~m; s = np.sqrt(np.clip(1 - rr / np.maximum(q, 1e-3), 0, 1)); x = a + (x - a) * s; y = b + (y - b) * s
            elif a == 'x': y = y - c * u * 26 / (26 + np.abs(x - b))
            else: x = x - c * u * 26 / (26 + np.abs(y - b))
        out.append(col.reshape(HH, S, WW, S, 3).mean((1, 3)))
    return out
LOOP, IN = 192, 44 # pictures of the round (12 s) and of the ink that spreads on waking
def marbled(t, spread=None, seed=11, N=17, S=2):
    """Picture t of a marbling that never ends: N drops, each spreads, is pushed about by the younger ones and closes again; all of it depends on t mod LOOP only. spread 0..1: the ink arrives on the bare ground."""
    r = np.random.default_rng(seed); C = [BLUE, GOLD, RED, GOLD, BLUE, RED, BLUE * .55 + .02, GOLD, np.array([1, .86, .62])]; e = lambda u: u * u * (3 - 2 * u); tau = 2 * np.pi * t / LOOP; drops = []
    golden = [((.5 + .7549 * j) % 1, (.5 + .5698 * j) % 1) for j in range(N)] # spread evenly
    for j, (a, b) in enumerate(golden):
        R = r.uniform(62, 98) * (.55 if j % 9 == 8 else 1); age = (t - j * LOOP / N) % LOOP; u = e(min(1, age / 52)) * e(min(1, (LOOP - age) / 64)); k = 1 if spread is None else e(np.clip(spread * 1.9 - (j * 7 % N) / N * .9, 0, 1)); drops.append((age, (.06 + .88 * a) * WW, (.05 + .9 * b) * HH, R * u * k, C[j % 9]))
    yy, xx = np.mgrid[0:HH * S, 0:WW * S].astype('float32') / S
    x = xx + 13 * np.sin(yy / 41 + tau) + 6 * np.sin(yy / 19 - 2 * tau + 1); y = yy + 13 * np.sin(x / 45 - tau + 2) + 5 * np.sin(x / 21 + tau)
    x = x.astype('float32'); y = y.astype('float32'); col = np.broadcast_to(NAVY.astype('float32'), x.shape + (3,)).copy(); free = np.ones(x.shape, bool)
    for age, a, b, R, h in sorted(drops, key=lambda d: d[0]): # the youngest lies on top
        if R < .5: continue
        q = (x - a) ** 2 + (y - b) ** 2; m = free & (q < R * R); col[m] = h; free &= ~m; s = np.sqrt(np.clip(1 - R * R / np.maximum(q, 1e-3), 0, 1)); x = a + (x - a) * s; y = b + (y - b) * s
    return col.reshape(HH, S, WW, S, 3).mean((1, 3))
