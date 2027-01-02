"""Cloth: a flat, tight cloth; solid digits push up from behind it until the cloth shows their shape. A height field lit low from the upper left. The colour is a variable: the movie only knows how bright a place is."""
import sys, os, subprocess, numpy as np, cv2; HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, HERE + '/../sun-smoke/tools')
from multiprocessing import get_context; from scipy.ndimage import gaussian_filter as gf; from PIL import Image; import screen; from screen import *; HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); screen.HERE = HERE; rects.B = HERE + '/build/enc-cloth'; from digits import shape, X0, Y0, DW, DH; from hues import tone
cv2.setNumThreads(1); e = lambda u: (lambda q: q * q * (3 - 2 * q))(np.clip(u, 0, 1)); blur = lambda a, s: cv2.GaussianBlur(a.astype('float32'), (0, 0), float(s), borderType=cv2.BORDER_REPLICATE)
AT_ = [0, .12, .23, .33, .44, .55, .66, .78, .92] # how light a place is; .33 is the flat cloth
CLOTH = { # shades the watch can show (16 steps a channel), picked by hand: from the shadow over the flat cloth to the lightest side of a digit
    'midnight blue': [(0, 0, 1), (0, 0, 2), (0, 1, 3), (0, 1, 5), (1, 3, 8), (3, 5, 10), (6, 8, 12), (9, 11, 14), (11, 12, 14)],
    'emerald': [(0, 0, 0), (0, 1, 0), (0, 2, 1), (0, 3, 1), (1, 5, 2), (2, 8, 4), (4, 10, 6), (8, 13, 9), (11, 14, 12)],
    'gold': [(0, 0, 0), (1, 1, 0), (2, 1, 0), (3, 2, 0), (5, 4, 1), (8, 6, 2), (10, 8, 3), (13, 10, 5), (14, 12, 8)],
    'violet': [(0, 0, 1), (1, 0, 2), (2, 0, 3), (3, 0, 5), (5, 1, 8), (7, 3, 10), (10, 6, 12), (12, 9, 14), (13, 11, 15)],
    'crimson': [(1, 0, 0), (2, 0, 0), (3, 0, 0), (4, 0, 1), (7, 1, 2), (10, 3, 4), (12, 6, 6), (13, 9, 9), (14, 11, 11)]}
def ramp(shades, n=256):
    x = np.linspace(0, AT_[-1], n); C = np.array(shades, 'float32'); T = np.stack([np.interp(x, AT_, C[:, c]) for c in range(3)], 1); near = np.abs(x[:, None] - np.array(AT_)).argmin(1); T = np.rint(T) / 15
    return lambda i: T[np.clip(i / AT_[-1] * (n - 1), 0, n - 1).astype(int)]
SLOW = 1.0; M = 80; ORDER = [(0, .0), (1, .3), (2, .6), (3, .9)]; DUR = 3.0
def plan(total=328, least=34):
    T = np.arange(M + 8) / 16; w = np.stack([e((T - a + .15) / .3) * (1 - .85 * e((T - a - 2.2) / .9)) + .05 for _, a in ORDER]); return (least + (total - 4 * least) * w / w.sum(0)).astype(int)
CW_, CH_, STEP, PAD = 128, 149, 4, 10; TAG = os.environ.get('TAG', ''); LIFT = float(os.environ.get('LIFT', .20)) # the digits are the same cloth, only a little lighter # the sheet: a thread every 4 points (finer threads fold into scratches), 40 points wider than the screen on every side
def sheet(time, seed): # the sheet as a film, calculated by sheet.c
    f = f'{HERE}/build/sheet{TAG}-{time}-{seed}'; gx, gy = np.meshgrid(((np.arange(CW_) - PAD) * STEP).astype('float32'), ((np.arange(CH_) - PAD) * STEP).astype('float32')); ms = []
    for p, _ in ORDER:
        x, y = PLACE[p]; s = shape(time[p]); m = np.zeros((514, 432), 'float32'); w = min(s.shape[1], 432 - x); m[y:y + s.shape[0], x:x + w] = s[:, :w]; ms.append(m)
    np.stack([cv2.remap(blur(m, 2.5), gx, gy, cv2.INTER_LINEAR, borderValue=0) for m in ms]).tofile(f + '.in'); subprocess.run([HERE + '/build/sheet', f + '.in', ','.join(str(t) for _, t in ORDER), f + '.out'], check=True, env={**os.environ, 'DUR': str(DUR)}); return np.fromfile(f + '.out', 'float32').reshape(-1, CH_, CW_, 3), np.max(ms, 0), ms
_q = np.random.default_rng(1); _f = lambda sx, sy: (lambda n: n / n.std())(cv2.GaussianBlur(_q.normal(size=(514, 432)).astype('float32'), (0, 0), sigmaX=sx, sigmaY=sy))
WEAVE = np.rint(np.clip(.055 * np.where((xx.astype(int) + yy.astype(int)) % 4 < 2, 1, -1) + .045 * _f(.5, 2.6) + .045 * _f(2.6, .5), -.18, .18) / .03) * .03 # threads, as a see-through picture that lies still over the canvas: it costs no rectangles
def woven(a): w = WEAVE[..., None]; return np.where(w < 0, a * (1 + w * 1.5), a + (1 - a) * w * .55 * np.clip(a.max(-1, keepdims=True) * 2, .3, 1) * 0 + a * w * 1.2)
def glance(a): # a flat sheet; the digits rise under it, it is drawn in and folds
    time, seed, name = a; S, full, ms = sheet(time, seed); DD = [blur(m, 2.2) * .55 + blur(m, 6) * .45 for m in ms]; EDGE = [blur(m, 1.2) for m in ms]; col = ramp(CLOTH[name]); out = []; lx, ly, lz = np.array([-.50, -.60, .62]); node = np.stack(np.meshgrid(np.arange(CW_), np.arange(CH_)), -1).astype('float32'); top = float(os.environ.get('TOP', 12))
    for i in range(M):
        P = S[i]; d = P[..., :2] - node; ux, uy = xx / STEP + PAD, yy / STEP + PAD; qx, qy = ux, uy
        for _ in range(5): w = cv2.remap(d, qx.astype('float32'), qy.astype('float32'), cv2.INTER_LINEAR); qx, qy = ux - w[..., 0], uy - w[..., 1] # which thread lies at this point of the screen
        H = blur(cv2.remap(P[..., 2], qx.astype('float32'), qy.astype('float32'), cv2.INTER_CUBIC), 2.2) * STEP; t = i / 16; rise = np.max([d * e((t - t0) / DUR) for d, (_, t0) in zip(DD, ORDER)], 0) * top * STEP; on = np.max(EDGE, 0) * e(rise / (.35 * top * STEP)); H = H * (1 - on) + (np.maximum(rise * 1.22, blur(H, 5)) + .22 * (H - blur(H, 9))) * on; H = blur(H, 1.3); gy, gx = np.gradient(H); nz = 1 / np.sqrt(gx ** 2 + gy ** 2 + 1); k = (-gx * nz * lx - gy * nz * ly + nz * lz).clip(0) / lz; lift = np.max([d * e(((t - t0) / DUR - .3) / .6) for d, (_, t0) in zip(EDGE, ORDER)], 0); hollow = np.clip(blur(H, 7) - H, 0, 12) / 12
        I = .33 * np.clip(k, 0, 1.5) * (1 - .7 * hollow) + lift * LIFT * np.clip(k, .3, 1.5); edge = e((479 - yy) / 34); I = I * edge + .33 * (1 - edge); out.append(col(np.clip(blur(I, .5), 0, 1.05)))
    return np.stack(out).astype('float32'), full
if __name__ == '__main__':
    if not TAG: subprocess.run(['cc', '-Ofast', '-march=native', HERE + '/tools/sheet.c', '-o', HERE + '/build/sheet', '-lm'], check=True)
    names = os.environ.get('CLOTHS', 'midnight blue,emerald,gold,violet,crimson').split(','); J = [(t, 3 + k, n) for k, (t, n) in enumerate(zip(['1009', '0836', '2147', '1852', '1230', '0609'], names))]
    with get_context('fork').Pool(3) as p: gl = p.map(glance, J, 1)
    lin = lambda a: (np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4)) @ np.array([.2126, .7152, .0722])
    for (pics, m), (_, _, n) in zip(gl, J): L = [lin(pics[i]) for i in (0, 32, 79)]; ins = m > .9; o = (m < .02) & GLASS; print(f'{n:14}', 'contrast digit to cloth at 0, 2, 5 s:', ' '.join(f'{(l[ins].mean() + .05) / (l[o].mean() + .05):.1f}' for l in L))
    if os.environ.get('LOOK'): Image.fromarray((np.concatenate([np.concatenate([woven(g[0][i]) * GLASS[..., None] for i in (0, 16, 28, 40, 79)], 1) for g in gl]) * 255).clip(0, 255).astype('uint8')).resize((432 * 5 * 3 // 4, 514 * len(gl) * 3 // 4), 1).save(HERE + f'/build/look{TAG}.png')
    else: film('cloth', gl, 82, plan(), over=woven)
