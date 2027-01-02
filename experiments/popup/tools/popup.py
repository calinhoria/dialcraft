"""popup.py: digits of folded paper that stand up from a page. p = Paper(c, hue): p.full (RGBA, finished), p.soft (its shadow), p.frame(kind, t) -> what the canvas shows t seconds after its start, NaN = hole. Kinds: zigzag, stand, fan, map"""
import sys, os, numpy as np, cv2; HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.append(HERE + '/../square-digits/tools')
from digits import shape, X0, Y0, DW, DH; from scipy.ndimage import distance_transform_edt as edt, gaussian_filter as G, map_coordinates
PX, PAD, S = 12, 10, 3; BW, BH = DW + 2 * PX, DH + 2 * PAD; AX, AY = [44 - PX, 228 - PX] * 2, [32 - PAD] * 2 + [248 - PAD] * 2; FPS = 16; KINDS = ('zigzag', 'stand', 'fan', 'map'); DONE = 3.3
q17 = lambda *v: np.array(v) * 17 / 255.; HUES = dict(coral=q17(15, 5, 5), sun=q17(15, 12, 1), mint=q17(1, 13, 12), white=q17(14, 14, 14), orange=q17(15, 8, 2), pink=q17(15, 7, 11), lime=q17(9, 13, 3), lilac=q17(11, 8, 15)); SHADE = q17(0, 1, 3)
small = lambda a: cv2.resize(a.astype('float32'), (BW, BH), interpolation=cv2.INTER_AREA); big = lambda a: cv2.resize(a.astype('float32'), (BW * S, BH * S), interpolation=cv2.INTER_CUBIC)
def grain(h, w, seed, k=1.): r = np.random.default_rng(seed); q = G(r.standard_normal((h, w)), (.8, 1.5)) + .7 * G(r.standard_normal((h, w)), (1.6, 3)); q = q - np.roll(q, (1, 1), (0, 1)); return 1 + .022 * k * (q / q.std())[..., None] # the tooth of thick paper, lit from the upper left
def sheet(o, m, col, seed, lift): # one more layer of paper on the page: shadow, bright cut edge, grain
    sh = G(np.roll(m.astype('float32'), (-lift, lift // 2), (0, 1)), lift * 1.1)[..., None] * .55; o = o * (1 - sh * ~m[..., None]); d = edt(m); c = np.array(col) * grain(*m.shape, seed) * (1 + .30 * np.exp(-(d - 1).clip(0) / .8))[..., None]; return np.where(m[..., None], c, o)
def page(): # a book page: night sky and four rows of hills
    yy, xx = np.mgrid[:514, :432]; o = np.array([.012, .165, .365]) * grain(514, 432, 1) * (1.10 - .30 * yy / 514)[..., None]
    for k, (y, a, w, f, col) in enumerate(((212, 26, 150, .5, (.03, .25, .50)), (262, 20, 210, 2.4, (.02, .295, .565)), (372, 24, 170, 4.0, (.02, .24, .485)), (462, 11, 230, 1.0, (.015, .19, .42)))): o = sheet(o, yy > y - a * np.sin(xx / w * np.pi + f) - a * .3 * np.sin(xx / w * 5 + f * 3), col, 10 + k, 7)
    return o.clip(0, 1)
def cloud(w): # a paper cloud with its shadow
    h = int(w * .62); n = 14; H, W_ = h + 2 * n, w + 2 * n; yy, xx = np.mgrid[:H * S, :W_ * S] / S; x, y = (xx - n) / w, (yy - n) / w; m = ((np.hypot(x - .2, y - .40) < .19) | (np.hypot(x - .5, y - .27) < .25) | (np.hypot(x - .79, y - .39) < .2) | ((np.abs(x - .5) < .31) & (np.abs(y - .47) < .12)) | (np.hypot(x - .2, y - .41) < .18)) & (y < .59); f = lambda a: cv2.resize(a.astype('float32'), (W_, H), interpolation=cv2.INTER_AREA); a = f(m); sh = .5 * G(np.roll(a, (5, 3), (0, 1)), 3.5); al = a + sh * (1 - a); c = np.array([.90, .91, .93]) * grain(H, W_, 5, .8); return np.dstack([(c * a[..., None]) / np.maximum(al, 1e-3)[..., None], al]).clip(0, 1)
def move(a, dy, dx): q = np.roll(a, (dy, dx), (0, 1)); q[:dy] = 0; q[:, :dx] = 0; return q # like np.roll, but nothing comes back on the other side
class Paper:
    def __init__(d, c, hue):
        d.c, d.hue = c, hue; d.col = HUES[hue]; d.m = np.pad(shape(c)[Y0:Y0 + DH, X0:X0 + DW], ((PAD, PAD), (PX, PX))).astype('float32'); low = np.nonzero(d.m[PAD + DH - 12] > .5)[0]; runs = np.split(low, np.nonzero(np.diff(low) > 1)[0] + 1); run = max(runs, key=len); d.tx = int(run.mean()); d.tab = np.zeros((BH, BW), bool); bot = np.nonzero(d.m[:, d.tx] > .5)[0].max() + 1; d.tab[bot - 1:BH - 1, d.tx - 14:d.tx + 14] = True; d.bot = PAD + DH
        M = big(d.m) > .5; a = small(M); g = grain(BH, BW, ord(c)); e = edt(M) / S; rim = small(.16 * np.exp(-((e - .6) / .7) ** 2) * (np.roll(M, (2 * S, 2 * S), (0, 1)) < M)); body = d.col * g + rim[..., None]; t = (d.tab & (a < .5))[..., None]; yy = np.mgrid[:BH, :BW][0]; fold = np.clip((yy - bot) / 8., 0, 1)[..., None]; body = np.where(t, d.col * (.62 + .26 * fold) * g, body); A = np.maximum(a, t[..., 0]); both = np.maximum(a, d.tab)
        d.soft = np.clip(.62 * G(move(both, 6, 5), 4.0, mode='constant') + .25 * G(move(both, 3, 2), 1.5, mode='constant'), 0, 1); d.body = np.dstack([body.clip(0, 1), A]); al = A + d.soft * (1 - A); d.full = np.dstack([(body * A[..., None] + SHADE * .5 * (d.soft * (1 - A))[..., None]) / np.maximum(al, 1e-3)[..., None], al]).clip(0, 1)
    def spring(d, t, a, b): return 0. if t <= 0 else 1 - np.exp(-a * t) * np.cos(b * t)
    def fold(d, kind, t): # -> source row, source column, light, back of the paper, height over the page; row or column -1 = nothing there
        yy, xx = np.mgrid[:BH, :BW] + .5; cx = BW / 2
        if kind in ('zigzag', 'stand', 'map'):
            V, K, L_, B_, Z = [np.full(BH, v, float) for v in (-1, 1, 0, 0, 0)]; rows = np.arange(BH) + .5
            if kind != 'map':
                N = 6 if kind == 'zigzag' else 1; L = DH / N; y = float(d.bot)
                for j in range(N):
                    p = d.spring(t - .09 * j, 2.0, 6.2) if N > 1 else d.spring(t, 1.6, 3.9); th = np.pi / 2 * (.07 + .93 * p); h = max(.8, L * np.sin(th)); dep = L * np.cos(th); on = (rows <= y) & (rows > y - h); v = (y - rows[on]) / h; z = dep * (v if j % 2 == 0 else 1 - v); V[on] = d.bot - L * (j + v) ; K[on] = 1 + (.0022 if N > 1 else .00085) * z; L_[on] = (-.42 if j % 2 == 0 else .30) * np.cos(th) * (1 if N > 1 else .9); Z[on] = np.abs(z) * (1 if N > 1 else .25); y -= h
            else:
                N = 4; L = DH / N
                for j in range(N):
                    u = np.clip((t - .24 * j) / .40, 0, 1); ph = np.pi * (u * u * (3 - 2 * u)); w = t - .24 * j - .40; ph -= .34 * np.exp(-3.2 * w) * np.sin(9 * w) if w > 0 else 0
                    if t < .24 * j: break
                    y = d.bot - j * L; h = -L * np.cos(ph); dep = L * np.sin(ph); on = (rows <= y) & (rows > y - h) if h > 0 else (rows > y) & (rows <= y - h); v = (y - rows[on]) / h if abs(h) > .5 else np.zeros(on.sum()); V[on] = d.bot - L * (j + v); K[on] = 1 + .0022 * dep * v; B_[on] = h < 0; L_[on] = (-.42 if h > 0 else -.16) * np.sin(ph); Z[on] = dep * v
            sy = np.repeat(V[:, None], BW, 1); return sy, (xx - cx) / K[:, None] + cx, np.repeat(L_[:, None], BW, 1), np.repeat(B_[:, None], BW, 1) > 0, np.repeat(Z[:, None], BW, 1)
        N = 6; L = DW / N; U, K, L_, Z = [np.full(BW, v, float) for v in (-1, 1, 0, 0)]; cols = np.arange(BW) + .5; W = []; T = []
        for j in range(N): p = d.spring(t - .08 * abs(j - 2.5), 2.0, 6.2); th = np.pi / 2 * (.07 + .93 * p); T.append(th); W.append(max(.8, L * np.sin(th)))
        x = d.tx - (d.tx - PX) * sum(W) / DW
        for j in range(N): on = (cols >= x) & (cols < x + W[j]); v = (cols[on] - x) / W[j]; z = L * np.cos(T[j]) * (v if j % 2 == 0 else 1 - v); U[on] = PX + L * (j + v); K[on] = 1 + .0022 * z; L_[on] = (-.42 if j % 2 == 0 else .30) * np.cos(T[j]); Z[on] = np.abs(z); x += W[j]
        return d.bot - (d.bot - yy) / K[None], np.repeat(U[None], BH, 0), np.repeat(L_[None], BH, 0), np.zeros((BH, BW), bool), np.repeat(Z[None], BH, 0)
    def frame(d, kind, t, shadow=True):
        sy, sx, li, back, z = d.fold(kind, t); m = (map_coordinates(d.m, [sy - .5, sx - .5], order=1, cval=0) > .5) & (sy >= 0) & (sx >= 0); li = np.round(li * 14) / 14; o = np.full((BH, BW, 3), np.nan, 'float32')
        if shadow: # a hard paper shadow; farther away where the paper stands off the page
            s = np.zeros((BH, BW), bool); far = np.round(z / 6).astype(int)
            for k in np.unique(far[m]): q = m & (far == k); s |= move(q, 4 + k, 3 + 2 * k)
            s |= move(d.tab, 2, 2); o[s] = SHADE
        o[d.tab] = d.tint(np.full((BH, BW), -3 / 14), back * False)[d.tab]; o[m] = d.tint(li, back)[m]; return o.clip(0, 1)
    def tint(d, li, back): c = d.col * np.where(li > 0, 1, 1 + li)[..., None] + (1 - d.col) * np.where(li > 0, li, 0)[..., None]; return np.where(back[..., None], (.45 * d.col + .5) * (1 + li)[..., None], c) # the paper in this light, front or pale back
def place(o, p, rgba): z = np.s_[AY[p]:AY[p] + BH, AX[p]:AX[p] + BW]; o[z] = o[z] * (1 - rgba[..., 3:]) + rgba[..., :3] * rgba[..., 3:]
