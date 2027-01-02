"""movies.py walk|peek|sleep: the user's clips without any background, 12 pictures a second, every second picture, own speed -> build/movie-<name>.bin (+ .json, .npy film to look at)
bin: for every picture number of rectangles (16 bit), then two 16-bit words each: (steps down * 432 + x), (width << 12 | height << 8 | colour; 255: hole, 254: nothing, only further down)"""
import sys, os, json, struct; HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [HERE + '/tools', HERE + '/../square-digits/tools']
import numpy as np, cv2; name = sys.argv[1]; CALLS = int(os.environ.get('CALLS', dict(walk=400, peek=560, sleep=600)[name])); sys.argv[0] = f'movie-{name}.py'; import rects; rects.B = HERE + '/build/enc-movie-' + name; rects.HERE = HERE + '/../square-digits'
W, H, small, use = dict(walk=(432, 243, 300, range(20, 238, 2)), peek=(154, 87, 40, range(6, 118, 2)), sleep=(236, 133, 300, range(0, 120, 2)))[name]
def cut():
    v = cv2.VideoCapture(f'{HERE}/footage/seedance-{name}.mp4'); A = []
    while True:
        ok, p = v.read()
        if not ok: return np.stack(A)
        p = p[..., ::-1].astype('float32') / 255; g = p[..., 1] - np.maximum(p[..., 0], p[..., 2]); k = g / np.maximum(p[..., 1], .05); a = 1 - np.clip((k - .24) / .14, 0, 1) * (np.clip((g - .11) / .08, 0, 1) if name == 'sleep' else 1)
        n, lab, st, _ = cv2.connectedComponentsWithStats((a > .6).astype('uint8')); a *= cv2.dilate(np.isin(lab, [i for i in range(1, n) if st[i][4] > small]).astype('uint8'), np.ones((5, 5) if small > 99 else (3, 3))); a = np.clip((a - .2) / .7, 0, 1)
        c = p.copy(); c[..., 1] = np.minimum(c[..., 1], np.maximum(c[..., 0], c[..., 2])); A.append(cv2.resize(np.dstack([c * a[..., None], a]), (W, H), interpolation=cv2.INTER_AREA))
def snap(c): # of the 8 nearest of the watch's 16 steps the one that keeps light and tint; no mauve in the brown fur, no olive in the grey one
    lo = np.floor(c * 15); C = np.stack([(lo + np.array(o)).clip(0, 15) / 15 for o in np.ndindex(2, 2, 2)]); e = C - c; L = e @ np.array([.3, .59, .11]); k = L ** 2 + 2 * ((e[..., 0] - e[..., 1]) ** 2 + (e[..., 1] - e[..., 2]) ** 2); r, g, b = np.moveaxis(C, -1, 0)
    k += .05 * ((np.ptp(C, -1) > .01) & (np.ptp(c, -1) < .09)) if name == 'sleep' else .05 * (((r > g + .01) & (b > g - .01)) | (b > g + .01)) * (c[..., 2] < c[..., 1] + .01)
    return np.take_along_axis(C, k.argmin(0)[None, ..., None], 0)[0]
if __name__ == '__main__':
    A = cut(); np.save(f'{HERE}/build/cut-{name}.npy', A.astype('float16')); m = (A[..., 3] > .5); Y, X = np.nonzero(m.any(0)); x0, x1, y0, y1 = X.min(), X.max() + 1, Y.min(), Y.max() + 1; assert y1 - y0 <= 240
    A, m = A[:, y0:y1, x0:x1], m[:, y0:y1, x0:x1]; own = (A[..., :3] / np.maximum(A[..., 3:], .01)).clip(0, 1); u = np.where(m[0][..., None], own[0], np.array([1., 0, 1])) if name == 'sleep' else np.ones(A.shape[1:3] + (1,)) * np.array([1., 0, 1]); rects.CH, rects.CW = u.shape[:2]
    P = [np.where((m[i] & (np.abs(own[i] - u).max(-1) > (.05 if name == 'sleep' else 0)))[..., None], snap(own[i]), u) for i in use]; enc = rects.encode({name: dict(plate=u, pics=P, calls=CALLS, ming=20)})[name]
    pal = sorted({r[4] for f in enc for r in f if r[4]}); ix = {c: i for i, c in enumerate(pal)}; assert len(pal) < 254; out = b''; n = []
    for f in enc:
        w = []; y = 0
        for a, b, c, d, col in f:
            i = next(i for i, v in enumerate(rects.WIDE) if min(rects.CW, a + v) == c); j = next(i for i, v in enumerate(rects.HIGH) if min(rects.CH, b + v) == d); s = (b - y) % 240; w += [151 * 432, 254] if s > 151 else []; s -= 151 * (s > 151); w += [s * 432 + a, i << 12 | j << 8 | (255 if col is None else ix[col])]; y = b
        n.append(len(w) // 2); out += struct.pack(f'<{len(w) + 1}H', len(w) // 2, *w)
    open(f'{HERE}/build/movie-{name}.bin', 'wb').write(out); json.dump(dict(box=[int(x0), int(y0), rects.CW, rects.CH], colours=[r << 16 | g << 8 | b for r, g, b in pal], frames=len(enc)), open(f'{HERE}/build/movie-{name}.json', 'w'))
    s = np.rint(u * 255); pl = s.copy(); F = []
    for f in enc:
        for a, b, c, d, col in f: s[b:d, a:c] = pl[b:d, a:c] if col is None else col
        F.append(s.astype('uint8').copy())
    F = np.stack(F); np.save(f'{HERE}/build/film-{name}.npy', F); t = [int(v) for v in np.linspace(3, len(F) - 4, 8)]; k = 1 if name == 'walk' else 2; rows = [np.concatenate([(np.where(m[use[i]][..., None], own[use[i]], u) * 255).astype('uint8'), F[i]], 1) for i in t]; rows = [np.repeat(np.repeat(r, k, 0), k, 1) for r in rows]; cv2.imwrite(f'{HERE}/build/film-{name}.png', np.concatenate([np.concatenate(rows[:4]), np.concatenate(rows[4:])], 1)[..., ::-1])
    print(name, 'box', x0, y0, rects.CW, rects.CH, 'pictures', len(enc), len(out) // 1024, 'KB; rectangles first', n[0], 'mean', round(np.mean(n)), 'most', max(n), '=', round(28 + .076 * max(n)), 'of 83 ms; colours', len(pal))
