"""cross2.py true|screen|body: footage/seedance-walk.mp4 as it is: every second of its 24 pictures, its own speed, no repeats, fur untouched.
true = the plain video over the room; screen = rectangles on a canvas that stands still; body = rectangles on a canvas that moves along with the cat"""
import sys, os; HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [HERE + '/tools', HERE + '/../square-digits/tools']
import numpy as np, cv2, subprocess; from PIL import Image; from cross import load, place
how = sys.argv[1]; sys.argv[0] = f'cross-{how}.py'; import rects; rects.B = HERE + '/build/enc-cross-' + how; rects.HERE = HERE + '/../square-digits'
yy, xx = np.mgrid[:514, :432].astype('float32'); dx = np.maximum(106 - xx - .5, xx + .5 - 326).clip(0); dy = np.maximum(106 - yy - .5, yy + .5 - 408).clip(0); scr = (dx ** 2 + dy ** 2 <= 106 ** 2)[..., None]
room = np.asarray(Image.open(HERE + '/sheets/room.png').convert('RGB').resize((432, 514), 1)) / 255. * scr; S = 432 / 427; FOOT = 502; CALLS = int(os.environ.get('CALLS', 640))
F = load(HERE + '/footage/seedance-walk.mp4'); p = place(F); use = list(range(24, 238, 2)); N = len(use)
def put(f, x, h, w, y): return cv2.warpAffine(f, np.float32([[S, 0, x], [0, S, y - 221 * S]]), (w, h), flags=cv2.INTER_AREA)
def snap(c): # of the 8 nearest of the watch's 16 steps the one that keeps light and tint
    lo = np.floor(c * 15); C = np.stack([(lo + np.array(o)).clip(0, 15) / 15 for o in np.ndindex(2, 2, 2)]); e = C - c; L = e @ np.array([.3, .59, .11]); k = L ** 2 + .8 * ((e[..., 0] - e[..., 1]) ** 2 + (e[..., 1] - e[..., 2]) ** 2); return np.take_along_axis(C, k.argmin(0)[None, ..., None], 0)[0]
T = []
for i in use: q = put(F[i], 0, 514, 432, FOOT); T.append((room * (1 - q[..., 3:]) + q[..., :3]).clip(0, 1) * scr)
T = np.stack(T); out = []
if how == 'true': out = [(t * 255).astype('uint8') for t in T]
if how == 'screen':
    Y, X = np.nonzero((np.abs(T - room).max(-1) > .02).any(0)); y0, y1 = Y.min(), Y.max() + 1; u = room[y0:y1]; rects.CH, rects.CW = u.shape[:2]
    P = [np.where((np.abs(t[y0:y1] - u).max(-1) < .03)[..., None], u, snap(t[y0:y1])) for t in T]; enc = rects.encode({how: dict(plate=u, pics=P, calls=CALLS, ming=20)})[how]; s = np.rint(room * 255); plate = s.copy()
    for r in enc:
        for a, b, c, d, col in r: k = np.s_[y0 + b:y0 + d, a:c]; s[k] = plate[k] if col is None else col
        out.append(s.astype('uint8').copy())
if how == 'body': # the body stands still on its canvas, only legs, head and tail change; the canvas goes where the body is
    h, w = 200, 300; x0 = [float(p[i]) for i in use]; ref = p[100]; K = np.array([1., 0, 1.]); P = []
    for i in use: q = put(F[i], -100 * S + (ref - p[i]) * S, h, w, h - 6); P.append(np.where(q[..., 3:] > .5, snap((q[..., :3] / np.maximum(q[..., 3:], .01)).clip(0, 1)), K))
    rects.CH, rects.CW = h, w; enc = rects.encode({how: dict(plate=np.ones((h, w, 1)) * K, pics=P, calls=CALLS, ming=20)})[how]; c0 = np.ones((h, w, 1)) * K * 255; s = c0.copy()
    for i, r in zip(use, enc):
        for a, b, c, d, col in r: s[b:d, a:c] = c0[b:d, a:c] if col is None else col
        x = round(float((100 + p[i] - ref) * S)); y = FOOT - h + 6; f = room * 255; a, b = max(0, x), min(432, x + w)
        if b > a: z = s[:min(h, 514 - y), a - x:b - x]; m = (z != c0[0, 0]).any(-1, keepdims=True); f = f.copy(); f[y:y + len(z), a:b] = np.where(m, z, f[y:y + len(z), a:b])
        out.append((f * scr).astype('uint8'))
if how != 'true':
    n = [len(r) for r in enc]; m = (np.abs(T - room).max(-1) > .05); print(how, 'first', n[0], 'mean', round(np.mean(n[1:])), 'most', max(n[1:]), 'slowest', round(28 + .076 * max(n[1:])), 'of 83 ms; error on the cat', round(float(np.mean([np.abs(o / 255. - t)[k].mean() for o, t, k in zip(out, T, m) if k.sum() > 500])) * 100, 2), '%')
g = subprocess.Popen(f'ffmpeg -v error -y -f rawvideo -pix_fmt rgb24 -s 432x514 -r 12 -i - -vf split[a][b];[a]palettegen=255:stats_mode=full[p];[b][p]paletteuse=dither=none:diff_mode=rectangle {HERE}/build/cross-{how}.gif'.split(), stdin=subprocess.PIPE); g.communicate(np.stack(out).tobytes()); np.save(f'{HERE}/build/cross-{how}.npy', np.stack(out)[:, 320:514]); print(how, N, 'pictures', round(N / 12, 1), 's; looks at you from', round((110 - 24) / 24, 1), 's')
