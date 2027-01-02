"""serpents.py: every digit is a snake. d = Snake(c, kind): d.frame(t) -> the colours on the canvas (NaN = ground), d.scales[k] -> darkness over them in STEPS steps of one scale (gaps, round body, shadow on the ground), d.end = where the head comes to lie"""
import sys, os, numpy as np, cv2; HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.append(HERE + '/../square-digits/tools')
from digits import shape, flow, LINES, X0, Y0, DW, DH, CH, CW; from scipy.ndimage import distance_transform_edt as edt, gaussian_filter as G
PX, PAD, S = 12, 10, 2; BW, BH = DW + 2 * PX, DH + 2 * PAD; AX, AY = [44 - PX, 228 - PX] * 2, [32 - PAD] * 2 + [248 - PAD] * 2; FPS, STEPS, NOSE, IN, ROWS = 16, 8, 26., 2.1, 9
c17 = lambda *v: np.array(v) * 17 / 255.; KINDS = dict(emerald=(c17(2, 12, 5), c17(14, 15, 2)), coral=(c17(15, 3, 2), c17(4, 4, 5), c17(15, 14, 11)), python=(c17(15, 11, 0), c17(15, 15, 11)), blue=(c17(1, 8, 15), c17(3, 3, 5))); TURN = dict(emerald=8, coral=8, python=6, blue=5); RING = {'0': (36, dict(emerald=9, coral=9, python=6, blue=6)), '8': (30, dict(emerald=10, coral=10, python=6, blue=5))}; SHOW, LOOP = 34, 96 # a pattern is so many scales long; a ring is a whole number of patterns; in LOOP pictures the body glides by one pattern
fit = lambda a: np.pad(a[Y0 - PAD:], ((0, 2), (0, 0)), mode='edge') if a.shape[0] == CH else a; up = lambda a: cv2.resize(a.astype('float32'), (BW * S, BH * S), interpolation=cv2.INTER_LINEAR); small = lambda a: cv2.resize(a.astype('float32'), (BW, BH), interpolation=cv2.INTER_AREA); st = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def ground(): return cv2.resize(cv2.imread(HERE + '/art/ground.png')[..., ::-1], (432, 514), interpolation=cv2.INTER_AREA).astype('float32') / 255
def heads(): # the four heads, cut out of their magenta
    a = cv2.imread(HERE + '/art/heads.png')[..., ::-1].astype('float32') / 255; h, w = a.shape[0] // 2, a.shape[1] // 2; out = {}
    for i, k in enumerate(('emerald', 'coral', 'python', 'blue')):
        q = a[i // 2 * h:i // 2 * h + h, i % 2 * w:i % 2 * w + w]; key = np.minimum(q[..., 0], q[..., 2]) - q[..., 1]; al = 1 - st(.25, .8, key); al *= cv2.erode((al > .5).astype('uint8'), np.ones((3, 3), 'uint8')); rgb = q.copy(); m = key > .08; rgb[..., 0][m & (al < .98)] = np.minimum(q[..., 0], q[..., 1] + .1)[m & (al < .98)]; rgb[..., 2][m & (al < .98)] = np.minimum(q[..., 2], q[..., 1] + .1)[m & (al < .98)]; y, x = np.nonzero(al > .5); z = np.s_[y.min():y.max() + 1, x.min():x.max() + 1]; out[k] = np.dstack([rgb, al])[z]
    return out
class Snake:
    def __init__(d, c, kind):
        d.c, d.kind = c, kind; d.m = fit(shape(c)); M = up(d.m) > .5; F = [[up(fit(q)) for q in f] for f in flow(c)]; near = [np.repeat(np.repeat(fit(f[0]), S, 0), S, 1) for f in flow(c)]; [f.__setitem__(0, np.where(np.abs(f[0] - k) > 4, k, f[0])) for f, k in zip(F, near)]; own = np.argmax([w for _, _, w in F], 0); n = len(LINES[c]); ln = [i // (len(F) // n) for i in range(len(F))]; base, ends, L = [0.] * n, [0.] * n, [0.] * n; d.ring = len(F) == 1 and np.allclose(LINES[c][0][0], LINES[c][0][-1]) or c == '8'
        for i in range(1, n if len(F) == n else 1): # a later part of the body lies over the earlier ones
            s, v, _ = F[i]; top = M & (np.abs(v) < .97) & (s > -12) & (s < np.hypot(*np.diff(np.array(LINES[c][i], float), axis=0).T).sum() * 1.02 + 14); own[top] = i
        if c in '69':
            s = np.where(own == 0, F[0][0], F[1][0]); cut = np.zeros(M.shape, bool)
            for a, b in ((np.s_[1:], np.s_[:-1]), (np.s_[:, 1:], np.s_[:, :-1])): q = np.abs(s[a] - s[b]) > 8; cut[a] |= q
            _, lab, sz, _ = cv2.connectedComponentsWithStats((M & ~cut).astype('uint8'), connectivity=4); d.splinter = M & ((sz[lab, 4] < 1500) | cut); ok = M & ~d.splinter; far, ix = edt(~ok, return_indices=True); k = ix[0], ix[1]; d.fill = k
        for i in range(n): s = np.concatenate([F[j][0][(own == j) & M] for j in range(len(F)) if ln[j] == i]); L[i] = s.max()
        parts = [[0, 1], [2]] if c == '4' else [[i] for i in range(n)] if c == '8' else [list(range(n))]
        d.s, d.v, d.len, d.per = np.zeros(M.shape), np.zeros(M.shape), np.zeros(M.shape), np.zeros(M.shape); d.total = 0
        for p in parts:
            b = 0.
            for i in p: base[i] = b; b += L[i]
            m, turn = RING.get(c, (0, TURN)); per = b / m * turn[kind] if m else 11. * turn[kind]; d.n = turn[kind]
            for j in range(len(F)):
                if ln[j] in p: o = own == j; d.s[o], d.v[o] = F[j][0][o] + base[ln[j]], F[j][1][o]; d.len[o] = b; d.per[o] = per
            d.total = max(d.total, b)
        if c in '69': d.s, d.v = np.where(d.splinter, d.s[d.fill], d.s), np.where(d.splinter, d.v[d.fill], d.v)
        if c in '08': d.s = (d.s - d.len / 4) % np.maximum(d.len, 1) # the rings close at the top
        if c == '1': d.s, d.v = np.where(M, d.len - d.s, 0), -d.v # up from the ground
        jump = np.zeros(M.shape, bool)
        for a, b in ((np.s_[1:], np.s_[:-1]), (np.s_[:, 1:], np.s_[:, :-1])): q = np.abs(d.s[a] - d.s[b]); jump[a] |= (q > 12) & (np.abs(q - d.len[a]) > 12) & M[a] & M[b]
        _, lab, sz, _ = cv2.connectedComponentsWithStats(jump.astype('uint8')); jump &= sz[lab, 4] > (150 if c in '69' else 60) # only real crossings
        d.cross = edt(~jump) / S if jump.any() else np.full(M.shape, 99.)
        d.M = M; d.P = np.maximum(d.per, 1e-6) / d.n; d.per = np.maximum(d.per, 1e-6); d.q = np.arcsin(np.clip(d.v, -.995, .995)) / (np.pi / 2) * ROWS / 2; e = np.array({'0': (80, 23), '8': (80, 22), '1': (28, 24)}.get(c, LINES[c][-1][-1]), float); inside = edt(d.m > .5); yy, xx = np.mgrid[:BH, :BW]; near = np.hypot(xx - e[0] - PX, yy - e[1] - PAD); cand = inside > inside.max() * .6; near[~cand] = 1e9; y, x = np.unravel_index(near.argmin(), near.shape); d.end = (int(x), int(y)); d.scales = [d.dark(k / STEPS) for k in range(STEPS)]
    def dark(d, f): # f: how far along one scale
        u = f * d.P + d.len + NOSE + 4 - d.s; A, B = u / d.P + d.q / 2, u / d.P - d.q / 2; a, b = A % 1, B % 1; gap = np.minimum(np.minimum(a, 1 - a), np.minimum(b, 1 - b)); lie = (a + b) / 2; v = np.clip(d.v, -1, 1); gy, gx = np.gradient(G(d.v, 1.2)); n = np.hypot(gx, gy) + 1e-6; side = -(gx / n * -.5 + gy / n * -.75) * v; dist = edt(d.M) / S; v = np.sign(v) * np.minimum(np.abs(v), 1 - .75 * np.clip(dist / 28, 0, 1)) if d.c in '69' else v
        up_ = np.clip(.5 - .62 * side * -1, 0, 1); body = (.16 + .84 * np.sqrt(1 - .96 * v * v)) * (.56 + .44 * up_) * st(-1, 7, dist) ** .6 * (1 - .78 * np.exp(-(d.cross / 3.2) ** 2)); scale = (.30 + .70 * st(.02, .13, gap)) * (.62 + .38 * st(.1, .8, lie)); wet = st(.22, .40, gap) * st(.35, .75, lie) * np.exp(-((side * -1 + .38) / .22) ** 2); light = np.clip(body * scale * 1.34 + .30 * wet, 0, 1); far = edt(~d.M) / S; al = np.where(d.M, 1 - light, .96 * np.exp(-(far / 5.) ** 2)); return small(al)
    def front(d, t): # way of the nose: in with a swing, and the body keeps gliding, one pattern in LOOP pictures
        x = np.clip(t / IN, 0, 1); return (d.len + NOSE + 4) * (1 - (1 - x) ** 2.1) + d.per * np.maximum(t, 0) * FPS / LOOP
    def phase(d, t): return int(np.floor(float(((d.front(t) - d.len - NOSE - 4) / d.P)[d.M].flat[0]) % 1 * STEPS + 1e-4)) % STEPS
    def frame(d, t):
        u = d.front(t) - d.s; on = d.M & (u > NOSE * (1 - np.sqrt(1 - np.clip(d.v, -1, 1) ** 2))); A, B = np.floor(u / d.P + d.q / 2), np.floor(u / d.P - d.q / 2); uc, qc = (A + B + 1) / 2 * d.P, A - B; w = uc / d.per % 1; col = KINDS[d.kind]; o = np.broadcast_to(col[0], u.shape + (3,)).copy()
        if d.kind == 'emerald': o[np.abs(np.abs(2 * w - 1) * 2 - 1 - qc / 3.1) < .30] = col[1]
        elif d.kind == 'coral': o[(w > .50) & (w < .96)] = col[1]; o[(w > .635) & (w < .83)] = col[2]
        elif d.kind == 'python': o[:] = col[1]; w2 = (w + .5) % 1; o[((w - .5) / .41) ** 2 + ((qc - 2.2) / 2.3) ** 2 < 1] = col[0]; o[((w2 - .5) / .41) ** 2 + ((qc + 2.2) / 2.3) ** 2 < 1] = col[0]
        else: o[(w + qc * .085) % 1 < .34] = col[1]
        o = o[S // 2::S, S // 2::S].astype('float32'); o[~on[S // 2::S, S // 2::S]] = np.nan; return o
    def eyes(d, t): # where the two eyes ride while the snake comes in (None: they are not there any more)
        u = d.front(t) - d.s
        if t <= 0 or t > IN * .9: return []
        out = []
        for g in ((-.48, .48)):
            for part in [d.len.max()]: far = np.where(d.M & (d.len == part), np.abs(u - 17) + 26 * np.abs(d.v - g), 1e9); y, x = np.unravel_index(far.argmin(), far.shape); out += [(x / S, y / S)] if far[y, x] < 5 else []
        return out
def eye(): # one eye, 11 points wide
    n = 88; yy, xx = (np.mgrid[:n, :n] - n / 2 + .5) / 8; q = np.hypot(xx, yy); o = np.zeros((n, n, 4), 'float32'); o[..., 3] = q < 5.2; o[q < 4.1, :3] = (1, .82, .12); o[(q < 4.1) & (q > 3.2), :3] = (.85, .5, .05); o[np.abs(xx) < 1.1 * np.sqrt(np.clip(1 - (yy / 3.9) ** 2, 0, 1)), :3] = 0; return cv2.resize(o, (11, 11), interpolation=cv2.INTER_AREA)
def place(o, p, rgba): z = np.s_[AY[p]:AY[p] + BH, AX[p]:AX[p] + BW]; o[z] = o[z] * (1 - rgba[..., 3:]) + rgba[..., :3] * rgba[..., 3:]
def stick(o, im, x, y): # a small see-through picture with its middle at x, y
    h, w = im.shape[:2]; x, y = int(round(x - w / 2)), int(round(y - h / 2)); q = im[max(0, -y):514 - y, max(0, -x):432 - x]; z = np.s_[max(0, y):max(0, y) + q.shape[0], max(0, x):max(0, x) + q.shape[1]]; o[z] = o[z] * (1 - q[..., 3:]) + q[..., :3] * q[..., 3:]
def head(im, w, tongue): # one head picture: shadow under it, tongue 0 .. 3
    h = round(im.shape[0] * w / im.shape[1]); W_, H = w + 24, h + 52; a = cv2.resize(np.dstack([im[..., :3] * im[..., 3:], im[..., 3]]), (w, h), interpolation=cv2.INTER_AREA); o = np.zeros((H, W_, 4), 'float32'); al = np.zeros((H, W_), 'float32'); al[12:12 + h, 12:12 + w] = a[..., 3]; sh = np.clip(G(np.roll(al, (7, 2), (0, 1)), 5) * .95, 0, 1); o[..., 3] = sh
    if tongue:
        z = 4; t = np.zeros((H * z, W_ * z), 'uint8'); x0, y0, n = W_ * z // 2, int((12 + h * .93) * z), (0, 9, 17, 25)[tongue] * z * w // 80; f = lambda *p: cv2.line(t, p[0], p[1], 255, max(4, int(2.6 * z * w / 80)), cv2.LINE_AA); f((x0, y0), (x0, y0 + n)); m = (4, 6, 9)[tongue - 1] * z * w // 80; f((x0, y0 + n), (x0 - m * 2 // 3, y0 + n + m)); f((x0, y0 + n), (x0 + m * 2 // 3, y0 + n + m)); t = cv2.resize(t, (W_, H), interpolation=cv2.INTER_AREA)[..., None] / 255.; o = o * (1 - t) + np.array([.86, .10, .16, 1]) * t
    q = np.zeros_like(o); q[12:12 + h, 12:12 + w] = a; o = q + o * (1 - q[..., 3:]); return np.dstack([o[..., :3] / np.maximum(o[..., 3:], 1e-3), o[..., 3]]).clip(0, 1)
