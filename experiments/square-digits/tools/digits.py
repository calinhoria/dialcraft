"""The digits of Ink Windows (its own mask()), in a cell CH x CW. shape(c) -> mask 0..1; flow(c) -> for every line through the strokes: (points along it, -1..1 across, how much it counts here)"""
import numpy as np, sys, os; from functools import lru_cache; from PIL import Image; from scipy.interpolate import PchipInterpolator, CubicSpline; from scipy.ndimage import map_coordinates, gaussian_filter1d as G1, median_filter
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../ink-windows/tools')); import paper
CH, CW = 222, 184; X0, Y0, DW, DH = 12, 18, 160, 196
if os.environ.get('WIDE'): CH, CW, X0, Y0 = 240, 240, 40, 32 # more room around the digit
@lru_cache(None)
def shape(c): o = np.zeros((CH, CW)); o[Y0 - 5:Y0 - 5 + 206, X0 - 8:X0 - 8 + 176] = paper.mask(c); return o
ring = lambda x, y, a, b: [(x - a * np.cos(t), y - b * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 13)]
SIX = [(146, 27), (92, 22), (42, 55), (26, 112), (45, 158), (85, 173), (132, 133), (85, 92), (40, 112)]
LINES = {'0': [ring(80, 98, 54, 75)], '1': [[(28, 22), (78, 23), (104, 48), (106, 110), (106, 196)]], '2': [[(8, 48), (42, 27), (85, 23), (126, 60), (106, 103), (60, 148), (28, 172)], [(0, 173), (160, 173)]],
 '3': [[(8, 22), (122, 23)], [(128, 28), (78, 84)], [(52, 92), (100, 92), (134, 132), (95, 172), (48, 173), (4, 152)]], '4': [[(84, 0), (28, 132)], [(0, 146), (160, 146)], [(116, 84), (116, 196)]],
 '5': [[(150, 22), (95, 22), (46, 26), (38, 84), (90, 90), (133, 131), (92, 173), (48, 173), (4, 154)]], '6': [SIX], '7': [[(0, 22), (130, 23)], [(142, 26), (58, 196)]], '8': [ring(80, 54, 46, 32), ring(80, 138, 54, 36)], '9': [[(160 - x, 196 - y) for x, y in SIX]]}
@lru_cache(None)
def flow(c):
    a = shape(c); yy, xx = np.mgrid[:CH, :CW]; out = []
    for q in LINES[c]:
        q = np.array(q, float); loop = np.allclose(q[0], q[-1]); d = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]; q[-1] = q[0] if loop else q[-1]; n = int(d[-1]); s = np.linspace(0, d[-1], n); p = CubicSpline(d, q, bc_type='periodic' if loop else 'natural')(s) if len(q) > 2 else q[0] + (q[1] - q[0]) * np.linspace(0, 1, n)[:, None]; m = 'wrap' if loop else 'nearest'; h = np.full(n, 26.)
        for _ in range(3): # to the middle of the stroke
            t = np.gradient(p, axis=0); t /= np.hypot(*t.T)[:, None] + 1e-9; N = np.stack([-t[:, 1], t[:, 0]], 1); k = np.arange(0, 46, .5); far = []
            for sg in (1, -1): v = map_coordinates(a, [p[:, 1, None] + Y0 + sg * N[:, 1, None] * k, p[:, 0, None] + X0 + sg * N[:, 0, None] * k], order=1); far.append(np.where((v < .5).any(1), k[np.argmax(v < .5, 1)], 45))
            ok = (far[0] + far[1] < 72) & (far[0] + far[1] > 34) & (np.minimum(*far) > 4) & (loop | ((np.arange(n) > 24) & (np.arange(n) < n - 24))); i = np.arange(n); mv = np.interp(i, i[ok], ((far[0] - far[1]) / 2)[ok]) if ok.any() else np.zeros(n); p = p + N * G1(mv, 7, mode=m)[:, None]; h = G1(np.interp(i, i[ok], ((far[0] + far[1]) / 2)[ok]), 7, mode=m) if ok.any() else h
            if loop: p[-1] = p[0]
        t = np.gradient(p, axis=0); t /= np.hypot(*t.T)[:, None] + 1e-9; S_ = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; gx, gy = xx - X0, yy - Y0; far = (gx[..., None] - p[:, 0]) ** 2 + (gy[..., None] - p[:, 1]) ** 2; cut = int(n * .66) if c in '69' else n
        for lo, hi in ((0, cut), (cut, n)): # 6 and 9 cross themselves: two parts that blend, one line
          if lo == hi: continue
          i = lo + far[..., lo:hi].argmin(-1); g = np.stack([gx, gy], -1) - p[i]; al = (g * t[i]).sum(-1)
          v = (-g[..., 0] * t[i][..., 1] + g[..., 1] * t[i][..., 0]) / h[i]; out.append((S_[i] + (0 if loop else al), v, np.hypot(*np.moveaxis(g, -1, 0)) / h[i]))
    w = np.stack([np.exp(-(d - .2).clip(0) * 9) for _, _, d in out]); w /= w.sum(0) + 1e-12; return [(s, v, k) for (s, v, _), k in zip(out, w)]
if __name__ == '__main__':
    R = lambda f: np.concatenate([np.concatenate([f(str(r * 5 + i)) for i in range(5)], 1) for r in range(2)])
    def pic(c): a = shape(c); f = flow(c); st = sum(w * ((s % 30) < 15) for s, v, w in f); la = sum(w * (np.abs(v - np.round(v * 2) / 2) < .09) for s, v, w in f); return np.stack([a * st, a * la, a], -1)
    Image.fromarray((R(pic) * 255).clip(0, 255).astype('uint8')).save('build/digits.png')
