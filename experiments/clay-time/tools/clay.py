"""Clay Time: stop-motion clay digits. 8 poses a second, each held for two pictures.
A digit is a sprite of two things: how bright its clay is (0..1, as a rank) and its alpha; the colour belongs to the place, so every digit can have every colour.
Each effect gives [(x, y, plate, pictures)] for its four canvases and the still picture of the screen."""
import numpy as np, os
from PIL import Image
from scipy.ndimage import gaussian_filter as G, map_coordinates as MC, distance_transform_edt as EDT, label, binary_fill_holes
HH, WW = 514, 432; CH, CW = 230, 216; BG = np.array([238, 136, 221]) / 255.; SH = np.array([170, 68, 153]) / 255.; L3 = np.array([.3, .59, .11])
CX = [112, 318, 112, 318]; BASE = [221, 221, 435, 435]; CELLS = [(0, 0), (216, 0), (0, 230), (216, 230)]; TALL = 190 # digits: middle, foot line; cells; height
e = lambda u: (lambda t: t * t * (3 - 2 * t))(np.clip(u, 0, 1))
def _cut():
    """digits.png -> sprites at twice the size of the screen (foot line and middle known) and the colours of each clay"""
    a = np.asarray(Image.open('art/digits.png').convert('RGB')) / 255.; r, g, b = a[..., 0], a[..., 1], a[..., 2]
    hue = np.degrees(np.arctan2(np.sqrt(3) * (g - b), 2 * r - g - b)) % 360; sat = a.max(-1) - a.min(-1); pink = np.abs((hue - 312 + 180) % 360 - 180); m = (G(pink, 1.2) > 24) & (sat > .1)
    out, lut = {}, []
    for name, hh, wide in (('1', 3, 24), ('0y', 51, 22), ('0', 205, 28), ('9', 108, 36)): # each digit is the largest thing of its colour
        lab, k = label((G((np.abs((hue - hh + 180) % 360 - 180) < wide) * (sat > .12) * 1., 1.5) > .5)); i = int(np.bincount(lab.ravel())[1:].argmax()) + 1; ys, xs = np.nonzero(lab == i); y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max(); print(name, x0, x1, y0, y1)
        hole, hk = label(lab != i); hn = np.bincount(hole.ravel()); lab[np.isin(hole, [j for j in range(1, hk + 1) if hn[j] < 3000])] = i
        P = 12; al = np.clip(G((lab == i).astype(float), 1.6) * 3 - 1.4, 0, 1)[y0 - P:y1 + P, x0 - P:x1 + P]; c = a[y0 - P:y1 + P, x0 - P:x1 + P]; l = c @ L3; ins = al > .98
        s = np.sort(l[ins]); rank = np.interp(l, s[::50], np.linspace(0, 1, len(s[::50]))); o = np.argsort(l[ins]); q = c[ins][o]; lut.append(np.array([q[int(len(q) * j / 48):int(len(q) * (j + 1) / 48)].mean(0) for j in range(48)]))
        near = EDT(~ins, return_indices=True)[1]; rank = rank[near[0], near[1]]; k = TALL * 2 / (y1 - y0); size = (round(al.shape[1] * k), round(al.shape[0] * k)); z = lambda v: np.asarray(Image.fromarray(v.astype('float32')).resize(size, Image.LANCZOS)).astype(float)
        out[name] = (G(z(rank), .8).clip(0, 1), z(al).clip(0, 1), size[0] / 2, (P + y1 - y0) * k)
    return out, lut
S, LUT = _cut(); ORDER = ['1', '0y', '0', '9']
paint = lambda rank, i: np.stack([np.interp(rank, np.linspace(0, 1, 48), LUT[i][:, j]) for j in range(3)], -1)
yy, xx = np.mgrid[0:CH, 0:CW].astype(float)
def noise(seed, s): n = G(np.random.default_rng(seed).normal(size=(CH, CW)), s); return n / n.std()
BOIL = [(noise(k, 22), noise(k + 50, 22)) for k in range(6)]
SG = float(os.environ.get('SG', 20)); SOFT = {k: (G(v[0] * (v[1] > .5), SG) / np.maximum(G((v[1] > .5) * 1., SG), 1e-3), *v[1:]) for k, v in S.items()} # the clay while it moves: its large lights and darks only
TONES = np.array([.08, .36, .72]); flat = lambda r: TONES[np.abs(np.clip((r - .5) * 1.25 + .5, 0, 1)[..., None] - TONES).argmin(-1)]
def warp(name, i, sx=1, sy=1, lean=0, bend=0, lift=0, belly=0, dx=0, turn=0, boil=0, k=0, push=None):
    """A digit in the cell of place i, deformed about the middle of its foot: (rank, alpha)"""
    R, A, mx, foot = (SOFT if k or boil else S)[name]; X = xx + CELLS[i][0] - CX[i] - dx; Y = BASE[i] - lift - yy - CELLS[i][1]
    if push is not None: X = X + push[0]; Y = Y - push[1]
    if boil: X = X + BOIL[k % 6][0] * boil; Y = Y + BOIL[k % 6][1] * boil * np.clip(Y / 40, 0, 1)
    if turn: c, s, h = np.cos(turn), np.sin(turn), TALL / 2; X, Y = X * c - (Y - h) * s, X * s + (Y - h) * c + h
    h = Y / sy; t = h / TALL; u = (X - lean * h - bend * TALL * t * abs(t)) / (sx * (1 + belly * (1 - 2 * np.clip(t, 0, 1)) )); c = [foot - h * 2, mx + u * 2]
    return MC(R, c, order=1, mode='nearest'), MC(A, c, order=1)
def over(rank, al, i, bg=None, far=0, move=False):
    """Clay over the backdrop with its soft shadow"""
    o = np.broadcast_to(BG, (CH, CW, 3)).copy() if bg is None else bg; s = np.zeros((CH + 40, CW + 40)); s[20:-20, 20:-20] = al; d = int(5 + far * .5); w = np.clip(G(np.roll(s, (d + 1, d - 1), (0, 1)), 4 + far * .15)[20:-20, 20:-20] * .8, 0, 1)[..., None]
    if move: w = np.where(w > .33, .5, 0); rank = flat(rank)
    o = o * (1 - w) + SH * w; return o * (1 - al[..., None]) + paint(rank, i) * al[..., None]
DATE = None
def date():
    """FRI 01 from the proposal picture, in the middle under the digits"""
    global DATE
    if DATE is None:
        a = np.asarray(Image.open('art/scene.png').convert('RGB')) / 255.; c = a[1180:1315, 55:450]; m = np.clip((c[..., 1] - .62) / .14, 0, 1); c = c * m[..., None]; z = lambda v: np.asarray(Image.fromarray(v.astype('float32')).resize((round(395 * .36), round(135 * .36)), Image.LANCZOS)).astype(float); DATE = (np.stack([z(c[..., j]) for j in range(3)], -1), z(m))
    return DATE
def table(digits=ORDER):
    o = np.broadcast_to(BG, (HH, WW, 3)).copy(); c, m = date(); h, w = m.shape; y, x = 453, 216 - w // 2; s = G(np.pad(m, 9), 2)[6:6 + h, 7:7 + w, None] * .7; p = o[y:y + h, x:x + w]; p = p * (1 - s) + SH * s; o[y:y + h, x:x + w] = (p * (1 - m[..., None]) + c).clip(0, 1)
    for i, n in enumerate(digits): r, a = warp(n, i); x, y = CELLS[i]; h = min(CH, HH - y); d = np.abs(over(r, a, i) - BG).max(-1) > .004; q = o[y:y + h, x:x + CW]; q[d[:h]] = over(r, a, i)[:h][d[:h]]
    return o
BARE = np.broadcast_to(BG, (CH, CW, 3)).copy()
def rest(name, i):
    """At rest the sharp still picture of the digit lies over the canvas: (what the canvas gets ready under it, the still picture)"""
    return over(*warp(name, i, k=1), i, move=True), over(*warp(name, i), i)
def place(i, P, n): return (*CELLS[i], BARE, two([p[0] if isinstance(p, tuple) else p for p in P], n), two([p[1] if isinstance(p, tuple) else None for p in P], n))
two = lambda poses, n: [poses[(t // 2) % len(poses)] for t in range(n)] # every pose is held for two pictures
# ---- A
KEYS = dict( # pose: sx, sy, lean, lift, bend, belly; the poses of a jump, a bow, a wobble, a twist
    jump=[(1.05, .94, 0, 0, 0, .04), (1.13, .83, 0, 0, 0, .10), (1.15, .79, 0, 0, 0, .12), (.93, 1.06, .02, 2, .0, 0), (.93, 1.04, .05, 7, .03, -.03), (.98, 1.0, .03, 13, -.02, -.02), (.96, 1.03, -.02, 7, -.03, 0), (1.14, .80, -.02, 0, 0, .12), (1.09, .88, 0, 0, 0, .07), (.96, 1.04, .01, 0, .01, -.02), (1.02, .97, 0, 0, 0, .02)],
    bow=[(1, 1, -.05, 0, -.03, 0), (1.02, .97, -.10, 0, -.06, .02), (1.02, .98, -.11, 0, -.07, .02), (1.0, 1.0, .03, 0, .05, 0), (1.03, .93, .05, 0, .06, .03), (1.05, .90, .06, 0, .07, .04), (1.05, .90, .055, 0, .065, .04), (1, .99, .02, 0, .02, 0), (.97, 1.03, -.05, 0, -.04, -.01), (1, .99, .025, 0, .02, 0)],
    wobble=[(1.07, .92, 0, 0, 0, .05), (.94, 1.05, .05, 0, .03, 0), (1.05, .94, .08, 0, .03, .04), (.95, 1.03, .02, 0, 0, 0), (1.05, .94, -.07, 0, -.03, .04), (.95, 1.04, -.08, 0, -.03, 0), (1.05, .94, .0, 0, 0, .04), (.96, 1.03, .05, 0, .02, 0), (1.02, .98, .02, 0, 0, .01), (.99, 1.01, -.02, 0, 0, 0)])
ACT = [[(2, 'jump'), (30, 'bow'), (43, 'jump')], [(9, 'wobble'), (26, 'jump'), (45, 'wobble')], [(5, 'bow'), (20, 'jump'), (37, 'wobble')], [(13, 'jump'), (29, 'wobble'), (41, 'jump')]]
def alive(n):
    """The digits are little characters: they crouch, jump, bow and wobble in turn and breathe in between"""
    out = []
    for i, name in enumerate(ORDER):
        P = []
        for p in range(56):
            k = None
            for at, act in ACT[i]:
                if at <= p < at + len(KEYS[act]): k = KEYS[act][p - at]
            if k is None: P.append(rest(name, i)); continue
            r, a = warp(name, i, k[0], k[1], k[2], k[4], k[3], k[5], k=1); P.append(over(r, a, i, far=k[3], move=True))
        out.append(place(i, P, n))
    return table(()), out
# ---- B
LIGHT = np.array([-.42, -.62, .66]); LIGHT /= np.linalg.norm(LIGHT)
def relief(phi, bumps, R=30): # a mask -> how bright round clay of this shape is
    m = phi > 0; d = np.minimum(EDT(np.pad(m, 1))[1:-1, 1:-1], R) / R; h = G(R * np.sqrt(np.clip(1 - (1 - d) ** 2, 0, 1)), 2.6) + bumps; gy, gx = np.gradient(h); return np.clip((-gx * LIGHT[0] - gy * LIGHT[1] + LIGHT[2]) / np.sqrt(1 + gx * gx + gy * gy), 0, 1)
sdf = lambda a: np.where(a > .5, EDT(a > .5), -EDT(a <= .5))
STEP = [(1, .97, 1.04, 0, None), (1.04, .88, 0, 0, None), (1.07, .72, .12, .0, None), (1.06, .58, .45, 0, None), (1.0, .5, .85, .1, (78, 52)), (1, 1, 1, .5, (68, 62)), (1, 1, 1, .5, (58, 72)), (1, 1, 1, .5, (78, 54)), (1, 1, 1, .5, (60, 70)), (1, 1, 1, .5, (80, 52)), (1.0, .5, .85, 1, (74, 58)), (1.03, .68, .42, 1, None), (.98, .88, .10, 1, None), (.94, 1.05, 0, 1, None), (1.05, .95, 0, 1, None), (.985, 1.015, 0, 1, None)]
TILT = [0, 0, 0, 0, 0, -12, 8, 14, -10, 0, 0, 0, 0, 0, 0, 0]
def knead(a, b, i):
    """The 16 poses that make clay digit a into b: it sinks into a lump, is kneaded, and rises again"""
    fit = {}
    for n in (a, b): r, al = warp(n, i); s = np.sort(relief(al - .5, 0)[al > .9]); fit[n] = s
    out = []
    for p, (sx, sy, mix, side, lump) in enumerate(STEP):
        if p == 0: mix = 0; sx, sy = .97, 1.04
        n = a if p < 9 else b; r, al = warp(n, i, sx, sy, belly=.10 * (1 - sy) * 2, k=1); f = sdf(al); X = xx + CELLS[i][0] - CX[i] - TILT[p]; Y = BASE[i] - yy - CELLS[i][1]; w, hh = lump or (68, 50)
        t = np.arctan2(Y - hh, X); g = (1 - np.hypot(X / w, (Y - hh) / hh)) * min(w, hh) + 3.2 * np.sin(3 * t + p * 1.7) + 2.2 * np.sin(5 * t - p); phi = G(f * (1 - mix) + g * mix, 1.5) if mix else f; A = np.clip(phi + .5, 0, 1) if mix else al; A = A * np.clip(Y + 1, 0, 1)
        B = noise(300 + p, 9) * 1.5 * mix; dents = 0
        for j in range(2): rr = np.random.default_rng(p * 7 + j); dents = dents - 11 * mix * np.exp(-(((X - rr.uniform(-32, 32)) / 19) ** 2 + ((Y - rr.uniform(.5, 1.5) * hh) / 14) ** 2))
        s = fit[n]; z = np.interp(relief(phi, B + dents), s[::20], np.linspace(0, 1, len(s[::20]))); q = e(mix / .3); out.append(over(r * (1 - q) + z * q, A, i, move=True))
    return out
def kneading(n):
    """The minute changes: 10:09 is kneaded into 10:10 and back"""
    new = ['1', '0y', '1', '0']; out = []
    for i, name in enumerate(ORDER):
        old = rest(name, i); P = [old] * 56
        if i > 1:
            o = (i - 2) * 3; to = rest(new[i], i); P = [old] * (4 + 3 - o) + knead(name, new[i], i); P += [to] * (31 + o - len(P)); P += knead(new[i], name, i); P += [old] * (56 - len(P)) # the minutes' last digit first
        else: # the hours look on: they lean over to see it and straighten up again
            for p in range(56):
                v = e((p - 5) / 3) * (1 - e((p - 11) / 3)) + e((p - 30) / 3) * (1 - e((p - 37) / 3)); b = np.sin(p // 4 * 1.8 + i) * .014
                if v > .01: r, a = warp(name, i, 1 + .03 * v - b, 1 - .035 * v + b, lean=(.05 if i == 0 else -.05) * v, bend=(.05 if i == 0 else -.05) * v, k=1); P[p] = over(r, a, i, move=True)
        out.append(place(i, P, n))
    return table(()), out
# ---- C
def _critters():
    a = np.asarray(Image.open('art/critters.png').convert('RGB')) / 255.; ch, cw = a.shape[0] // 2, a.shape[1] // 4; out = []
    for r in range(2):
        for c in range(4):
            p = a[r * ch:(r + 1) * ch, c * cw:(c + 1) * cw]; g = p[..., 1] - np.maximum(p[..., 0], p[..., 2]); al = np.clip((.55 - g) / .35, 0, 1); al = np.clip(G(al, 1) * 1.6 - .6, 0, 1); q = p.copy(); q[..., 1] = np.minimum(q[..., 1], np.maximum(q[..., 0], q[..., 2]) * 1.02); out.append(np.dstack([q * al[..., None], al]))
    return out
def put(o, s, x, y, size, ang, drop=4): # a critter seen from above, heading for ang (0 is up), size: points per width of its cell in the sheet
    R = int(size * .75) + 8; x0, y0 = int(round(x)) - R, int(round(y)) - R; v, u = np.mgrid[y0:y0 + 2 * R, x0:x0 + 2 * R]; k = s.shape[1] / size; c, n = np.cos(ang), np.sin(ang); mid = (s.shape[0] / 2, s.shape[1] / 2); sm = [G(s[..., j], k * .42) for j in range(4)]
    def take(dx, dy): X, Y = (u - x - dx) * k, (v - y - dy) * k; co = [mid[0] - X * n + Y * c, mid[1] + X * c + Y * n]; return co
    sh = np.clip(G(MC(sm[3], take(drop * .8, drop), order=1), 1.6), 0, 1) * .5; im = np.stack([MC(q, take(0, 0), order=1) for q in sm], -1); ok = (v >= 0) & (v < HH) & (u >= 0) & (u < WW); V, U = v[ok], u[ok]; o[V, U] = o[V, U] * (1 - sh[ok][:, None] * np.array([.75, 1, .8])); o[V, U] = o[V, U] * (1 - im[ok][:, 3:]) + im[ok][:, :3]
def track(pts, m=2400): # a closed smooth way through the points, even steps
    from scipy.interpolate import CubicSpline
    p = np.array(pts + pts[:1], float); d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T) ** .5)]; q = CubicSpline(d, p, bc_type='periodic')(np.linspace(0, d[-1], m)); l = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]; return lambda s: np.array([np.interp(np.asarray(s) % l[-1], l, q[:, j]) for j in (0, 1)]), l[-1]
def visitors(n):
    """A caterpillar and a ladybird of clay crawl over the digits"""
    K = _critters(); s = table(); P = []
    cat, LC = track([(70, 150), (105, 235), (70, 330), (130, 400), (216, 330), (222, 232), (318, 205), (372, 130), (318, 70), (225, 120), (150, 70)]); bug, LB = track([(345, 375), (285, 408), (205, 385), (215, 300), (140, 225), (215, 150), (330, 225), (385, 290)])
    for p in range(56):
        o = s.copy(); u = p / 56; q = -u * LC # the way of the caterpillar is taken backwards
        for j in range(5, -1, -1):
            w = np.sin(p * 2 * np.pi / 7 + j * .85); at = q + 32 + j * 31 + 6 * w; x, y = cat(at); z = 70 * (1 - .06 * j) * (1 + .09 * np.sin(p * 2 * np.pi / 7 + j * .85 + 1.6))
            if j: put(o, K[[6, 5, 7, 5][j % 4]], x, y, z, j * 1.3, 3)
            else: a, b = cat(at - 5), cat(at + 5); put(o, K[4], x, y, 94, np.arctan2(a[0] - b[0], b[1] - a[1]) + .10 * np.sin(p * .9), 4)
        v = u * LB; x, y = bug(v); a, b = bug(v - 6), bug(v + 6); put(o, K[[0, 1, 2, 3][p % 4]], x, y, 96, np.arctan2(b[0] - a[0], a[1] - b[1]) + .07 * (-1) ** p, 4); P.append(o)
    F = two(P, n); return s, [(x, y, s[y:y + 240, x:x + CW], [f[y:y + 240, x:x + CW] for f in F]) for x, y in ((0, 12), (216, 12), (0, 252), (216, 252))]
# ---- D
GANG = [ # colour, where it hides, where it comes out, [(out, in) in poses]; the digits lie over them
    ('teal', (105, 100), (92, 40), [(2, 15), (37, 50)]), ('orange', (320, 90), (336, 38), [(9, 24), (44, 55)]), ('cream', (216, 300), (216, 238), [(5, 19), (30, 43)]), ('violet', (118, 380), (100, 430), [(17, 33)]),
    ('teal', (335, 385), (350, 431), [(1, 11), (26, 40)]), ('orange', (80, 290), (36, 250), [(22, 36), (47, 55)]), ('violet', (350, 200), (394, 238), [(13, 27), (40, 52)]), ('cream', (110, 180), (36, 196), [(12, 21), (41, 54)])]
OUT = [.45, .9, 1.16, .95, 1.03, 1]
def peek(n):
    """Little clay balls with big eyes live behind the digits: they pop out, look for each other, blink and duck"""
    K = _critters(); l = K[7][..., :3] @ L3; l = (l / l.max())[..., None]; ball = dict(teal=K[7], orange=K[5], cream=K[6], violet=np.dstack([l * np.array([.56, .28, .74]), K[7][..., 3]])); s = np.broadcast_to(BG, (HH, WW, 3)).copy(); c, m = date(); full = table(); s[440:] = full[440:]; P = []; s0 = s.copy(); s[440:470] = np.where((np.abs(s[440:470] - BG).max(-1) > .004)[..., None], s[440:470], BG)
    V, U = np.mgrid[0:HH, 0:WW].astype(float)
    def dot(o, x, y, rx, ry, col, soft=0):
        if ry < .6: return
        q = np.hypot((U - x) / rx, (V - y) / ry); a = np.clip((1 - q) * min(rx, ry) + .5, 0, 1)[..., None]; z = (1 - soft * np.clip((U - x) / rx * .4 + (V - y) / ry * .7, -.2, 1))[..., None]; o[:] = o * (1 - a) + np.clip(np.array(col) * z, 0, 1) * a
    for p in range(56):
        o = s.copy(); busy = None; last = -99
        for g in GANG: # who came out last: everybody looks there
            for a, b in g[3]:
                if a <= p < b and a > last: last, busy = a, g
        for j, (col, h, w, T) in enumerate(GANG):
            for a, b in T:
                if a <= p <= b + 1:
                    v = OUT[min(p - a, 5)] if p < b else (.7, .3)[p - b]; x, y = h[0] + (w[0] - h[0]) * v, h[1] + (w[1] - h[1]) * v + 1.5 * np.sin(p * .8 + j); put(o, ball[col], x, y, 104 if col != 'cream' else 100, .25 * np.sin(p * .45 + j), 4)
                    tx, ty = (busy[2] if busy is not None and busy[2] != w else (216, 257 if p % 8 < 4 else 480)); L = max(1, np.hypot(tx - x, ty - y)); lx, ly = (tx - x) / L, (ty - y) / L; f = np.hypot(w[0] - h[0], w[1] - h[1]); ex, ey = x + 9 * (w[0] - h[0]) / f, y + 9 * (w[1] - h[1]) / f; shut = (p + j * 5) % 13 == 6
                    for side in (-1, 1):
                        if shut: dot(o, ex + side * 11.5, ey + 1, 10, 2, (.20, .07, .16))
                        else: dot(o, ex + side * 11.5 + 1, ey + 1.5, 11.5, 12, (.35, .15, .25)); dot(o, ex + side * 11.5, ey, 11, 11.5, (1, .97, .90), .22); dot(o, ex + side * 11.5 + lx * 5, ey + ly * 5, 5, 5.5, (.07, .05, .08))
        P.append(o)
    top = np.zeros((HH, WW, 4))
    for i, name in enumerate(ORDER): # the digits and their shadow as one still picture over the canvas
        r, a = warp(name, i, .91, .91); w = np.clip(G(np.roll(a, (7, 5), (0, 1)), 4) * .8, 0, 1); im = np.dstack([SH * (w * (1 - a))[..., None] + paint(r, i) * a[..., None], 1 - (1 - w) * (1 - a)]); x, y = CELLS[i]; h = min(CH, HH - y); q = top[y:y + h, x:x + CW]; q[:] = q * (1 - im[:h, :, 3:]) + im[:h]
    F = two(P, n); return s, [(x, y, s[y:y + 240, x:x + CW], [f[y:y + 240, x:x + CW] for f in F]) for x, y in ((0, 0), (216, 0), (0, 240), (216, 240))], top
