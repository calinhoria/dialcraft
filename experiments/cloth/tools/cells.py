"""The cloth cut into movies for the face: one for every digit at every place where it can stand (29). cells.py [place+digit ...] draws them -> build/cells/<place><digit>.npy: how light every point is (56 pictures, 240 x 216, 0..255 = 0..1.05); the colour comes later, from a table.
Every digit has its own simulated sheet, with the mean of all digits beside it; near a seam all turn into the sheet that has only means, so any two neighbours meet."""
import sys, os, subprocess, time as clock; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import cloth; from cloth import *
SHOW = 56; UP = 8; PL = [(x, y - UP) for x, y in PLACE]; OUT = HERE + '/build/cells/'; CAN = ['012', '0123456789', '012345', '0123456789']; JOBS = [(p, c) for p in range(4) for c in CAN[p]]; TOPH = 12.; FLAT = .33
def put(p, a): x, y = PL[p]; m = np.zeros((514, 432), 'float32'); w = min(a.shape[1], 432 - x); m[y:y + a.shape[0], x:x + w] = a[:, :w]; return m
MEAN = [put(p, np.mean([shape(c) for c in CAN[p]], 0)) for p in range(4)]
def near(p, m): # 1 in the cell, 0 at its seams: slowly over the folds, quickly only where the digit itself comes close
    dx = (216 - xx - .5) if p % 2 == 0 else (xx + .5 - 216); dy = (240 - yy - .5) if p < 2 else (yy + .5 - 240); close = e((dx - 1) / 11) * e((dy - 1) / (7 if p < 2 else 14)); wide = e((dx - 1) / 40) * e((dy - 1) / 40); z = np.clip(blur(cv2.dilate((m > .5).astype('float32'), np.ones((19, 19))), 5), 0, 1); return wide + (close - wide) * z
def run(own=None, neutral=None):
    ms = [put(p, shape(own[1])) if own and own[0] == p else MEAN[p] for p in range(4)]; f = f'{HERE}/build/s{own[0]}{own[1]}' if own else HERE + '/build/sN'; gx, gy = np.meshgrid(((np.arange(CW_) - PAD) * STEP).astype('float32'), ((np.arange(CH_) - PAD) * STEP).astype('float32'))
    np.stack([cv2.remap(blur(m, 2.5), gx, gy, cv2.INTER_LINEAR, borderValue=0) for m in ms]).tofile(f + '.in'); subprocess.run([HERE + '/build/sheet', f + '.in', ','.join(str(t) for _, t in ORDER), f + '.out'], check=True, env={**os.environ, 'DUR': str(DUR)}); S = np.fromfile(f + '.out', 'float32').reshape(-1, CH_, CW_, 3); os.remove(f + '.in'); os.remove(f + '.out')
    DD = [blur(m, 2.2) * .55 + blur(m, 6) * .45 for m in ms]; EDGE = [blur(m, 1.2) for m in ms]; top = np.max(EDGE, 0); lx, ly, lz = np.array([-.50, -.60, .62]); node = np.stack(np.meshgrid(np.arange(CW_), np.arange(CH_)), -1).astype('float32'); out = []; w0 = near(own[0], ms[own[0]]) if own else None
    by = np.clip(blur(cv2.dilate((top > .5).astype('float32'), np.ones((9, 9))), 6), 0, 1); wavy = 9 * np.sin(xx / 37) + 6 * np.sin(xx / 17 + 1) # at the lower edge the folds run out softly, not along a line
    for i in range(SHOW): # the sheet of the GIF (4 s) at double speed, then at rest
        j = min(2 * i, len(S) - 1); t = j / 16
        if 2 * i > len(S): out.append(out[-1]); continue
        P = S[j]; d = P[..., :2] - node; ux, uy = xx / STEP + PAD, yy / STEP + PAD; qx, qy = ux, uy
        for _ in range(5): w = cv2.remap(d, qx.astype('float32'), qy.astype('float32'), cv2.INTER_LINEAR); qx, qy = ux - w[..., 0], uy - w[..., 1]
        H = blur(cv2.remap(P[..., 2], qx.astype('float32'), qy.astype('float32'), cv2.INTER_CUBIC), 2.2) * STEP; rise = np.max([a * e((t - t0) / DUR) for a, (_, t0) in zip(DD, ORDER)], 0) * TOPH * STEP; on = top * e(rise / (.35 * TOPH * STEP)); H = H * (1 - on) + (np.maximum(rise * 1.22, blur(H, 5)) + .22 * (H - blur(H, 9))) * on; H = blur(H, 1.3)
        hy, hx = np.gradient(H); nz = 1 / np.sqrt(hx ** 2 + hy ** 2 + 1); k = (-hx * nz * lx - hy * nz * ly + nz * lz).clip(0) / lz; lift = np.max([a * e(((t - t0) / DUR - .3) / .6) for a, (_, t0) in zip(EDGE, ORDER)], 0); hollow = np.clip(blur(H, 7) - H, 0, 12) / 12
        I = FLAT * np.clip(k, 0, 1.5) * (1 - .7 * hollow) + lift * LIFT * np.clip(k, .3, 1.5); edge = e((479 - yy - wavy) / 85); edge = edge + (e((479 - yy) / 24) - edge) * by; I = np.clip(blur(I * edge + FLAT * (1 - edge), .5), 0, 1.05)
        if own: x, y = AT[own[0]]; I = (I * w0 + neutral[i] * (1 - w0))[y:y + 240, x:x + 216]
        out.append(I.astype('float32'))
    return np.stack(out)
def job(a): np.save(OUT + f'{a[0]}{a[1]}', (run(a, NEU) / 1.05 * 255).round().astype('uint8'))
if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True); subprocess.run(['cc', '-O3', '-ffast-math', '-march=native', HERE + '/tools/sheet.c', '-o', HERE + '/build/sheet', '-lm'], check=True); t0 = clock.time(); NEU = run(); J = [(int(a[0]), a[1]) for a in sys.argv[1:]] or [j for j in JOBS if not os.path.exists(OUT + f'{j[0]}{j[1]}.npy')]
    with get_context('fork').Pool(6) as p: p.map(job, J, 1)
    print('drawn', len(J), 'in', round(clock.time() - t0), 's')
