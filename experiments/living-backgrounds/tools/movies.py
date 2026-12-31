"""Film-like movies: a photo-like scene with light that moves in it. Same rule as scenes.py: every branch starts and ends on the hub picture."""
import numpy as np, scenes
from PIL import Image
W, H, SW, SH = 432, 480, 432, 514
X, Y = np.meshgrid((np.arange(W) + .5), (np.arange(H) + .5) * SH / H); TAU = 2 * np.pi; sm = scenes.smooth
def photo(n, box=None):
    i = Image.open(f'art/{n}.png').convert('RGB'); k = i.width / SW
    if box: i = i.crop(tuple(v * k for v in box))
    return np.asarray(i.resize((W, H), Image.LANCZOS)).astype(float) / 255
def small(p): p = np.clip(p, 0, 1) ** 1; return (p[::2] + p[1::2]) * 127.5  # to the 240 rows of the format
class Noise:
    def __init__(s, seed, n, kx, ky, rise, wander=1.2):
        r = np.random.default_rng(seed); s.kx = r.uniform(*kx, n) * r.choice([-1, 1], n) * TAU / SW; j = np.round(r.uniform(*ky, n)); s.ky = j * TAU / SH
        s.turn = j * rise + r.integers(-1, 2, n); s.ph = r.uniform(0, TAU, n); s.amp = 1 / np.hypot(s.kx * SW / TAU, j * .8) ** .8; s.amp /= np.sqrt((s.amp ** 2).sum() / 2); s.n = n; s.w = wander
    def at(s, t, b):
        r = np.random.default_rng(500 + b * 31 + s.n); p = s.ph + s.turn * TAU * t + np.sin(np.pi * t) ** 2 * r.uniform(-1, 1, s.n) * s.w * np.pi
        return ((np.exp(1j * np.outer(Y[:, 0], s.ky)) * (s.amp * np.exp(1j * p))) @ np.exp(1j * np.outer(s.kx, X[0]))).real
def bend(f, x, y): return f[np.clip((y * H / SH).astype(int), 0, H - 1), np.clip(x.astype(int), 0, W - 1)]
def wave(seed, t, b, n=5):  # a flicker that comes back
    r = np.random.default_rng(seed); q = np.random.default_rng(seed + 9 + b); k = np.arange(1, n + 1) * 2; return (np.sin(TAU * k * t + r.uniform(0, TAU, n) + np.sin(np.pi * t) ** 2 * q.uniform(-3, 3, n)) / np.sqrt(k)).sum() / 1.6

def footage(name, w, h, vf='null'):
    import subprocess
    d = subprocess.run(['ffmpeg', '-v', 'error', '-i', f'footage/{name}.mp4', '-vf', f'{vf},scale={w}:{h}', '-pix_fmt', 'rgb24', '-f', 'rawvideo', '-'], capture_output=True).stdout
    return np.frombuffer(d, 'uint8').reshape(-1, h, w, 3)
class Hearth:
    """Real flames (Mixkit 52313, black behind them) added to the fireplace as light. Two layers of the clip, each its own way round.
    Film never comes back to a picture by itself: a branch leaves the hub's own movement and returns to it with a short blend."""
    fps, frames, branches, calls, ahead = 20, 72, 6, 235, 4
    STEP, BLEND = 1.35, 10  # the clip is slow motion
    HUB = (150, 0, 60, 1)
    PLAN = [(4, 0, 190, 1), (196, 1, 40, 0), (90, 0, 0, 0), (30, 1, 150, 0), (200, 0, 100, 1), (120, 1, 205, 1)]
    def __init__(s):
        s.bg = photo('hearth', (30, 70, 402, 512)); s.w, s.h = 330, 270; s.f = footage('flames', s.w, s.h, 'gblur=sigma=5:sigmaV=9'); s.x0 = 212 - s.w // 2; s.y0 = 142
        yy = np.arange(s.h) / s.h; xx = np.abs(np.arange(s.w) / s.w * 2 - 1)
        s.cut = (np.clip(1 - yy, 0, 1)[:, None] ** 1.6 * .85 + xx[None] ** 2.5 * .75)[..., None]; s.foot = (1 - .8 * sm(.86, 1, yy))[:, None, None]
        s.logs = None
    def pic(s, i, flip):
        i = np.clip(i, 0, len(s.f) - 1.001); a = int(i); q = i - a; p = s.f[a] * (1 - q) + s.f[a + 1] * q; return (p[:, ::-1] if flip else p) / 255
    def both(s, plan, n): a, fa, b, fb = plan; return np.maximum(s.pic(a + n * s.STEP, fa), .6 * s.pic(b + n * s.STEP, fb))
    def frame(s, t, b):
        n = t * s.frames; N = s.frames; B = s.BLEND; go, end = sm(0, B, n), sm(N - B, N, n)
        v = 0
        if t <= 0 or t >= 1: v = s.both(s.HUB, n if t <= 0 else n - N)
        else:
            v = s.both(s.PLAN[b], n)
            if go < 1: v = v * go + s.both(s.HUB, n) * (1 - go)
            if end > 0: v = v * (1 - end) + s.both(s.HUB, n - N) * end
        v = np.clip(v - s.cut, 0, 1) * s.foot * 1.25; v = np.clip(v, 0, 1) ** (1 if type(s) is Fire else np.array([.85, 1.2, 1.9])); fire = np.zeros((H, W, 3)); fire[s.y0:s.y0 + s.h, s.x0:s.x0 + s.w] = v
        k, cx, side = 1.0, 212, 0  # steady: light that flickers on the stones takes the rectangles from the flames
        glow = np.exp(-(((X - cx - side * 90) / 190) ** 2 + ((Y - 330) / 190) ** 2)); lit = s.bg * (1 + 2.3 * k * glow[..., None] * np.array([1.25, .72, .38])) + .035 * k * glow[..., None] * np.array([1, .38, .1])
        front = sm(385, 425, Y)[..., None] * (0 if type(s) is Fire else .92)  # the logs stand in front of the feet of the flames
        return small(1 - (1 - np.clip(lit, 0, 1)) * (1 - fire * (1 - front)))

class Fire(Hearth):
    """The same fireplace with flames of our own (tools/flames.py): this one ships with Dialcraft."""
    STEP, BLEND, calls = 1.0, 10, 235
    HUB = (120, 0, 300, 1, 40)
    PLAN = [(10, 0, 200, 1, 330), (205, 1, 30, 0, 120), (300, 0, 100, 0, 220), (60, 1, 320, 1, 180), (250, 0, 150, 1, 10), (150, 1, 240, 0, 290)]
    def __init__(s): super().__init__(); s.f = np.load('build/flames.npy'); s.foot = 1
    def layer(s, i, flip, dx, k):
        i = np.clip(i, 0, len(s.f) - 1.001); a = int(i); q = i - a; p = (s.f[a] * (1 - q) + s.f[a + 1] * q) / 255; p = p[:, ::-1] if flip else p; p = np.roll(p, dx, 1) * sm(0, 70, np.arange(s.h))[:, None]
        if k < 1: h = int(s.h * k); z = np.zeros_like(p); z[s.h - h:] = np.asarray(Image.fromarray(p.astype('float32')).resize((s.w, h), Image.BILINEAR)); p = z
        return p
    def both(s, plan, n):
        a, fa, b, fb, c = plan; n = n * s.STEP; v = np.maximum(np.maximum(s.layer(a + n, fa, -8, 1), s.layer(b + n, fb, -58, .74)), s.layer(c + n, 1 - fb, 46, .82)) * (1 - sm(215, 262, np.arange(s.h)))[:, None]
        return np.stack([np.clip(1.5 * v, 0, 1) ** .9, 1.02 * v ** 1.75, .5 * v ** 3.6], -1)
    cut = property(lambda s: 0, lambda s, v: None)

class Lamp:
    fps, frames, branches, calls, ahead = 20, 180, 4, 215, 8
    BOX = (70, 22, 380, 391)
    def __init__(s):
        s.bg = photo('lamp', (65, 20, 385, 500 - 100 + 20 + 0)) if 0 else photo('lamp', (48, 22, 402, 443)); k = SW / 354; s.k = k
        fx = lambda x: (x - 48) * k; fy = lambda y: (y - 22) * SH / 421; s.top, s.bot = fy(97), fy(416); q = (Y - s.top) / (s.bot - s.top); s.q = q
        s.l = fx(185 + (167 - 185) * q); s.r = fx(249 + (273 - 249) * q); s.mid = (s.l + s.r) / 2; s.half = (s.r - s.l) / 2; s.u = (X - s.mid) / s.half
        s.mask = sm(1, .95, np.abs(s.u)) * sm(0, .012, q) * sm(1.0, .985, q)
        r = np.random.default_rng(21); n = s.n = 8; s.rad = np.array([33, 29, 26, 22, 19, 16, 13, 11.]); s.yy = np.array([.8, .5, .22, .62, .36, .1, .7, .3]); s.ay = r.uniform(.12, .3, n); s.xx = r.uniform(-.4, .4, n); s.p = r.uniform(0, TAU, n); s.p2 = r.uniform(0, TAU, n)
    def frame(s, t, b):
        r = np.random.default_rng(70 + b); w = np.sin(np.pi * t) ** 2; ey, ex, er = r.uniform(-.3, .3, s.n), r.uniform(-.35, .35, s.n), r.uniform(-.2, .2, s.n); f = np.zeros_like(X)
        for i in range(s.n):
            y = np.clip(s.yy[i] + s.ay[i] * np.sin(TAU * t + s.p[i]) + w * ey[i], .03, .97); hw = 40 + 26 * y; x = SW / 2 + 2 + np.clip(s.xx[i] + .2 * np.sin(TAU * t + s.p2[i]) + w * ex[i], -.55, .55) * hw
            q = s.rad[i] * (1 + w * er[i]); st = 1 + .22 * np.cos(TAU * t + s.p[i]); f += q * q / ((X - x) ** 2 * st + (Y - s.top - y * (s.bot - s.top)) ** 2 / st + 30)
        f += 1.7 * np.exp(-(s.bot + 6 - Y) / 17) * (1 + .2 * np.sin(X / 24 + TAU * t)) + 1.2 * np.exp(-(Y - s.top + 6) / 11)
        z = np.sqrt(np.clip(1 - 1 / np.maximum(f, 1), 0, 1)); gy, gx = np.gradient(z * 34); L = np.sqrt(gx ** 2 + gy ** 2 + 1); nx, ny, nz = -gx / L, -gy / L, 1 / L
        heat = .35 + .65 * np.clip(s.q, 0, 1); under = np.clip(ny * .85 + .35 * nz, 0, 1); rim = (1 - nz) ** 2
        body = np.stack([.86 + .3 * under, .16 + .5 * under * heat + .16 * heat * nz, .22 + .1 * under + .3 * rim], -1) * (.6 + .5 * heat)[..., None]
        body += (np.clip(nx * -.45 + ny * -.5 + nz * .74, 0, 1) ** 26 * .45)[..., None]
        near = np.clip(f, 0, 1) ** 2.5; dark = 1 - .45 * np.abs(s.u.clip(-1, 1)) ** 3; liquid = s.bg * (.5 + .3 * s.q.clip(0, 1))[..., None] + near[..., None] * np.array([.42, .05, .12])
        e = sm(.96, 1.05, f)[..., None]; inside = (liquid * (1 - e) + body * e) * dark[..., None]
        return small(s.bg * (1 - s.mask[..., None]) + inside * s.mask[..., None])

def drift(f, at):
    """Where the ground of every picture is against picture `at`, in points (x, y): phase correlation of rows that do not move, smoothed over time."""
    def spec(p): p = p.mean(-1); p = p - p.mean(); w = np.hanning(p.shape[0])[:, None] * np.hanning(p.shape[1])[None]; return np.fft.fft2(p * w)
    a = spec(f[at].astype(float)); ks = np.arange(0, len(f), 6); out = []
    for k in ks:
        q = spec(f[k].astype(float)) * np.conj(a); c = np.fft.ifft2(q / np.maximum(np.abs(q), 1e-9)).real; h, w = c.shape; c = c + .5 * (np.roll(c, 1, 0) + np.roll(c, -1, 0) + np.roll(c, 1, 1) + np.roll(c, -1, 1))
        y, x = np.unravel_index(c.argmax(), c.shape); g = c[np.ix_([(y + i) % h for i in (-1, 0, 1)], [(x + i) % w for i in (-1, 0, 1)])].clip(0); g = g / g.sum(); d = np.array([-1, 0, 1])
        out.append((((x + (g.sum(0) * d).sum()) + w / 2) % w - w / 2, ((y + (g.sum(1) * d).sum()) + h / 2) % h - h / 2))
    out = np.array(out); T = np.arange(len(f)); return np.stack([np.polyval(np.polyfit(ks, out[:, i], 5), T) for i in (0, 1)], 1), out
def shifted(p, dx, dy):
    ix, iy = int(np.floor(dx)), int(np.floor(dy)); a, b = dx - ix, dy - iy; r = lambda i, j: np.roll(p, (-j, -i), (0, 1)).astype(float); return r(ix, iy) * (1 - a) * (1 - b) + r(ix + 1, iy) * a * (1 - b) + r(ix, iy + 1) * (1 - a) * b + r(ix + 1, iy + 1) * a * b
class Waves:
    """Mixkit 51502. The film calms down by itself: the hub is the calm water of picture HUB, and most branches simply run into it."""
    fps, calls, ahead = 20, 235, 5
    STEP, HUB, IN = 1.4, 306, 22
    FROM = [6, 168, 306]; TO = [306, 306, 364]; WEIGHTS = [3, 2, 2]; branches = 3
    lengths = [round((b - a) / 1.4) for a, b in zip(FROM, TO)]; M = 16
    def __init__(s):
        m = s.M; f = footage('waves', W + 2 * m, H + 2 * m, 'crop=720:857:0:345,hqdn3d=3:2:10:10,gblur=sigma=0.9,eq=saturation=1.3:contrast=1.12:brightness=0.02'); s.d, s.raw = drift(f[:, int(H * .72):], s.HUB)
        s.f = np.stack([np.clip(shifted(p, *d)[m:-m, m:-m], 0, 255).astype('uint8') for p, d in zip(f, s.d)])
    def pic(s, i): i = np.clip(i, 0, len(s.f) - 1.001); a = int(i); q = i - a; return s.f[a] * (1 - q) + s.f[a + 1] * q
    def frame(s, t, b):
        N = s.lengths[b]; n = t * N
        if t <= 0 or t >= 1: return s.half(s.pic(s.HUB + (n if t <= 0 else n - N) * s.STEP))
        v = s.pic(s.FROM[b] + n * (s.TO[b] - s.FROM[b]) / N)
        if s.FROM[b] != s.HUB and n < s.IN + 16:  # the new water comes in from the sea, like a wave
            go = sm(0, s.IN, n - 16 * (Y / SH))[..., None]; v = v * go + s.pic(s.HUB + n * s.STEP) * (1 - go)
        if s.TO[b] != s.HUB and n > N - 16: e = sm(N - 16, N, n); v = v * (1 - e) + s.pic(s.HUB + (n - N) * s.STEP) * e
        return s.half(v)
    def half(s, v):
        """What looks like the hub stays the hub: rocks and still water cost nothing, the waves get all the rectangles."""
        hub = s.f[s.HUB].astype(float); d = np.abs(v - hub).mean(-1).astype('float32')
        near = np.asarray(Image.fromarray(d).resize((W // 9, H // 8), Image.BOX).resize((W, H), Image.BILINEAR)); a = sm(9, 20, near)[..., None]
        return small((hub * (1 - a) + v * a) / 255)

MOVIES = {'waves': Waves, 'hearth': Hearth, 'lamp': Lamp, 'fire': Fire}
