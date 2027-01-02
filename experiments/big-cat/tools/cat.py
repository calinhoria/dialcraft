"""One walking cat. Skeleton with joints -> smooth skin (signed distance) -> flat picture. Units are screen points, y up from the ground.
film() -> (n, H, W, 3) 0..1 ; cat.py -> build/strip.png (one step cycle), build/poses.png"""
import numpy as np, sys
from PIL import Image
GROUND, Y0, HH, WW = 311, 128, 200, 432 # ground line on the screen; top and size of the band that is drawn
BLUE, INK, EYE = np.array([17, 34, 119.]), np.array([0, 0, 0.]), np.array([255, 221, 17.])
S, T, DUTY = 104., 19, .75      # stride, pictures a stride, part of it a paw stands
PH = dict(LH=0., LF=.25, RH=.5, RF=.75)
STOP = 200.                     # where the body stops
IN, IDLE, OUT, N = 0, 0, 0, 0
ease = lambda u: (lambda c: c * c * c * (c * (6 * c - 15) + 10))(np.clip(u, 0, 1))
bump = lambda k, a, b, c, d: float(ease((k - a) / (b - a)) * (1 - ease((k - c) / (d - c)))) # up from a to b, down from c to d
# ---- time: body position in strides before / after the stop
def dist(k, ramp=12): # distance (in pictures of full speed) after k pictures from rest
    u = np.clip(k / ramp, 0, 1); return ramp * (u ** 3 - u ** 4 / 2) + np.maximum(0, k - ramp)
WALKIN, REST, WALKOUT = 65, 83, 76
N = WALKIN + REST + WALKOUT
def travel(k): return float(-dist(WALKIN - k) if k < WALKIN else dist(k - WALKIN - REST) if k > WALKIN + REST else 0) * S / T
def paw(leg, k):
    """(x in the world, lift 0..1, part of the swing or None, part of the stance)"""
    x = travel(k); r = k - WALKIN; e = .07 * min(1, (travel(k + .5) - travel(k - .5)) / (S / T)) # at full speed a paw leaves the ground earlier; standing, all four are down
    w = 1 - DUTY + e; u = x / S + .5 - PH[leg] + e + 1e-9; n = np.floor(u); f = u - n; spot = lambda m: (m + 1 - DUTY + PH[leg] - .5) * S + DUTY / 2 * S + STOP
    step = (r - 40) / 9; fwd = 46 * float(ease(step)) # the right front paw steps beside the left one before the stretch
    if 0 <= r <= REST and f < 1e-6: n -= 1; f = 1.
    if f >= w:
        own = leg == 'RF' and n == -1 and r > 0; sw = step if own and 0 < step < 1 else None
        return spot(n) + (fwd if own else 0), np.sin(np.pi * step) * .8 if sw else 0, sw, (f - w) / (1 - w)
    s = f / w; a = spot(n - 1) + (46 if leg == 'RF' and r > 0 and n == 0 else 0); g = s * s * (3 - 2 * s) * .75 + s * .25
    return a + (spot(n) - a) * g, np.sin(np.pi * s ** .8), s, 0
def knee(a, b, l1, l2, side):
    d = b - a; L = np.hypot(*d); L2 = min(L, (l1 + l2) * .995); b = a + d * L2 / L; e = d / L; c = (l1 * l1 - l2 * l2 + L2 * L2) / (2 * L2); h = np.sqrt(max(0, l1 * l1 - c * c)); return a + e * c + side * h * np.array([-e[1], e[0]]), b
V = lambda *a: np.array(a, float)
def pose(k):
    """list of skin parts: (group, a, b, ra, rb), then the eyes"""
    r = k - WALKIN; x = STOP + travel(k); ph = travel(k) / S + .5; v = (travel(k + .5) - travel(k - .5)) / (S / T)
    st = bump(r, 42, 57, 64, 82); breath = np.sin(k / 7) * .5 * (1 - v)
    x += -15 * st + 1.5 * bump(r, 0, 3, 3, 12)
    osc = np.cos(4 * np.pi * (ph - .125 - .12)) # twice a stride
    hip = V(x - 58, 66 + 1.8 * osc * v + 5 * st); sho = V(x + 46, 62 + 1.6 * np.cos(4 * np.pi * (ph - .375 - .12)) * v - 27 * st - 1.2 * bump(r, 0, 4, 4, 14)); P = []
    add = lambda g, a, b, ra, rb: P.append((g, a, b, ra, rb))
    # trunk: rump, loin, ribs, chest
    mid = (hip + sho) / 2 + V(0, 5 - 4 * st + .8 * osc * v)
    rump, loin, ribs, chest = hip + V(-3, 2), hip * .68 + sho * .32 + V(0, 5 - 2 * st), hip * .3 + sho * .7 + V(0, 3.5 + breath), sho + V(7, 2)
    C = [hip + V(-10, -2), hip + V(-2, 2.5), loin, (loin + ribs) / 2 + V(0, -.5), ribs, sho + V(2, 3), chest + V(4, -1)]; C = np.array([[*c, w] for c, w in zip(C, (13.5, 17.5, 15, 15, 17 + breath, 17.5, 14.5))]); E = np.concatenate([[2 * C[0] - C[1]], C, [2 * C[-1] - C[-2]]]); L = []
    for i in range(1, len(E) - 2):
        for t in np.arange(4) / 4: a, b, c, d = E[i - 1:i + 3]; L.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    L.append(C[-1]); [add('body', a[:2], b[:2], a[2], b[2]) for a, b in zip(L, L[1:])]
    # head: steady, follows the body with almost no bobbing
    turn = bump(r, 4, 15, 34, 44); look = np.radians(33 - 33 * turn + 6 * st); tilt = np.radians(5 * np.sin(np.pi * np.clip((r - 12) / 24, 0, 1)) + 10 * st)
    head = V(x + 93 - 5 * turn + 14 * st, 70.5 + .6 * np.cos(4 * np.pi * (ph - .375)) * v + 1 * turn - 25 * st)
    add('neck', chest + V(-6, 3), head + V(-6, -3), 14, 11)
    cs, sn = np.cos(look), np.sin(look); ct, stt = np.cos(tilt), np.sin(tilt)
    def pt(f, l, u): f, l, u = f * 1.13, l * 1.13, u * 1.13; X = f * sn + l * cs; return head + V(X * ct - u * stt, X * stt + u * ct), (f * cs - l * sn)
    add('head', pt(0, -3.2, 0)[0], pt(0, 3.2, 0)[0], 16, 16); add('head', pt(2, 0, -4)[0], pt(12.5, 0, -6)[0], 12, 7.6)
    for s in (-1, 1): add('ear', pt(-1, s * 8.6, 7)[0], pt(0, s * 13.2, 24.5)[0], 8.2, .8)
    shut = max(bump(r, 21, 25, 26, 30), bump(r, 46, 51, 70, 77)); eyes = []
    for s in (-1, 1):
        c, z = pt(12, s * 7.6, 1.2); w = np.clip(z / 14.5, 0, 1)
        eyes.append((c, 6.4 * w, 5 * (1 - shut), tilt - s * .16 * cs, w, .62 * sn))
    # legs
    for g in ('LF', 'RF', 'LH', 'RH'):
        fx, lift, sw, sta = paw(g, k); near = 1 if g[0] == 'R' else 0; toe = V(fx + (sho if g[1] == 'F' else hip)[0] - (x + 15 * st - 1.5 * bump(r, 0, 3, 3, 12)) * 0 - (sho if g[1] == 'F' else hip)[0], 5)
        toe[0] += 46 if g[1] == 'F' else -58
        if g[1] == 'F':
            toe[1] += 13 * lift
            if sw is None: q = sta ** 3; w = V(-4 + 10 * q, 10.5 - .5 * q)
            else: c = bump(sw, 0, .35, .36, 1.0); w = V(6 + 4 * c, 10 - 6 * c) * (1 - ease((sw - .45) / .5)) + V(-4, 10.5) * ease((sw - .45) / .5)
            w = w * (1 - st) + V(-10, 2.5) * st; wrist = toe + w; off = np.clip(toe[0] - sho[0], -45, 60)
            joint = sho + V(4 + off * .2, -3); el, wr = knee(joint, wrist, 26, 28, -1); blade = sho + V(-4 - off * .1, 10 + 3.2 * np.cos(np.clip(off / 40, -1, 1) * np.pi / 2) * (1 if sw is None else .2) * v)
            add(g, blade, joint, 10, 11.5); add(g, joint, el, 11.5, 8); add(g, el, wr, 7.8, 5.1); add(g, wr, toe, 5, 4.7); add(g, toe, toe + V(5, -.4) if sw is None else toe + V(4.6, -1.5 + 2 * sw), 5, 4.6)
        else:
            toe[1] += 11 * lift
            a = V(-9, 21); b = V(9, 22); c = V(-1, 23)
            if sw is None: q = sta ** 2; w = a + (b - a) * q
            else: e = ease(sw); w = b * (1 - e) + a * e + V(3, -2) * np.sin(np.pi * sw)
            hock = toe + w; kn, hk = knee(hip + V(0, -2), hock, 28, 30, 1)
            add(g, hip + V(-1, 0), kn, 16, 10); add(g, kn, hk, 9.5, 5.6); add(g, hk, toe, 5.4, 4.8); add(g, toe, toe + V(5.5, -.4) if sw is None else toe + V(5, -2.5 + 3 * sw), 5, 4.6)
    # tail: every link follows the one before a little later
    p = hip + V(-14, 9); M = 14; flick = lambda d: np.sin(np.clip((r - 16 - d) / 20, 0, 1) * 2 * np.pi * 1.5) * np.sin(np.pi * np.clip((r - 16 - d) / 20, 0, 1))
    for i in range(M):
        u = i / (M - 1); an = 186 - 128 * u ** 1.25 - 26 * (1 - u) * st + 9 * np.sin(2 * np.pi * (k / T) * 1. - u * 2.6) * (.25 + u) * (.35 + .65 * v) + (52 * u ** 1.6) * flick(7 * u)
        q = p + 8.2 * V(np.cos(np.radians(an)), np.sin(np.radians(an))); add('tail', p, q, 6.6 - 1.9 * u, 6.6 - 1.9 * (u + 1 / M)); p = q
    return P, eyes
def smin(a, b, k): h = np.maximum(k - np.abs(a - b), 0) / k; return np.minimum(a, b) - h * h * k / 4
Q = 2
yy, xx = np.mgrid[:HH * Q, :WW * Q].astype('float32'); xx = (xx + .5) / Q; yy = GROUND - Y0 - (yy + .5) / Q
def draw(k, shift=0.):
    P, eyes = pose(k); D = {}; a0 = min(min(a[0] - ra, b[0] - rb) for _, a, b, ra, rb in P) + shift - 12; a1 = max(max(a[0] + ra, b[0] + rb) for _, a, b, ra, rb in P) + shift + 12
    out = np.zeros((HH, WW, 3)) + BLUE / 255; i0, i1 = [int(np.clip(v, 0, WW)) for v in (a0, a1)]
    if i1 <= i0: return out
    X, Y = xx[:, i0 * Q:i1 * Q] - np.float32(shift), yy[:, i0 * Q:i1 * Q]
    for g, a, b, ra, rb in P:
        d = b - a; t = np.clip(((X - a[0]) * d[0] + (Y - a[1]) * d[1]) / (d @ d + 1e-6), 0, 1).astype('float32'); s = np.sqrt((X - a[0] - t * d[0]) ** 2 + (Y - a[1] - t * d[1]) ** 2) - (ra + (rb - ra) * t)
        D[g] = s if g not in D else np.minimum(D[g], s) if g in ('ear', 'tail', 'body') else smin(D[g], s, 5)
    body = D['body']; al = smin(smin(smin(body, D['neck'], 12), D['head'], 9), D['ear'], 3); al = smin(al, D['tail'], 10)
    for g in ('LF', 'RF', 'LH', 'RH'): al = np.minimum(al, smin(body, D[g], 12))
    box = lambda a: a.reshape(HH, Q, -1, Q).mean((1, 3))[..., None]
    col = out[:, i0:i1]; c = box(np.clip(.5 - al * Q, 0, 1)); col[:] = col * (1 - c)
    for c0, w, h, an, vis, px in eyes:
        if w < .8 or h < .7: continue
        dx, dy = X - c0[0], Y - c0[1]; u, v = dx * np.cos(an) + dy * np.sin(an), -dx * np.sin(an) + dy * np.cos(an)
        R = (w * w + h * h) / (2 * h); lens = np.maximum(np.hypot(u, v + R - h), np.hypot(u, v - R + h)) - R if h < w else np.hypot(u / w, v / h) * min(w, h) - min(w, h) # two arcs: an almond
        pup = np.hypot((u - px * 2) / max(.5, 1.25 * vis), v / 4.3) - 1; e = box(np.clip(.5 - lens * Q, 0, 1) * np.clip(.5 + pup * 2.5, 0, 1)); col[:] = col * (1 - e) + EYE / 255 * e
    return out
def film():
    from concurrent.futures import ThreadPoolExecutor
    return list(ThreadPoolExecutor(2).map(draw, range(N)))
if __name__ == '__main__':
    im = lambda a: (a * 255).round().astype('uint8'); base = WALKIN - 12 - 24
    c = [im(draw(base + j, 210 - STOP - travel(base + j)))[10:, 60:330] for j in np.arange(16) * T / 16]; Image.fromarray(np.concatenate([np.concatenate(c[i:i + 4], 1) for i in range(0, 16, 4)])).save('build/strip.png')
    c = [im(draw(WALKIN + r))[:, 20:340] for r in (-4, 3, 12, 20, 25, 30, 38, 44, 50, 62, 76, 90)]; Image.fromarray(np.concatenate([np.concatenate(c[i:i + 4], 1) for i in range(0, 12, 4)])).save('build/poses.png'); print(N, travel(0), travel(N - 1))
