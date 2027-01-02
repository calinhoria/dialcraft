"""Foil balloons in the shape of a digit, each on a string that is tied to a gift box on the party table. At waking they come up from below the screen, limp, creased and small, fill with gas while they rise, overshoot a little, pull at the string and then float: they lean, bob and turn, LOOP pictures round.
column(s, p, i) -> what the canvas of place p shows in picture i, in the reference colour over the flat colour U (U = hole, the wall shows). The canvas is cut into TILES, one small movie each.
Shape: the digit thinned or swollen by its distance to the edge; volume: Poisson; light: a soft studio for foil."""
import sys, os, numpy as np, cv2; HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.append(HERE + '/../square-digits/tools'); import digits
from scipy.ndimage import distance_transform_edt as edt, gaussian_filter as gf
cv2.setNumThreads(1); CW, CH, DW, DH, K = 216, 240, 160, 180, 2; X, Y, H = [0, 216, 0, 216], [0, 0, 212, 212], [514, 514, 302, 302]; LEFT, TOP = [42, 230, 42, 230], [22, 22, 226, 226] # canvases; the digits on the screen
TILES = [(0, 0), (0, 240), (0, 480), (1, 0), (1, 240), (1, 480), (2, 0), (2, 240), (3, 0), (3, 240)]; HOME = [0, 3, 6, 8] # (place, from this line of its canvas on); the tile in which the finished digit floats
TIE = [(116, 436), (311, 436)]; SHOW, LOOP = 46, 80; N = SHOW + LOOP; CAN = ['012', '0123456789', '012345', '0123456789']; JOBS = [(p, c) for p in range(4) for c in CAN[p]]; START, RISE = [0, .10, .74, .86], [1.15, 1.15, 1.05, 1.05]; WALL, STRING = np.array([.94, .86, .77]), np.array([.62, .10, .34]); PX, PY, PW, PH = 28, 24, 216, 232 # room around the digit in its own frame
HUES = dict(pink=(1, .14, .55), orange=(1, .48, .08), turquoise=(.05, .72, .80), lilac=(.64, .40, .90), royal=(.10, .34, .95), yellow=(1, .76, .06), lime=(.45, .80, .12), red=(.96, .16, .20)); PRINT = dict(yellow=(1, .14, .50)); WHITE = (1, .97, .94) # what is printed on a balloon
class Look: pass # the colours a movie is drawn in: for the encoder far apart (REF), for a still picture the real ones
def look(hue=None, printed=True): o = Look(); o.k, o.u, o.cord, o.dot = (HUES['pink'], np.array([.85, .80, 0.]), np.array([0., 0., 0.]), (.10, .85, .30)) if hue is None else (HUES[hue], WALL, STRING, PRINT.get(hue, WHITE) if printed else HUES[hue]); return o
REF = look()
e = lambda u: (lambda q: q * q * (3 - 2 * q))(np.clip(u, 0, 1))
def ramp(t, k): # how foil of this colour looks from shadow to gloss
    k = np.array(k); t = np.asarray(t)[..., None]; T = [0, .30, .58, .80, 1]; C = [k ** 1.25 * .34, k ** 1.1 * .70, k, k * .58 + .42, k * .05 + .95]; i = np.stack([np.interp(t[..., 0], T, [c[j] for c in C]) for j in range(3)], -1); return i.clip(0, 1)
def plain(c): m = digits.paper.mask(c)[5:201, 8:168]; return np.pad(cv2.resize(m, (DW * K, DH * K), interpolation=cv2.INTER_AREA), ((PY * K, (PH - PY - DH) * K), (PX * K, (PW - PX - DW) * K)))
def knot(c): m = plain(c)[:(PY + DH) * K]; x = np.nonzero(m[-12 * K:].max(0) > .5)[0]; r = np.split(x, np.nonzero(np.diff(x) > 1)[0] + 1); r = max(r, key=len); return (r[0] + r[-1]) / 2 / K, PY + DH
class Skin: # one digit, blown up as far as g says
    def __init__(s, c):
        s.c = c
        m = plain(c) > .5; s.sd = (edt(m) - edt(~m)).astype('float32') / K; s.kx, s.ky = knot(c); r = np.random.default_rng(40 + int(c)); h, w = m.shape; cs, _ = cv2.findContours(m.astype('uint8'), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE); arc = np.zeros((h, w), 'float32'); edge = np.zeros((h, w), bool)
        for q in cs: q = q[:, 0]; L = len(q); n = max(3, round(L / K / 15)); j = gf(r.normal(size=L), 22, mode='wrap'); arc[q[:, 1], q[:, 0]] = np.arange(L) / L * n * 2 * np.pi + j / j.std() * .9; edge[q[:, 1], q[:, 0]] = True
        iy, ix = edt(~edge, return_distances=False, return_indices=True); s.arc = arc[iy, ix]; q = [gf(r.normal(size=(h, w)), a) for a in ((20, 44), (40, 20), (8, 8))]; s.crease = sum(v / v.std() * a for v, a in zip(q, (7.5, 6.5, 0))).astype('float32'); s.yy, s.xx = np.mgrid[:h, :w].astype('float32') / K; s.keep = {}; s.prints = {}
    def print(s, kind): # large dots or stars, cut off at the edge like real print
        if kind in s.prints: return s.prints[kind]
        r = np.random.default_rng(8); o = np.zeros(s.xx.shape, 'float32'); step = 46
        for j in range(-1, 8):
            for i in range(-1, 7):
                x, y = PX + 14 + i * step + (j % 2) * step / 2, PY + 16 + j * step * .86; rr = np.hypot(s.xx - x, s.yy - y); yi, xi = int(round(y * K)), int(round(x * K))
                if not (0 <= yi < s.sd.shape[0] and 0 <= xi < s.sd.shape[1]) or s.sd[yi, xi] < 11: continue # only those that lie well inside
                if kind == 0: o = np.maximum(o, np.clip((10 - rr) * K + .5, 0, 1)); continue
                a = np.arctan2(s.xx - x, -(s.yy - y)) + [0, .35, -.3][(i + j) % 3]; q = np.abs((a / (2 * np.pi / 5) + .5) % 1 - .5) * 2; edge = 14.5 * 6.6 * np.sin(np.pi / 5) / (6.6 * np.sin(np.pi / 5 * (1 - q) + 0) + 14.5 * np.sin(np.pi / 5 * q)); o = np.maximum(o, np.clip((edge - rr) * K * .7 + .5, 0, 1))
        o = o * np.clip((s.sd - 4) * K * .7, 0, 1); s.prints[kind] = o; return o
    def at(s, g):
        k = round(float(g) * 60) / 60
        if k in s.keep: return s.keep[k]
        sd = s.sd + 1.2 - 8.5 * (1 - k); t = s.yy - s.ky + 3; hw = np.interp(t, [0, 4, 12], [6, 3.2, 7]); tail = np.where((t > -3) & (t < 12), np.minimum(hw - np.abs(s.xx - s.kx), 12 - t), -9); sd = np.maximum(sd, tail); cov = np.clip(sd * K + .5, 0, 1)
        m = cv2.resize((sd > 0).astype('float32'), (PW, PH), interpolation=cv2.INTER_AREA); u = np.zeros((PH, PW), 'float32')
        for _ in range(1500): u[1:-1, 1:-1] = ((u[:-2, 1:-1] + u[2:, 1:-1] + u[1:-1, :-2] + u[1:-1, 2:]) * .25 + .25) * (m[1:-1, 1:-1] > .5)
        h = np.sqrt(cv2.resize(u, (PW * K, PH * K), interpolation=cv2.INTER_CUBIC).clip(0) * 4) * (.22 + .78 * k); near = np.exp(-np.maximum(sd, 0) / 7.); h = h + near * np.sin(s.arc) * (.8 + 1.2 * (1 - k)) * np.clip(sd / 3, 0, 1) + s.crease * (1 - k) ** 1.2 * np.clip(sd / 8, 0, 1); h = cv2.GaussianBlur(h.astype('float32'), (0, 0), 1.5 * K)
        gy, gx = np.gradient(h, 1 / K); nz = 1 / np.sqrt(gx ** 2 + gy ** 2 + 1); s.keep[k] = tuple(v.astype('float32') for v in (cov, -gx * nz, -gy * nz)); return s.keep[k]
def wall(): # the picture behind: a step back from the balloons (a little softer and paler), no confetti where the date stands
    a = cv2.resize(cv2.imread(HERE + '/art/party.png')[..., ::-1].astype('float32') / 255, (432, 514), interpolation=cv2.INTER_AREA); b = a.copy(); y0, y1, x0, x1 = 468, 492, 156, 276; m = np.zeros((514, 432), 'uint8'); z = a[y0:y1, x0:x1]; m[y0:y1, x0:x1] = cv2.dilate((np.abs(z - np.median(z, (0, 1))).max(-1) > .10).astype('uint8'), np.ones((5, 5))); m = cv2.medianBlur(m, 3); m[y0:y1, x0:x1] |= cv2.dilate((np.abs(z - np.median(z, (0, 1))).max(-1) > .10).astype('uint8'), np.ones((5, 5))); a = cv2.inpaint((a * 255).round().astype('uint8'), m, 4, cv2.INPAINT_TELEA).astype('float32') / 255
    k = (1 - e((np.mgrid[:514, :432][0] - 410) / 12))[..., None]; far = cv2.GaussianBlur(a, (0, 0), 1.3); far = far * .84 + WALL * .16; return (a * (1 - k) + far * k).astype('float32')
def dotted(t, k): # print on a balloon: in the shade as the balloon is, without its gloss lines
    return ramp(.30 + .9 * np.asarray(t) * .58, k) if min(k) > .9 else ramp(t, k)
def light(nx, ny, turn): # shiny party balloons: a big soft window at the upper left, a smaller one at the right, the bright room from below
    nx = nx + turn; nz = np.sqrt((1 - nx ** 2 - ny ** 2).clip(0, 1)); lam = (-.38 * nx - .55 * ny + .74 * nz).clip(0, 1); t = .14 + .50 * lam; box = lambda x, y, w, h, s: e((w - np.abs(nx - x)) / s + .5) * e((h - np.abs(ny - y)) / s + .5)
    t += .50 * box(-.40, -.46, .17, .17, .16) + .16 * box(.52, -.34, .10, .14, .16) + .15 * np.exp(-(((ny - .78) / .17) ** 2)); return t.clip(0, 1)
def pose(p, i, ky, kx): # fill, size, place of the knot, lean, bend, turn
    t = i / 16 - START[p]; u = np.clip(t / RISE[p], 0, 1); f = .4 * u + .6 * np.sin(np.pi / 2 * u); g = e(.15 + .85 * u) if u else 0.; s = max(0., t - RISE[p]); y1 = TOP[p] + DH; y0 = 514 + .42 * DH + 12; over = (y0 - y1) * .4 / RISE[p] / 9; ring = np.exp(-2.8 * s) * np.sin(9 * s) * (1 - e((i - 34) / 10)) * (s > 0); r0 = START[p] + RISE[p]; w = e((i / 16 - r0) / (SHOW / 16 - r0)); ph = 2 * np.pi * (i - SHOW) / LOOP + [0, .7, 1.5, 2.1][p]
    y = y0 + (y1 - y0) * f - over * ring; return dict(g=g, sc=.40 + .60 * e(u) ** 1.15, y=y + w * 2.0 * np.sin(ph + 1.3 + p), x=way(p, y, LEFT[p] - PX + kx) + w * (2.6 * np.sin(ph) + .6 * np.sin(2 * ph + p)), th=np.radians((1 - u) * 9 * np.sin(7 * t + 2 * p + 1) + w * 1.6 * np.sin(ph - .5) + ring * 2.0 * (-1) ** p), bend=(1 - g) * 22 * np.cos(6 * t + 2 * p), turn=w * .09 * np.sin(ph + 1.0), calm=e((u - .62) / .36))
def way(p, y, kx): # the line along which a balloon rises and its string stays: straight up from the gift, then over to its place
    tx, ty = TIE[p % 2]; return tx + (kx - tx) * (e((305 - np.asarray(y, float)) / 95) if p < 2 else np.clip((ty - np.asarray(y, float)) / (ty - TOP[p] - DH), 0, 1))
def kind(p, c): return (p + int(c)) % 2 # dots or stars
REST = dict(g=1., sc=1., th=0., bend=0., turn=.03, calm=1.)
def frame(s, p, i, L=REF, printed=True, cord=True): # (H, 216, 3); i None: at rest
    q = pose(p, i, s.ky, s.kx) if i is not None else dict(REST, x=LEFT[p] - PX + s.kx, y=TOP[p] + DH); hh = H[p]; cov, nx, ny = s.at(q['g']); yy, xx = np.mgrid[:hh * K, :CW * K].astype('float32') / K; ox, oy = q['x'] - X[p], q['y'] - Y[p]; A_, B_ = xx - ox, yy - oy; co, si = np.cos(q['th']), np.sin(q['th']); A_, B_ = (A_ * co + B_ * si) / q['sc'], (-A_ * si + B_ * co) / q['sc']; A_ = A_ - q['bend'] * (np.minimum(B_, 0) / DH) ** 2; mx, my = ((A_ + s.kx) * K).astype('float32'), ((B_ + s.ky) * K).astype('float32')
    S = lambda a: cv2.remap(a, mx, my, cv2.INTER_LINEAR, borderValue=0); A = S(cov)[..., None]; t = light(S(nx), S(ny), q['turn']); t = .55 + (t - .55) * (.42 + .58 * q['calm']); rgb = ramp(t, L.k); D = S(s.print(kind(p, s.c)))[..., None] * e((1.02 - t[..., None]) / .25) * e((q['sc'] - .5) / .25); rgb = rgb * (1 - D) + dotted(t, L.dot) * D if printed else rgb; st = np.zeros((hh * K, CW * K), 'float32'); ty = TIE[p % 2][1]; top = q['y'] + 9 * q['sc']
    if top < ty and cord: # the string: still from a fixed point down, above it it goes along with the knot
        v = np.linspace(top, ty, 60); still = 239 if p < 2 else ty; kx = LEFT[p] - PX + s.kx; x = way(p, v, kx); x = x + (q['x'] - 9 * si - way(p, top, kx)) * np.clip((still - v) / max(1, still - top), 0, 1); z = np.stack([x - X[p], v - Y[p]], 1) * K * 16; cv2.polylines(st, [np.rint(z).astype('int32')], False, .95, round(1.9 * K), cv2.LINE_AA, 4)
    st = st[..., None]; a = L.u * (1 - st) + L.cord * st; a = a * (1 - A) + rgb * A; return cv2.resize(a.astype('float32'), (CW, hh), interpolation=cv2.INTER_AREA)
def cut(c, p, hue, printed, cord=True): # at rest, with see-through surroundings
    s = Skin(c); L = look(hue, printed); L.u = np.zeros(3); a = frame(s, p, None, L, printed, cord); L.u = np.ones(3); A = 1 - (frame(s, p, None, L, printed, cord) - a).mean(-1); return np.dstack([a / np.maximum(A, 1e-4)[..., None], A]).clip(0, 1)
def tiles(p, c, pictures=range(N)): # {number of the tile: pictures (n, 240, 216, 3)}
    s = Skin(c); T = [k for k, t in enumerate(TILES) if t[0] == p]; o = {k: np.broadcast_to(REF.u, (len(pictures), CH, CW, 3)).astype('float32').copy() for k in T}
    for n, i in enumerate(pictures):
        a = frame(s, p, i if i < SHOW else i)
        for k in T: b = a[TILES[k][1]:TILES[k][1] + CH]; o[k][n, :len(b)] = b
    return o
if __name__ == '__main__':
    load = lambda f: cv2.resize(cv2.imread(f)[..., ::-1].astype('float32') / 255, (432, 514), interpolation=cv2.INTER_AREA); rows = []; W = [load(f) for f in sys.argv[1:]]
    sk = [Skin(c) for c in '1009']
    for wall, i, hue in [(w, 60, h) for w, h in zip(W, (('yellow', 'pink', 'turquoise', 'orange'), ('pink', 'royal', 'orange', 'lilac'), ('turquoise', 'yellow', 'lime', 'pink'), ('red', 'turquoise', 'royal', 'yellow')))]:
        S = wall.copy()
        for p in range(4): L = look(hue[p]); f = frame(sk[p], p, i, L, (p + len(rows)) % 3 != 2); m = np.s_[Y[p]:Y[p] + H[p], X[p]:X[p] + CW]; S[m] = np.where((np.abs(f - L.u).max(-1) < .01)[..., None], S[m], f)
        rows.append(S)
    cv2.imwrite(HERE + '/build/look.png', (np.concatenate(rows, 1)[..., ::-1] * 255).clip(0, 255).astype('uint8'))
