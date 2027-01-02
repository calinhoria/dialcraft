"""Night Shift: effects over the houses. Each gives (plate, pictures): the still picture of the whole screen (514, 432, 3) and n pictures of it, 0..1. Places in the art are in its own points (1150 x 1368)."""
import numpy as np, os
from PIL import Image
from scipy.ndimage import gaussian_filter as G, binary_erosion, binary_dilation, binary_fill_holes, label
K = 432 / 1150; HH, WW = 514, 432; Y, X = np.mgrid[0:HH, 0:WW].astype(float); e = lambda u: (lambda t: t * t * (3 - 2 * t))(np.clip(u, 0, 1))
def load(n): return np.asarray(Image.open(f'art/{n}.png').convert('RGB').resize((WW, HH), Image.LANCZOS)) / 255.
ROOMS = dict(kitchen=(185, 85, 440, 283), ladder=(292, 297, 440, 427), door=(292, 438, 442, 606), plants=(528, 75, 945, 242), climb=(525, 250, 655, 434), cat=(800, 256, 945, 411), table=(522, 443, 730, 618), cello=(741, 424, 945, 618), bed=(165, 740, 530, 888), bath=(155, 902, 284, 1064), books=(422, 905, 545, 1034), sofa=(155, 1076, 545, 1285), dance=(590, 768, 990, 992), stairs=(690, 1003, 990, 1136), desk=(608, 1146, 990, 1288))
NIGHT = np.array([.0, .012, .11])
def houses(s): # all that is not sky; the sky is every large dark blue area, the holes of the digits too
    L, k = label(np.abs(s - s[4, 200]).max(-1) < .13); n = np.bincount(L.ravel()); return ~np.isin(L, [i for i in range(1, k + 1) if n[i] > 500])
def inside(s): return binary_erosion(houses(s), iterations=6) # without the frame
def room(s, n, ins): a, b, c, d = [v * K for v in ROOMS[n]]; m = (X > a) & (X < c) & (Y > b) & (Y < d) & ins; return np.clip(G(m.astype(float), .6) * 1.6 - .3, 0, 1)[..., None]
def dark(s): l = (s @ [.3, .59, .11])[..., None]; return l * np.array([.13, .19, .42]) * .9 + np.array([.01, .02, .09])
def lights(n, art='scene'):
    """The houses wake up: lamps go on one after another, now and then one goes off and another on"""
    s = load(art); ins = inside(s); D = dark(s); M = {k: room(s, k, ins) for k in ROOMS}; names = list(ROOMS); order = ['door', 'sofa', 'cat', 'kitchen', 'dance', 'bed', 'cello', 'climb', 'desk', 'plants', 'table', 'stairs', 'bath', 'ladder', 'books']; on = {k: 5 + i * 3.2 for i, k in enumerate(order)}
    later = [(62, 'bath', 0), (68, 'table', 0), (74, 'bed', 0), (82, 'bath', 1), (86, 'desk', 0), (92, 'table', 1), (98, 'bed', 1), (104, 'desk', 1)]; out = []
    for t in range(n):
        o = s.copy()
        for k in names:
            v = e((t - on[k]) / 2)
            if 0 <= t - on[k] < 4: v = [1, .35, .8, 1][int(t - on[k])] # the lamp flickers once
            for at, kk, to in later:
                if kk == k and t >= at: v = e((t - at) / 2) if to else 1 - e((t - at) / 2)
            if v < 1: o = o * (1 - M[k] * (1 - v)) + D * M[k] * (1 - v)
        out.append(o)
    return s, out
def snow(n, art='scene', seed=3, chimney=(929 * K, 684 * K)):
    """It snows between the houses, snow lies down on the roofs, smoke comes out of the chimney"""
    s = empty() if art == 'empty' else load(art); H = houses(s); r = np.random.default_rng(seed); out = []; top = np.full((WW,), -1)
    air = ~binary_dilation(H, iterations=1); caps = []
    for x in range(WW): # every edge that looks up at the sky with enough air over it
        y = np.flatnonzero(H[1:, x] & ~H[:-1, x]) + 1; caps += [(x, v) for v in y if air[max(0, v - 16):v - 2, x].all() and v > 20]
    cap = np.zeros((HH, WW)); [cap.__setitem__((v, x), 1) for x, v in caps]; L, k = label(binary_dilation(cap > 0, np.ones((7, 3)))); good = {i for i in range(1, k + 1) if (L == i).any(0).sum() > 22}; caps = [(x, v) for x, v in caps if L[v, x] in good]
    width = {}; [width.setdefault(L[v, x], []).append(x) for x, v in caps]; bump = G(r.normal(size=WW), 5) * 5
    F = [dict(x=r.uniform(0, WW), y=r.uniform(-HH, HH), v=r.uniform(1.6, 3.9), p=r.uniform(0, 6)) for _ in range(95)]; P = [dict(t=i * 7.) for i in range(7)]; cx, cy = chimney
    for t in range(n):
        o = s.copy(); h = 7.5 * e(t / 95)
        for x, v in caps:
            w = width[L[v, x]]; m = min(x - min(w), max(w) - x); z = h * min(1, m / 7) ** .5 * (1 + .25 * np.clip(bump[x], -1, 1)); a = int(round(v - z)); o[a:v + 2, x] = [.93, .95, 1]; o[max(a, v):v + 2, x] = [.68, .76, .93]
        for q in P:
            a = (t + q['t']) % 49 / 49; rr = 2 + 7 * a; d = np.hypot(X - cx - 10 * a - 3 * np.sin(a * 7 + q['t']), Y - cy + 52 * a); m = (np.clip(rr - d, 0, 1) * (1 - a) * .75)[..., None] * air[..., None]; o = o * (1 - m) + np.array([.62, .66, .80]) * m
        for f in F:
            y = (f['y'] + f['v'] * t) % (HH + 10) - 5; x = (f['x'] + 7 * np.sin(t / 15 + f['p'])) % WW; z = 2 if f['v'] > 2.5 else 1; a, b = int(y), int(x)
            if 0 <= a < HH - 3 and b < WW - 3 and air[a:a + z + 1, b:b + z + 1].all() and not (o[a + 2, b] > .9).all(): o[a:a + z + (z > 1), b:b + z + (z > 1)] = [.80, .86, 1] if z > 1 else [.45, .52, .75]
        out.append(o)
    return s, out
# ---- with people. Places in the empty houses are in points of the screen: px(x), py(y) take the numbers read off a picture 803 high
px = lambda x: .64 * x + 23.7; py = lambda y: .64 * y
FLATS = dict(kitchen=(88, 52, 236, 166), ladder=(152, 176, 236, 250), door=(150, 259, 238, 356), plants=(290, 52, 520, 136), climb=(272, 146, 345, 255), cat=(429, 140, 522, 240), table=(275, 263, 387, 366), cello=(397, 250, 522, 366), bed=(58, 430, 286, 518), bath=(58, 527, 133, 625), books=(213, 538, 286, 605), sofa=(58, 634, 288, 758), dance=(312, 446, 542, 580), stairs=(350, 588, 546, 664), desk=(320, 672, 546, 760))
def empty():
    im = Image.open('art/empty.png').convert('RGB'); w = round(im.width * HH / im.height); a = np.asarray(im.resize((w, HH), Image.LANCZOS)) / 255.; o = np.broadcast_to(np.median(a[:8].reshape(-1, 3), 0), (HH, WW, 3)).copy(); x = (WW - w) // 2; o[:, x:x + w] = a; f = np.clip(np.minimum(np.arange(w), np.arange(w)[::-1]) / 10, 0, 1)[None, :, None]; o[:, x:x + w] = a * f + o[:, x:x + w] * (1 - f); return o
def sprites(h): # {row: [6 RGBA]}, every row scaled so that its tallest pose has the height h[row]
    a = np.asarray(Image.open('art/people.png').convert('RGB')).astype(float) / 255; ch, cw = a.shape[0] / 5, a.shape[1] / 6; out = []
    for r in range(5):
        row = []
        for c in range(6):
            p = a[round(r * ch):round((r + 1) * ch), round(c * cw):round((c + 1) * cw)]; mag = np.minimum(p[..., 0], p[..., 2]) - p[..., 1]; al = np.clip((.62 - mag) / .35, 0, 1); q = p.copy(); sp = np.clip(mag, 0, 1) * (al < 1); q[..., 0] -= sp * .8; q[..., 2] -= sp * .8
            L, k = label(al > .5); n = np.bincount(L.ravel()); keep = binary_dilation(np.isin(L, [i for i in range(1, k + 1) if n[i] > 300]), iterations=2); al = al * keep; row.append(np.dstack([np.clip(q, 0, 1), al]))
        ys = [np.flatnonzero((s[..., 3] > .5).any(1)) for s in row]; k = h[r] / max(y[-1] - y[0] for y in ys); sm = []
        for s, y in zip(row, ys):
            xs = np.flatnonzero((s[..., 3] > .5).any(0)); s = s[y[0]:y[-1] + 1, max(0, xs[0] - 2):xs[-1] + 3]; pre = np.dstack([s[..., :3] * s[..., 3:], s[..., 3]]); size = (max(1, round(s.shape[1] * k)), max(1, round(s.shape[0] * k))); sm.append(np.dstack([np.asarray(Image.fromarray(pre[..., i].astype('float32')).resize(size, Image.LANCZOS)) for i in range(4)]).clip(0, 1))
        out.append(sm)
    return out
def put(o, s, x, y, clip, flip=False, tone=None, soft=0): # foot in the middle at x, y
    if flip: s = s[:, ::-1]
    h, w = s.shape[:2]; a, b = round(y) - h, round(x - w / 2); m = np.zeros((HH, WW, 4)); y0, x0, y1, x1 = max(0, a), max(0, b), min(HH, a + h), min(WW, b + w)
    if y1 <= y0 or x1 <= x0: return
    m[y0:y1, x0:x1] = s[y0 - a:y1 - a, x0 - b:x1 - b]; m *= clip[..., None]
    if tone is not None: al = G(m[..., 3], soft)[..., None]; o[:] = o * (1 - al * tone[3]) + np.array(tone[:3]) * al * tone[3]
    else: o[:] = o * (1 - m[..., 3:]) + m[..., :3]
def path(t, P): # [(time, x, y)]: place, direction, does it move
    for (a, x0, y0), (b, x1, y1) in zip(P, P[1:]):
        if t < b: u = (t - a) / (b - a); return x0 + (x1 - x0) * u, y0 + (y1 - y0) * u, np.sign(x1 - x0), abs(x1 - x0) + abs(y1 - y0) > 1
    return P[-1][1], P[-1][2], 0, False
WALK = [(0, 78, 752), (34, 176, 752), (66, 262, 612), (74, 262, 612), (100, 190, 735), (120, 90, 752)]; COOK = [(0, 200, 165), (26, 200, 165), (48, 125, 165), (62, 125, 165), (84, 200, 165), (130, 200, 165)]; CAT = [(0, 300, 756), (62, 530, 756), (66, 530, 756), (128, 300, 756)]
def cast(t): # who is where: row of the sheet, pose, x, y, turned, room
    out = []
    for P, r, rm, pace in ((WALK, 0, 'sofa', 2.6), (COOK, 0, 'kitchen', 2.6), (CAT, 3, 'desk', 2.4)): x, y, d, mv = path(t, P); out.append((r, int(t / pace) % 6 if mv else 1, x, y + (0 if not mv or r == 3 else -1.5 * abs(np.sin(t * .6))), d < 0, rm))
    u = .5 - .5 * np.cos(2 * np.pi * t / 84); out.append((1, [1, 2, 4, 5, 4, 2][int(t / 3.2) % 6], 306 + 17 * u, 251 - 66 * u, int(t / 9.6) % 2 == 1, 'climb')); sp = int(t / 2.2) % 6 if t % 60 < 40 else 0
    out.append((2, sp, 484, 579 - 3 * abs(np.sin(t * .7)) * (sp > 0), False, 'dance')); b = np.sin(t / 5.5); out.append((4, int(round(2.5 + 2.5 * b)), 452, 362, False, 'cello')); return out
def inhabitants(n):
    """The people really live there: walk, take the stairs, climb, dance, play, the cat does its round"""
    s = empty(); ins = binary_erosion(houses(s), iterations=3); S = sprites([54, 52, 62, 27, 60]); out = []
    for t in range(n):
        o = s.copy()
        for a in range(3): # steam over the pot
            u = ((t + a * 14) % 42) / 42; d = np.hypot(X - px(207) - 2.5 * np.sin(u * 8 + a), Y - py(138) + 22 * u); m = (np.clip(2.5 + 4 * u - d, 0, 1) * (1 - u) * .7)[..., None]; o = o * (1 - m) + np.array([.95, .95, .88]) * m
        for r, k, x, y, f, rm in cast(t): put(o, S[r][k], px(x), py(y), ins, f)
        out.append(o)
    return s, out
def shadows(n):
    """Paper blinds are down in every room, the light is on behind them: only the shadows of the people can be seen"""
    s = empty(); ins = inside(s); C = [(1, .72, .22), (1, .50, .32), (.50, .88, .66), (1, .84, .42)]; R = {}
    for i, k in enumerate(FLATS):
        a, b, c, d = FLATS[k]; a, c, b, d = px(a), px(c), py(b), py(d); m = np.clip(G(((X > a) & (X < c) & (Y > b) & (Y < d) & ins).astype(float), .6) * 1.6 - .3, 0, 1); R[k] = m; l = 1.12 - .34 * np.clip(np.hypot((X - (a + c) / 2) / (c - a), (Y - b - (d - b) * .4) / (d - b)) * 1.3, 0, 1) - .05 * (np.round(Y - b) % 7 == 0); s = s * (1 - m[..., None]) + np.clip(np.array(C[i % 4]) * l[..., None], 0, 1) * m[..., None]
    S = sprites([60, 56, 68, 31, 64]); ink = (.20, .09, .12, .88); out = []; more = [([(0, 60, 517), (50, 290, 517), (60, 290, 517), (112, 60, 517)], 'bed', 0), ([(0, 560, 365), (20, 530, 365), (75, 250, 365), (130, 250, 365)], 'table', 0), ([(0, 240, 355), (30, 140, 355), (44, 140, 355), (80, 250, 355), (130, 250, 355)], 'door', 0), ([(0, 340, 662), (50, 560, 662), (120, 340, 662)], 'stairs', 3), ([(0, 425, 239), (44, 530, 239), (60, 530, 239), (110, 420, 239), (130, 420, 239)], 'cat', 3)]
    for t in range(n):
        o = s.copy(); W = [(r, k, x, min(y, 756), f, rm) for r, k, x, y, f, rm in cast(t)]
        for P, rm, r in more: x, y, d, mv = path(t, P); W.append((r, int(t / 2.6) % 6 if mv else 1, x, y, d < 0, rm))
        for r, k, x, y, f, rm in W: put(o, S[r][k], px(x), py(y), R[rm], f, ink, .7)
        out.append(o)
    return s, out
def village(n):
    """All together: snow and smoke as rectangles, the people as small ready pictures that the code moves (over)"""
    return snow(n, 'empty', chimney=(px(505), py(403)))
SP = []
def over_village(o, t):
    if not SP: s = empty(); SP.extend([sprites([54, 52, 62, 27, 60]), binary_erosion(houses(s), iterations=3)])
    for r, k, x, y, f, rm in cast(t): put(o, SP[0][r][k], px(x), py(y), SP[1], f)
    return o
