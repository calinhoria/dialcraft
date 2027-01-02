"""Sun Surface: the digits are cut out of the boiling Sun; on waking they flare up and an eruption leaps off one of the upper digits."""
import sys; from multiprocessing import get_context; from screen import *; from flow import *; from scipy.ndimage import distance_transform_edt as edt
A = [load(HERE + '/art/sun.png', i) for i in range(2)]; HOT = [(a @ np.array([.35, .5, .15], 'float32')) for a in A]
HOT = [G(h, 1.3) for h in HOT]; HOT = [((h - np.percentile(h, 3)) / (np.percentile(h, 98.5) - np.percentile(h, 3))).clip(0, 1) for h in HOT]
I = np.array([0, .12, .3, .5, .68, .84, 1, 1.15]); C = np.array([[0, 0, 0], [70, 8, 0], [165, 38, 0], [238, 92, 0], [255, 150, 10], [255, 206, 60], [255, 242, 170], [255, 255, 235]]) / 255
col = lambda v: np.stack([np.interp(v, I, C[:, k]) for k in range(3)], -1)
e = lambda u: (lambda q: q * q * (3 - 2 * q))(np.clip(u, 0, 1))
def glance(a):
    time, seed, place = a; r = np.random.default_rng(seed); m = mask(time); ins = edt(m > .5); outs = edt(m <= .5); v0, v1 = curl(r, 26), curl(r, 13); S = carried(HOT, lambda t: v0 * .6 + v1 * .3, N)
    px, py = PLACE[place]; c = m[py:py + 222, px:px + 184 if px < 200 else 432]; fx = {'1': 92, '4': 92}.get(time[place], 92) + px + (38 if place else -30); col_ = np.nonzero(m[:240, fx] > .5)[0]; fy = col_[0]; dir_ = 1 if place else -1; out = []
    jet = [(q, r.normal(.30, .24), r.uniform(70, 170), r.uniform(2.6, 4.6), r.uniform(0, 6)) for q in np.sort(r.uniform(0, 1, 64) ** 1.3 * .8)]; loops = []
    edge = np.argwhere((outs > 0) & (outs < 1.5)); gy, gx = np.gradient(G(m, 4))
    for k in range(11): y, x = edge[r.integers(len(edge))]; n = -np.array([gx[y, x], gy[y, x]]); n /= np.hypot(*n) + 1e-9; loops.append((x, y, n, r.uniform(7, 13), r.uniform(0, 4.2), r.uniform(1, 1.8)))
    wn = G(r.normal(size=(514, 432)), 4.5, mode='wrap'); wn = 1 - np.minimum(np.abs(wn) / np.abs(wn).std() * .8, 1); wn = wn.astype('float32'); shred = lambda X_, Y_, u: R(wn, (Y_ + u * 45) % 513, (X_ - dir_ * u * 55) % 431)
    dist = np.hypot(xx - fx, yy - fy)
    for i in range(N):
        t = i / 16; up = e(t / .3); T0 = .2; s = S[i]; wave = np.exp(-((dist - (t - T0) * 340) / 34) ** 2) * (t > T0) * np.interp(t, [T0, T0 + 1.5], [.55, 0]); flash = np.exp(-(dist / 46) ** 2) * np.interp(t, [T0 - .12, T0 + .06, T0 + .4, 1.5], [0, .9, .45, 0])
        v = (.32 + .68 * s) * (.62 + .38 * up) + wave + flash; v = np.maximum(v, .80 * np.clip(1.9 - ins / 1.8, 0, 1) * (.55 + .45 * up)) ; o = col(np.clip(v, .14, 1.15)) * m[..., None]
        g = (.40 * np.exp(-outs / 3.2) + .17 * np.exp(-outs / 9)) * (.35 + .65 * up) * (1 - m); g[g < .035] = 0
        for x, y, n, h, t0, d in loops: # small arches on the edge
            u = (t - t0) / d
            if 0 < u < 1:
                q = np.sin(np.pi * u) ** .7; a_ = (xx - x) * -n[1] + (yy - y) * n[0]; b = (xx - x) * n[0] + (yy - y) * n[1]; w = h * .62; ring = np.abs(np.hypot(a_ / w, (b + 1) / (h * q + 1)) - 1) * w; g = np.maximum(g, .72 * q * np.exp(-(ring / 1.5) ** 2) * (b > -2) * (1 - m))
        if T0 < t < 2: # the eruption: plasma thrown up in a leaning, widening plume that breaks into shreds and flies off
            u = t - T0; y1 = fy + 110; x0_, x1_ = max(0, fx - 110), min(432, fx + 110); Xs, Ys = xx[:y1, x0_:x1_], yy[:y1, x0_:x1_]; val = np.zeros(Xs.shape)
            for t0, an, sp, rad, wob in jet:
                w_ = (u - t0) * 1.55
                if w_ <= 0 or w_ > 1.5: continue
                go = sp * (1 - np.exp(-1.5 * w_)) / 1.5; an_ = an + 1.15 * w_ + .16 * np.sin(wob + w_ * 4); bx = fx + dir_ * (np.sin(an_) * go); by = fy + 3 - np.cos(an_) * go + 10 * w_ * w_; R_ = rad * (1 + 1.1 * w_); lx, ly = dir_ * np.sin(an_), -np.cos(an_); al = (Xs - bx) * lx + (Ys - by) * ly; ac = (Xs - bx) * -ly + (Ys - by) * lx
                val += 1.15 * np.exp(-(al / (R_ * 1.9)) ** 2 - (ac / (R_ * .62)) ** 2) * np.clip(1.25 - w_ / 1.15, 0, 1)
            val = val * (.35 + 1.25 * shred(Xs, Ys, u)); val = 1.1 * (1 - np.exp(-1.2 * val)); val *= np.maximum(1 - m[:y1, x0_:x1_], (Ys < fy + 7) & (np.abs(Xs - fx) < 9)) * np.interp(t, [1.6, 2], [1, 0]); val[val < .2] = 0; E_ = np.zeros((514, 432)); E_[:y1, x0_:x1_] = val; out.append(np.maximum(np.maximum(o, col(g)), col(E_) * (E_ > 0)[..., None]))
        else: out.append(np.maximum(o, col(g)))
    return np.stack(out).astype('float32'), m
if __name__ == '__main__':
    J = [('1009', 3, 1), ('0836', 5, 0), ('2147', 8, 1)][:int(sys.argv[1]) if len(sys.argv) > 1 else 3]
    with get_context('fork').Pool(3) as p: gl = p.map(glance, J, 1)
    film('sun', gl, 82)
