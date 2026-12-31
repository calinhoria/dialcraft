"""The moving pictures, made of arithmetic. A scene is a set of branches: every branch starts and ends on the same picture (the hub) and
passes it at the same speed, so any branch can follow any other. How: all motion is a whole number of turns a branch, plus excursions of
its own that are weighed with sin^2, which is 0 and flat at both ends."""
import numpy as np
W, H, SW, SH = 432, 240, 432, 514  # the grid of the format, and the screen it is stretched to
X, Y = np.meshgrid((np.arange(W) + .5) * SW / W, (np.arange(H) + .5) * SH / H)
TAU = 2 * np.pi
hexs = lambda *c: np.array([[int(h[i:i + 2], 16) for i in (0, 2, 4)] for h in c], float)
def ramp(v, stops, colours):
    v = np.clip(v, 0, 1); return np.stack([np.interp(v, stops, colours[:, k]) for k in range(3)], -1)
def smooth(a, b, x): x = np.clip((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)

class Field:
    """Soft noise that repeats after a branch: waves, each turning a whole number of times. rise: how many heights it climbs meanwhile."""
    def __init__(s, seed, n, lo, hi, rise, height, wander=1.5):
        r = np.random.default_rng(seed); k = np.exp(r.uniform(np.log(lo), np.log(hi), n)); a = r.uniform(0, TAU, n)
        s.kx = k * np.cos(a) * TAU / SW; s.jy = np.round(k * np.sin(a) * height / SH); s.ky = s.jy * TAU / height
        s.turn = s.jy * rise + r.integers(-1, 2, n); s.ph = r.uniform(0, TAU, n); s.amp = k ** -.9; s.amp /= np.sqrt((s.amp ** 2).sum() / 2); s.w = wander; s.n = n
    def at(s, t, branch):
        r = np.random.default_rng(1000 + branch * 77); e = np.sin(np.pi * t) ** 2 * r.uniform(-1, 1, s.n) * s.w * TAU / 2
        p = s.ph + s.turn * TAU * t + e
        return ((np.exp(1j * np.outer(Y[:, 0], s.ky)) * (s.amp * np.exp(1j * p))) @ np.exp(1j * np.outer(s.kx, X[0]))).real
def look(f, x, y):  # f where the picture is bent to
    i = np.clip(np.rint(x * W / SW - .5).astype(int), 0, W - 1); j = np.clip(np.rint(y * H / SH - .5).astype(int), 0, H - 1); return f[j, i]

class Fire:
    fps, frames, branches, calls, ahead = 20, 60, 6, 270, 3
    ramps = {'fire': hexs('050203', '1c0506', '5a0d0a', 'a81f0c', 'e8520f', 'ff9a1f', 'ffd257', 'fff3c4'), 'blue': hexs('020308', '040a22', '0a1f5e', '1246b0', '1f83ea', '4fc0ff', 'a5e6ff', 'f0fbff'),
             'green': hexs('020503', '04190d', '0a4a22', '138a35', '3fca48', '96ec5a', 'd6fb9a', 'faffe6'), 'violet': hexs('050208', '18062a', '45106c', '8a1f9c', 'd13fae', 'ff7bb0', 'ffbcc6', 'fff0ee')}
    stops = [0, .14, .3, .45, .6, .75, .89, 1]
    def __init__(s): s.a = Field(3, 40, 1.3, 4.6, 1, 440); s.b = Field(5, 24, .8, 2.6, 1, 514); s.levels = 7
    def heat(s, t, b):
        h = 1 - Y / SH; wx = s.b.at(t, b); f = look(s.a.at(t, b), np.clip(X + wx * 26 * (.3 + h), 0, SW - 1), Y + 10 * wx)
        tongues = .5 + .5 * np.cos((X - 216 + wx * 34 * h) / 432 * TAU * 2.5)
        v = 1.06 - h * (1.85 - .5 * tongues) + f * .2 * (.4 + 1.3 * h) - .5 * np.abs((X - 216) / 216) ** 3 * (.5 + h)
        return np.clip(v, 0, 1)
    def frame(s, t, b): v = s.heat(t, b); q = v * s.levels; v = (np.floor(q) + smooth(.86, 1, q - np.floor(q))) / s.levels; return ramp(v, s.stops, s.ramps['fire'])
    def palettes(s, pal):
        v = np.linspace(0, 1, 600); base = ramp(v, s.stops, s.ramps['fire']); i = ((pal[:, None] - base) ** 2).sum(-1).argmin(1)
        return [pal] + [ramp(v[i], s.stops, s.ramps[k]) for k in ('blue', 'green', 'violet')]

def hue(pal, deg):
    a = np.radians(deg); c, z = np.cos(a), np.sin(a); L = np.array([.299, .587, .114]); U = np.array([[.701, -.587, -.114], [-.299, .413, -.114], [-.3, -.588, .886]]); V = np.array([[.168, .33, -.497], [-.328, .035, .292], [1.25, -1.05, -.203]])
    return np.clip(pal @ (L[None] + c * U + z * V).T, 0, 255)

class Lava:
    fps, frames, branches, calls, ahead = 20, 160, 4, 200, 10
    def __init__(s):
        r = np.random.default_rng(11); n = s.n = 8
        s.r = np.array([58, 50, 44, 38, 33, 28, 24, 20.]); s.x = np.array([150, 285, 215, 110, 330, 240, 170, 300.]); s.y = np.array([420, 300, 130, 230, 150, 380, 330, 60.])
        s.ay = r.uniform(70, 150, n); s.ax = r.uniform(8, 26, n); s.py = r.uniform(0, TAU, n); s.px = r.uniform(0, TAU, n)
    def frame(s, t, b):
        r = np.random.default_rng(50 + b); w = np.sin(np.pi * t) ** 2; ex, ey, er = r.uniform(-90, 90, s.n), r.uniform(-170, 170, s.n), r.uniform(-.22, .22, s.n)
        f = np.zeros_like(X)
        for i in range(s.n):
            x = s.x[i] + s.ax[i] * np.sin(TAU * t + s.px[i]) + w * ex[i]; y = s.y[i] + s.ay[i] * np.sin(TAU * t + s.py[i]) + w * ey[i]; q = s.r[i] * (1 + w * er[i])
            y = np.clip(y, 10, 520); f += q * q / ((X - x) ** 2 + ((Y - y) * .92) ** 2 + 60)
        f += 1.5 * np.exp(-(SH + 6 - Y) / 26) * (1 + .15 * np.sin(X / 60 + TAU * t)) + 1.1 * np.exp(-(Y + 18) / 20)
        h = Y / SH; back = ramp(np.floor(h * 14) / 14, [0, .55, 1], hexs('1b0b3a', '4a1259', '96235c'))
        v = np.clip((f - 1) / 2.6, 0, 1); body = ramp(np.floor(v ** .7 * 7) / 7 * .55 + h * .45, [0, .35, .7, 1], hexs('ff3d7f', 'ff6a4d', 'ffa53a', 'ffe27a'))
        glow = smooth(.62, 1, f)[..., None]; glow = np.floor(glow * 4) / 4
        return np.where((f >= 1)[..., None], body, back + glow * 26 * np.array([1.2, .5, .7]))
    def palettes(s, pal): return [pal] + [hue(pal, d) for d in (35, 70, 130)]

class Blob:
    fps, frames, branches, calls, ahead = 20, 140, 4, 215, 8
    def frame(s, t, b):
        r = np.random.default_rng(90 + b); w = np.sin(np.pi * t) ** 2; e = r.uniform(-1, 1, 12) * w
        x, y = X - 216 - 16 * np.sin(TAU * t) - 26 * e[0], Y - 262 - 14 * np.cos(TAU * t) - 26 * e[1]; a = np.arctan2(y, x); d = np.hypot(x, y)
        R = 148 * (1 + .1 * np.sin(2 * a + TAU * t + 1 + 2 * e[2]) + .075 * np.sin(3 * a - TAU * t + 2 * e[3]) + .045 * np.sin(4 * a + TAU * 2 * t + 2 * e[4]) + .06 * e[5])
        q = d / R; z = np.sqrt(np.clip(1 - q * q, 0, 1))
        m = .5 + .5 * np.sin(x / 95 + 1.1 * np.sin(y / 80 + TAU * t + 2 * e[6]) + TAU * t + 2 * e[7]); n = .5 + .5 * np.sin(y / 85 - 1.2 * np.sin(x / 90 - TAU * t + 2 * e[8]) + 2 * e[9])
        L = 11; m, n = np.round(m * L) / L, np.round(n * L) / L
        c = ramp(.62 * m + .38 * n, [.05, .3, .5, .7, .95], hexs('19c8ff', '4a4dff', 'a52bff', 'ff3f9e', 'ff9b4a'))
        c = c * (.55 + .5 * (np.round(z * 6) / 6))[..., None]
        return np.where((q < 1)[..., None], np.clip(c, 0, 255), hexs('04040a')[0])
    def palettes(s, pal): return [pal] + [hue(pal, d) for d in (45, -45, -95)]
SCENES = {'lava': Lava, 'blob': Blob}
