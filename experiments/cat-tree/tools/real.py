"""real.py walk|peek|sleep <pictures a second: 12 or 24> <rectangles>: the untouched composite (build/full-*.npy) drawn by the real encoder, in the watch's 16 steps -> build/real-<scene>-<fps>.npy (24 a second), .png"""
import sys, os; HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [HERE + '/tools', HERE + '/../square-digits/tools']
import numpy as np, cv2; from PIL import Image; name, fps, calls = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); tag = f'{name}-{fps}'
sys.argv[0] = f'real-{tag}.py'; import rects; rects.B = HERE + '/build/enc-real-' + tag; rects.HERE = HERE + '/../square-digits'
raw = np.load(HERE + '/build/full-' + ({'walk': 'plain', 'back': 'plain-back'}.get(name, name)) + '.npy', mmap_mode='r'); still = np.array(raw[0]); hop = 24 // fps # still picture under the movie: the empty room, for sleep with the cat lying there
b = np.zeros(raw.shape[1:3], bool)
for r in raw: b |= np.abs(r.astype(int) - still).max(-1) > 8
Y, X = np.nonzero(b); y0, y1, x0, x1 = Y.min(), Y.max() + 1, X.min(), X.max() + 1; assert y1 - y0 <= 240; u = still[y0:y1, x0:x1] / 255.; rects.CH, rects.CW = u.shape[:2]
def snap(c): # of the 8 nearest of the watch's steps the one that keeps light and tint
    lo = np.floor(c * 15); C = np.stack([(lo + np.array(o)).clip(0, 15) / 15 for o in np.ndindex(2, 2, 2)]); e = C - c; L = e @ np.array([.3, .59, .11]); k = L ** 2 + float(os.environ.get('TINT', 4)) * ((e[..., 0] - e[..., 1]) ** 2 + (e[..., 1] - e[..., 2]) ** 2); return np.take_along_axis(C, k.argmin(0)[None, ..., None], 0)[0]
use = range(0, len(raw), hop); T = [raw[i][y0:y1, x0:x1] / 255. for i in use]; P = [np.where((np.abs(t - u).max(-1) < .035)[..., None], u, snap(t)) for t in T]
enc = rects.encode({tag: dict(plate=u, pics=P, calls=calls, ming=20)})[tag]; s = np.rint(u * 255); plate = s.copy(); out = []; err = []
for r, t in zip(enc, T):
    for a, b_, c, d, col in r: s[b_:d, a:c] = plate[b_:d, a:c] if col is None else col
    f = still.copy(); f[y0:y1, x0:x1] = s; out += [f] * hop; m = np.abs(t - u).max(-1) > .05; err += [np.abs(s / 255. - t)[m].mean()] if m.sum() > 60 else []
n = [len(r) for r in enc]; print(tag, 'box', x1 - x0, 'x', y1 - y0, 'rectangles first', n[0], 'mean', round(np.mean(n[1:])), 'most', max(n[1:]), '=', round(28 + .076 * max(n[1:])), 'of', round(1000 / fps), 'ms; error', round(float(np.mean(err)) * 100, 2), '%')
out = np.stack(out[:len(raw)]); np.save(f'{HERE}/build/real-{tag}.npy', out)
