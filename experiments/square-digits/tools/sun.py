"""Sun surface: the digit is cut out of the boiling Sun. Shows 0 and 3 flare up quietly, in show 1 an eruption leaps off the right shoulder, in show 2 off the left one. All shows of a digit begin with the same picture: the face keeps it as a real picture under the canvas."""
import sys, os, numpy as np; HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.append(HERE + '/../sun-smoke/tools'); import flow as fl
from scipy.ndimage import gaussian_filter as G, distance_transform_edt as edt; from digits import *; from film import film, SHOW, LOOP, back as again; N = SHOW(0); U = np.zeros(3)
def hot(f): a = G(fl.load(HERE + '/../sun-smoke/art/sun.png', f) @ np.array([.35, .5, .15], 'float32'), 1.3); return ((a - np.percentile(a, 3)) / (np.percentile(a, 98.5) - np.percentile(a, 3))).clip(0, 1)
TEX = [hot(0), hot(1)]; P = 24; fl.H, fl.W = CH + 2 * P, CW + 2 * P; fl.Y, fl.X = np.mgrid[:fl.H, :fl.W].astype('float32'); yy, xx = np.mgrid[:CH, :CW].astype('float32')
I = np.array([0, .12, .3, .5, .68, .84, 1, 1.15]); C = np.array([[0, 0, 0], [70, 8, 0], [165, 38, 0], [238, 92, 0], [255, 150, 10], [255, 206, 60], [255, 242, 170], [255, 255, 235]]) / 255
col = lambda v: np.stack([np.interp(v, I, C[:, k]) for k in range(3)], -1); e = lambda u: (lambda q: q * q * (3 - 2 * q))(np.clip(u, 0, 1))
def foot(m, way): # a place on the outer shoulder of the digit, near its top
    for off in (40, 34, 46, 28, 52, 20, 10, 0, -10, -20):
        x = X0 + DW // 2 + way * off; y = np.nonzero(m[:, x] > .5)[0]
        if len(y) and y[0] < Y0 + 30: return x, int(y[0])
    y, x = np.argwhere(m > .5)[0]; return int(x), int(y)
def render(c, r, place, g=0, v=0, n=None):
    n = n or N; m = shape(c); ins, outs = edt(m > .5), edt(m <= .5); q = np.random.default_rng(40 + int(c)); tex = []
    for k in range(4): w = q if k in (0, 1) else r; y, x = w.integers(0, 514 - fl.H + 1), w.integers(0, 432 - fl.W + 1); tex.append(TEX[k % 2][y:y + fl.H, x:x + fl.W].copy())
    v0, v1 = fl.curl(r, 26), fl.curl(r, 13); S = fl.carried(tex, lambda t: v0 * .6 + v1 * .3, n)[:, P:-P, P:-P]; way = {1: 1, 2: -1}.get(v, 0); fx, fy = foot(m, way or 1)
    halo = (.40 * np.exp(-outs / 3.2) + .17 * np.exp(-outs / 9)) * (1 - m); halo *= np.clip((CH - yy) / 5, 0, 1); halo[halo < .05] = 0; dist = np.hypot(xx - fx, yy - fy) if way else np.hypot(xx - X0 - DW / 2, (yy + 60)) - 70
    jet = [(a, r.normal(.22, .24), r.uniform(60, 150), r.uniform(2.8, 4.8), r.uniform(0, 6)) for a in np.sort(r.uniform(0, 1, 64) ** 1.3 * .8)]; wn = G(r.normal(size=(CH, CW)), 4.5, mode='wrap'); wn = (1 - np.minimum(np.abs(wn) / np.abs(wn).std() * .8, 1)).astype('float32'); rim = np.minimum(np.minimum(xx, CW - 1 - xx), yy + 6).clip(0, 14) / 14; out = []
    for i in range(n):
        t = i / 16; up = e(t / .3); T0 = .2 if way else .35; wave = np.exp(-((dist - (t - T0) * 340) / 34) ** 2) * (t > T0) * np.interp(t, [T0, T0 + 1.5], [.55 if way else .38, 0]); flash = np.exp(-(dist / 46) ** 2) * np.interp(t, [T0 - .12, T0 + .06, T0 + .4, 1.5], [0, .9, .45, 0]) if way else 0
        s = (.32 + .68 * S[i]) * (.62 + .38 * up) + wave + flash; s = np.maximum(s, .80 * np.clip(1.9 - ins / 1.8, 0, 1)); o = np.maximum(col(np.clip(s, .14, 1.15)) * m[..., None], col(halo))
        if way and T0 < t < 2: # plasma thrown up in a leaning, widening plume that bends over the shoulder, breaks into shreds and flies off
            u = t - T0; val = np.zeros(m.shape)
            for t0, an, sp, rad, wob in jet:
                w = (u - t0) * 1.55
                if w <= 0 or w > 1.5: continue
                go = sp * (1 - np.exp(-1.5 * w)) / 1.5; a = an + 1.15 * w + .16 * np.sin(wob + w * 4); bx = fx + way * np.sin(a) * go; by = fy + 3 - np.cos(a) * go + 10 * w * w; R_ = rad * (1 + 1.1 * w); lx, ly = way * np.sin(a), -np.cos(a); al = (xx - bx) * lx + (yy - by) * ly; ac = (xx - bx) * -ly + (yy - by) * lx
                val += 1.15 * np.exp(-(al / (R_ * 1.9)) ** 2 - (ac / (R_ * .62)) ** 2) * np.clip(1.25 - w / 1.15, 0, 1)
            val *= .35 + 1.25 * fl.R(wn, (yy + u * 45) % (CH - 1), (xx - way * u * 55) % (CW - 1)); val = 1.1 * (1 - np.exp(-1.2 * val)) * np.maximum(1 - m, (yy < fy + 7) & (np.abs(xx - fx) < 9)) * np.interp(t, [1.6, 2], [1, 0]) * rim; val[val < .2] = 0; o = np.maximum(o, col(val))
        b = again(i); o = o if not b else o * (1 - b) + out[i - LOOP][..., :3] * b; out.append(np.dstack([o, (o.max(-1) > .03).astype('float32')]).astype('float32'))
    return np.stack(out), out[0]
def still(c): return render(c, np.random.default_rng(0), 0, 0, 0, 1)[1] # the picture under the canvas
if __name__ == '__main__': film('sun', render, np.zeros((514, 432, 3)), ['1009'], shape=shape)
