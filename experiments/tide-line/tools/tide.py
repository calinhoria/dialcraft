"""Tide Line: a beach from straight above. Each effect gives (under, overs, which, pictures): the still picture under the canvas (514, 432, 3), the still pictures over it (RGBA), the number of the one that lies over picture t, and the pictures of the canvas; where they are the same as 'under' the canvas has a hole."""
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter as G, label, binary_dilation, binary_erosion, binary_fill_holes, map_coordinates, distance_transform_edt
from scipy.spatial import cKDTree
HH, WW = 514, 432; Y, X = np.mgrid[0:HH, 0:WW].astype(float); e = lambda u: (lambda t: t * t * (3 - 2 * t))(np.clip(u, 0, 1)); C = lambda *v: np.array(v, float)
def load(n): return np.asarray(Image.open(f'art/{n}.png').convert('RGB').resize((WW, HH), Image.LANCZOS)) / 255.
def noise(seed, size): a = G(np.random.default_rng(seed).normal(size=(HH, WW)), size, mode='wrap'); return a / a.std()
def relief(s, k=1., grain=.8):
    """The sand of picture s taken apart: an even ground, and everything drawn in it as shadow (black) and light (pale) with alpha"""
    base = np.broadcast_to(np.median(s[:, 20:412].reshape(-1, 3), 0), s.shape) * (1 + .05 * ((X + Y) / 946 * -2 + 1))[..., None]; r = (s @ C(.3, .59, .11)) / (base @ C(.3, .59, .11)); a = r - 1; near = np.clip(G((a < -.22).astype(float), 5) * 9, 0, 1); a = a * (near * k + (1 - near) * grain)
    dark = np.clip(-a, 0, .8) ; light = np.clip(a / .6, 0, .8); al = np.maximum(dark, light); col = np.where((a < 0)[..., None], C(.16, .07, .02), C(1, .93, .76)); return base, np.dstack([col, al])
def lay(o, r): return o * (1 - r[..., 3:]) + r[..., :3] * r[..., 3:]
def lace(seed=5, size=30): # foam: 1 on the walls between the bubbles, 0 in the middle of a bubble
    r = np.random.default_rng(seed); out = []; wx, wy = noise(seed + 1, 14) * 4, noise(seed + 2, 14) * 4
    for z in (size, size * .5):
        g = np.mgrid[-2:HH / z + 2, -2:WW / z + 2].reshape(2, -1).T; p = (g + r.uniform(-.45, .45, g.shape)) * z; d, _ = cKDTree(p).query(np.dstack([Y + wy, X + wx]).reshape(-1, 2), 2); out.append((1 - np.clip((d[:, 1] - d[:, 0]) / (z * .62), 0, 1)).reshape(HH, WW))
    L = np.maximum(out[0], out[1] * (.5 + .1 * noise(seed + 3, 20).clip(-2, 2))); L = G(L, 1.8); return np.clip(L / np.quantile(L, .995), 0, .94) - .26 * np.clip(noise(seed + 4, 17) + .3, 0, 1.6)
FOAM, FOAM2 = C(1, 1, .97), C(.87, .87, .80); SEA = [(0, C(.67, .82, .67)), (62, C(.33, .69, .63)), (165, C(.07, .54, .55)), (265, C(0, .42, .48))]; WET = C(.73, .53, .33)
class Sea:
    """The sheet of water. step(reach): one picture further, the water reaches so far from the corner"""
    def __init__(s, base, seed=5, tau=6.5, sea=SEA, wet=WET, light=True, A=57, top=44): s.S, s.V, s.top = (WW - X) * np.cos(np.radians(A)) + (HH - Y) * np.sin(np.radians(A)), (WW - X) * np.sin(np.radians(A)) - (HH - Y) * np.cos(np.radians(A)), top; s.base, s.L, s.tau, s.sea, s.wet, s.light = base, lace(seed), tau, sea, wet, light; s.h = np.zeros((HH, WW)); s.w = np.full((HH, WW), 99.); s.n = noise(seed + 9, 22) * 9; s.d = None; s.t = 0; r = np.random.default_rng(seed + 20); s.gl = [(r.uniform(0, WW), r.uniform(0, 400), r.uniform(12, 24), int(r.integers(0, 30)), int(r.integers(20, 34))) for _ in range(34)]
    def step(s, reach):
        v = s.V; t = s.t; f = reach + 20 * np.sin(v / 58 + t / 19) + 9 * np.sin(v / 23 - t / 13 + 1) + 4 * np.sin(v / 9.5 + t / 9); d = np.minimum(f - s.S, (Y - s.top - 5 * np.sin(X / 31 + t / 9) - 3 * np.sin(X / 12 - t / 7)) * 1.6) + s.n * .45; s.h *= np.exp(-1 / s.tau); s.w += 1
        if s.d is not None: new = (d > 0) & (s.d <= 0); s.h[new] = 1.25; gone = (d <= 0) & (s.d > 0); s.h[gone] = np.maximum(s.h[gone], .52)
        s.h = np.maximum(s.h, 1.2 * np.exp(-np.abs(d - 5) / 5) * (d > 0)); s.w[d > 0] = 0; s.d = d; s.t += 1; o = s.base.copy(); z = d + s.n
        if s.wet is not None: o[(s.w < 13 + s.n * .25) & (d <= 0)] = s.wet
        for a, c in s.sea: o[(d > 0) & (z > a if a else True)] = c
        if s.light: # glints
            for g in s.gl:
                u = (t + g[3]) % g[4] - 0.; a = np.sin(np.pi * u / 11) if u < 11 else 0; c = int(u < 11 and (t + g[3]) // g[4]) * 97; gx, gy = (g[0] + c) % WW, 60 + (g[1] + c * 1.7) % (HH - 70)
                if a > 0: m = (np.abs(X - gx) / (g[2] * a) + ((Y - gy - 2 * np.sin((X - gx) / 9)) / 3.) ** 2 < 1) & (z > 42); o[m] = np.minimum(o[m] + C(.27, .22, .17), 1)
        k = G(s.L - (1.06 - s.h), 1.); o[k > 0] = FOAM; return o
def tides(n, P): # reach at every picture from [(picture, reach)], slow at the turning points
    o = np.zeros(n)
    for (a, x), (b, y) in zip(P, P[1:]): t = np.arange(max(a, 0), min(b, n)); o[t] = x + (y - x) * e((t - a) / (b - a))
    return o
def swash(n):
    """A thin sheet of sea slides over the lower digits and back, its foam stays behind and bursts"""
    b, r = relief(load('digits')); s = Sea(b); P = tides(n + 20, [(0, 130), (20, 130), (62, 375), (68, 380), (122, 120), (200, 120)]); F = [s.step(v) for v in P]; return b, [r], [0] * n, F[20:]
def wash(n):
    """A wave runs over the whole beach, the digits are washed shallow under it and are deep again when it has gone"""
    b, r = relief(load('digits')); K = [1, .95, .91, .86, .82]; O = [np.dstack([r[..., :3], r[..., 3] * np.where(Y < 42, 1, k)]) for k in K]; s = Sea(b, tau=5.5, A=74, sea=[(0, SEA[0][1]), (70, SEA[1][1]), (300, SEA[2][1])]); P = tides(n + 20, [(0, 60), (20, 60), (66, 610), (74, 620), (122, 50), (200, 50)]); F = [s.step(v) for v in P]
    w = [int(round(4 * (e((t - 30) / 20) * (1 - e((t - 72) / 22))))) for t in range(n)]; return b, O, w, F[20:]

def grooves(th=1.95):
    """Where the digits are dug in, 0..1, the sand between the two rims; one picture for each digit"""
    im = np.asarray(Image.open('art/digits.png').convert('RGB')) / 255.; h, w = im.shape[:2]; l = im @ C(.3, .59, .11); rim = G(im[..., 1] / (im[..., 2] + .05), 4.5) > th; L, k = label(~rim); out = []
    for i in range(1, k + 1):
        m = L == i
        if m.sum() > 9000 and l[m].mean() < .56: m = G(m.astype(float), 5) > .38; out.append(np.asarray(Image.fromarray(G(m.astype('float32'), 1.5)).resize((WW, HH), Image.LANCZOS)).clip(0, 1))
    return sorted(out, key=lambda m: (m * Y).sum() // m.sum() // 200 * 1000 + (m * X).sum() / m.sum())

def route(P, dt, closed=False): # a smooth way through the points, one place every half point, pulled into the middle of the groove
    from scipy.interpolate import splprep, splev
    P = np.array(P, float); P = np.vstack([P, P[:1]]) if closed else P; tck, _ = splprep(P.T, s=0, per=closed); q = np.array(splev(np.linspace(0, 1, 400), tck)).T; gy, gx = np.gradient(G(dt, 2.5))
    for _ in range(60): q += .5 * np.dstack([map_coordinates(gx, q.T[::-1], order=1), map_coordinates(gy, q.T[::-1], order=1)])[0]; q = np.dstack([G(q[:, i], 5, mode='wrap' if closed else 'nearest') for i in (0, 1)])[0] if _ % 6 == 5 else q
    l = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))]); k = np.arange(0, l[-1], .5); return np.dstack([np.interp(k, l, q[:, 0]), np.interp(k, l, q[:, 1])])[0]
def fish(o, m, trail, t, z, body, band): # trail: where the nose was, newest first, a place every half point
    n = len(trail); d = np.gradient(trail, axis=0); d /= np.maximum(np.hypot(*d.T), 1e-6)[:, None]; side = np.dstack([-d[:, 1], d[:, 0]])[0]; u = np.arange(n) / n; way = trail + side * (3.2 * z * u ** 1.6 * np.sin(t * 1.15 - u * 4.2))[:, None]
    r = z * np.where(u < .74, 7.2 * np.sin(np.pi * np.clip(u / .78, 0.03, 1) ** .62) + .4, 1.3 + (u - .74) * 14); a, b = np.floor(way.min(0) - 14).astype(int), np.ceil(way.max(0) + 14).astype(int); ys, xs = slice(max(0, a[1]), b[1]), slice(max(0, a[0]), b[0])
    q = np.dstack([X[ys, xs], Y[ys, xs]]); w = m[ys, xs] > .4; p = o[ys, xs]
    for off, paint in ((C(5, 6), 0), (C(0, 0), 1)):
        e2 = np.hypot(q[..., None, 0] - way[:, 0] - off[0], q[..., None, 1] - way[:, 1] - off[1]) - r; i = e2.argmin(-1); hit = (e2.min(-1) < 0) & w
        if not paint: p[hit] = C(0, .36, .42); continue
        p[hit] = body; v = u[i]; eye = np.hypot(q[..., 0] - way[int(.09 * n), 0], q[..., 1] - way[int(.09 * n), 1]) < 1.7; p[hit & (((v > .2) & (v < .30)) | ((v > .5) & (v < .6)))] = band; p[eye & hit] = C(.05, .05, .1)
def pools(n, film=None, bold=False):
    """Sea water stands in the digits, light plays on the bottom and small fish swim round and round in them"""
    s = load('digits'); g = grooves(); m = np.max(g, 0); dt = distance_transform_edt(m > .5); deep = np.clip(dt / 13, 0, 1)[..., None]; water = C(.20, .74, .70) * (1 - deep) + C(.02, .53, .58) * deep; water = water * (1.04 - .10 * (Y / HH))[..., None]; under = np.where(binary_dilation(m > .02, iterations=3)[..., None], water, s)
    hole = G(m, .5); cast = np.clip(1 - np.roll(G(m, 4.5), (6, 5), (0, 1)), 0, 1) * .62; rim = np.clip(G(m, 2.2) * 2, 0, 1) * (1 - hole); al = 1 - hole * (1 - cast); rgb = s * (1 - .30 * rim)[..., None] * ((1 - hole) / np.maximum(al, 1e-6))[..., None] + C(0, .16, .20) * (hole * cast / np.maximum(al, 1e-6))[..., None]; over = np.dstack([rgb.clip(0, 1), al])
    D = [distance_transform_edt(k > .5) for k in g]; oval = lambda x, y, a, b: [(x + a * np.cos(v), y + b * np.sin(v)) for v in np.linspace(0, 2 * np.pi, 16, endpoint=False)]
    one = [(62, 112), (100, 92), (132, 82), (142, 110), (141, 150), (140, 195), (142, 222), (165, 236), (192, 235)]; nine = [(250, 462), (300, 464), (345, 438), (370, 395), (377, 345), (364, 308), (335, 287), (300, 280), (262, 296), (243, 330), (252, 366), (285, 388), (322, 388)]
    W = [route(one, D[0]), route(oval(300, 152, 70, 85), D[1], True), route(oval(122, 378, 72, 92), D[2], True), route(nine, D[3])]; W[1] = W[1][::-1]
    swim = [(0, 2.7, 60, 1, 0), (1, 3.3, 0, 1.12, 0), (1, 2.6, 470, .8, 1), (2, 3.0, 260, 1.12, 0), (2, 2.4, 700, .8, 1), (3, 3.2, 40, 1.05, 0)]; SKIN = [(C(1, .45, .07), C(1, 1, .93)), (C(1, .87, .2), C(1, 1, .8))]; out = []
    inside = m > .4
    for t in range(n):
        o = under.copy()
        if film is not None:
            v = G(film[t], .7) # the film in four flat steps of light over the depth of the pool
            if bold:
                v = G(film[t], 1.1)
                for lim, col in ((.36, C(.20, .73, .73)), (.56, C(.80, 1, .93))): o[(v > lim) & inside] = col
            else:
                for lim, k in ((.22, .16), (.42, .38), (.66, .68), (.86, .92)): w = (v > lim) & inside; o[w] = (under * (1 - k) + C(.78, 1, .93) * k)[w]
        else: q = np.sin(X / 15 + 1.5 * np.sin(Y / 19 + t / 9) + t / 10) + np.sin(Y / 14 + 1.5 * np.sin(X / 21 - t / 11) - t / 14); q = np.abs(q) / (np.hypot(*np.gradient(q)) + .035); o[(q < 1.7) & inside] = C(.40, .87, .80); o[(q < .8) & inside] = C(.60, .94, .87)
        for k, v, at, z, c in swim:
            w = W[k]; L = len(w); i = at + 2 * v * t + 2 * np.sin(t / 7 + at) * v; ln = int(72 * z); j = (i - np.arange(ln))
            if k in (1, 2): tr = w[(j % L).astype(int)]
            else: j = j % (2 * L - 2); tr = w[np.where(j < L, j, 2 * L - 2 - j).astype(int)] + (np.where(j < L, 1, -1) * 2.5)[:, None] * C(1, 0); tr = np.dstack([G(tr[:, 0], 3, mode='nearest'), G(tr[:, 1], 3, mode='nearest')])[0]
            fish(o, m, tr, t + at, z, *SKIN[c])
        out.append(o)
    return under, [over], [0] * n, out
def footage(n, speed=.75, zoom=.42):
    """Real pool water (Pixabay 263676, stefaniejockschat): how bright the light on the bottom is, 0..1, upright, n pictures"""
    import subprocess; w, h = int(1920 * zoom) // 2 * 2, int(1080 * zoom) // 2 * 2; b = subprocess.run(['ffmpeg', '-v', 'error', '-i', 'footage/263676_small.mp4', '-vf', f'setpts=PTS/{speed},fps=50/3,scale={w}:{h}', '-frames:v', str(n), '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True, check=True).stdout
    f = np.frombuffer(b, 'uint8').reshape(-1, h, w, 3); out = []
    for a in f:
        a = a.transpose(1, 0, 2)[:HH, :WW] / 255.; glint = G((a[..., 0] > .62).astype(float), 5) > .03; g = np.where(glint, np.median(a[..., 1]), a[..., 1]); out.append(g - G(g, 26))
    lo, hi = np.percentile(out[::9], [20, 99.3]); return [np.clip((v - lo) / (hi - lo), 0, 1) for v in out]
def bold(n):
    """C with real water, only its strong light, in two flat colours"""
    return pools(n, footage(n, zoom=.41), True)
def real(n):
    """C with real water: the light of the film plays on the bottom of the pools"""
    under, overs, which, F = pools(n, footage(n)); return under, overs, which, F
def crabby(step, width=64): # a crab of few flat shapes, seen from above: RGBA
    f = 4; w, h = 72, 56; q = Image.new('RGBA', (w * f, h * f)); from PIL import ImageDraw; d = ImageDraw.Draw(q); cx, cy = 36, 33; D, R, O = (170, 34, 17, 255), (238, 51, 34, 255), (255, 136, 68, 255); S = lambda *v: [f * a for a in v]
    for k in range(4):
        for side in (-1, 1): u = np.sin(step * 1.9 + k * 2.2 + (side > 0) * 1.5) * 3.2; x0, y0 = cx + side * 14, cy - 5 + k * 4.5; x1, y1 = cx + side * (24 + (k in (1, 2)) * 2) + u * .6, cy - 8 + k * 6.6; d.line(S(x0, y0, x1, y1, x1 + side * 5 + u * .5, y1 + 6), D, width=f * 3, joint='curve')
    for side in (-1, 1): d.line(S(cx + side * 11, cy - 7, cx + side * 17, cy - 17), D, width=f * 5); x, y = cx + side * 15, cy - 23; d.ellipse(S(x - 7, y - 7, x + 7, y + 6), R); d.polygon(S(x - side * 1, y + 1, x - side * 9, y - 9, x + side * 2, y - 10), (0, 0, 0, 0))
    d.ellipse(S(cx - 18, cy - 11, cx + 18, cy + 12), D); d.ellipse(S(cx - 17, cy - 11, cx + 17, cy + 9), R); d.ellipse(S(cx - 9, cy - 7, cx + 9, cy), O)
    for side in (-1, 1): x = cx + side * 5; d.ellipse(S(x - 3, cy - 16, x + 3, cy - 10), (17, 17, 17, 255))
    p = np.asarray(q.resize((w, h), Image.BOX)) / 255.; o = p.copy(); o[..., 3] = p[..., 3] > .5; o[..., :3] *= o[..., 3:]; return o
def gull(x, y, z, flap): # shadow of a gull that flies to the upper right
    a = np.radians(-38); u, v = ((X - x) * np.cos(a) + (Y - y) * np.sin(a)) / z, np.abs(-(X - x) * np.sin(a) + (Y - y) * np.cos(a)) / z; v = v / (.72 + .28 * flap); mid = np.where(v < 26, 6 * np.sin(v / 26 * np.pi / 2), 6 - (v - 26) * .62); wing = (np.abs(u - mid) < 9.5 * np.clip(1 - v / 64, 0, 1) ** .45) & (v < 64); body = (u / 25) ** 2 + (v / 6) ** 2 < 1; tail = (u < -18) & (u > -34) & (v < (-u - 14) * .42); return wing | body | tail
def crab(n):
    """A crab walks over the beach, the shadow of a gull crosses, then the sea chases the crab home and wipes out its tracks"""
    b, r = relief(load('digits')); s = Sea(b); P = tides(n + 20, [(0, 110), (20, 110), (54, 125), (76, 262), (106, 385), (110, 386), (134, 110), (200, 110)]); F = [s.step(v) for v in P][20:]; out = []; marks = np.zeros((HH, WW), bool); gone = np.zeros((HH, WW), bool); last = -60; SH = C(187, 119, 68) / 255
    KEY = [(0, -45), (16, 95), (22, 95), (44, 290), (55, 290), (58, 276), (82, -50), (999, -50)]; s2 = Sea(b)
    for v in P[:20]: s2.step(v)
    for t in range(n):
        s2.step(P[t + 20]); o = F[t]; x = np.interp(t // 2 * 2, *zip(*KEY)); y = 262 + 5 * np.sin(x / 42); mv = abs(np.interp(t // 2 * 2 + 1, *zip(*KEY)) - x); sea = s2.d > -2; marks &= ~sea
        for k in np.arange(0, 1, .2): # two rows of little holes
            xx = last + (x - last) * k
            if int(xx // 9) != int((xx - (x - last) * .2) // 9) and t < 50: [marks.__setitem__((slice(int(yy), int(yy) + 4), slice(max(0, int(xx)), max(0, int(xx) + 3))), True) for yy in (y + 15 + 2 * (int(xx // 9) % 2), y - 2 + 3 * (int(xx // 9) % 2))]
        last = x; dry = np.abs(o - b).max(-1) < .01; o[marks & dry] = C(.60, .36, .19)
        if 2 <= t < 46: g = gull(-70 + 13.5 * (t - 2), 430 - 9.2 * (t - 2), 1.75, .5 + .5 * np.cos(t / 3.4)); o[g & dry] = SH; o[g & marks & dry] = C(.5, .3, .16)
        if x > -40:
            p = crabby(t // 2 if mv > .5 else t // 8 * .4); h, w = p.shape[:2]; yy, xx = int(round(y - h / 2 - 0)), int(round(x - w / 2)); a, c = max(0, -xx), min(w, WW - xx)
            for dx, dy, sh in ((4, 5, 1), (0, 0, 0)):
                q = o[yy + dy:yy + dy + h, xx + a + dx:xx + c + dx]; pp = p[:, a:a + q.shape[1]]
                if sh: q[(pp[..., 3] > .5)] *= C(.68, .64, .62)
                else: q[:] = q * (1 - pp[..., 3:]) + pp[..., :3]
        out.append(o)
    return b, [r], [0] * n, out
