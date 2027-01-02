"""sleep.py: footage/seedance-sleep.mp4 untouched on the carpet: all its pictures, 24 a second, own colours; only the green is taken out; a still soft shadow lies on the carpet -> build/sleep-plain.gif, .mp4 (two rounds), -big.mp4, .png"""
import os; HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); import numpy as np, cv2, subprocess; from PIL import Image
yy, xx = np.mgrid[:514, :432].astype('float32'); dx = np.maximum(106 - xx - .5, xx + .5 - 326).clip(0); dy = np.maximum(106 - yy - .5, yy + .5 - 408).clip(0); scr = (dx ** 2 + dy ** 2 <= 106 ** 2)[..., None]
room = np.asarray(Image.open(HERE + '/sheets/room.png').convert('RGB').resize((432, 514), 1)) / 255. * scr
W, H = 236, 133; CX, FOOT = 214, 500; v = cv2.VideoCapture(HERE + '/footage/seedance-sleep.mp4'); A = []; O = []
while True:
    ok, p = v.read()
    if not ok: break
    p = p[..., ::-1].astype('float32') / 255; k = (p[..., 1] - np.maximum(p[..., 0], p[..., 2])) / np.maximum(p[..., 1], .05); g = p[..., 1] - np.maximum(p[..., 0], p[..., 2]); a = 1 - np.clip((k - .24) / .14, 0, 1) * np.clip((g - .11) / .08, 0, 1); n, lab, st, _ = cv2.connectedComponentsWithStats((a > .6).astype('uint8')); a *= cv2.dilate(np.isin(lab, [i for i in range(1, n) if st[i][4] > 300]).astype('uint8'), np.ones((5, 5))); a = np.clip((a - .2) / .7, 0, 1)
    c = p.copy(); c[..., 1] = np.minimum(c[..., 1], np.maximum(c[..., 0], c[..., 2])); O.append(cv2.resize(p, (472, 266), interpolation=cv2.INTER_AREA)); A.append(cv2.resize(np.dstack([c * a[..., None], a]), (W, H), interpolation=cv2.INTER_AREA))
A = np.stack(A); Y, X = np.nonzero((A[0][..., 3] > .5)); x0 = round(CX - (X.min() + X.max()) / 2); y0 = FOOT - Y.max() - 1; w = (X.max() - X.min()) / 2
solid = [int(((cv2.morphologyEx((q[..., 3] > .5).astype('uint8'), cv2.MORPH_CLOSE, np.ones((9, 9))) > 0) & (q[..., 3] < .5)).sum()) for q in A]; print(len(A), 'pictures; cat', X.max() - X.min() + 1, 'x', Y.max() - Y.min() + 1, 'at', x0 + X.min(), y0 + Y.min(), '; see-through spots at most', max(solid), 'px')
sh = np.clip(1 - ((xx - CX) / (w + 6)) ** 2 - ((yy - FOOT + 2) / 9) ** 2, 0, 1)[..., None] * .6; floor = room * (1 - sh); raw = []; z = np.zeros((514, 432, 4), 'float32'); z[..., 3:] = sh; q = A[0][:514 - y0]; k = z[y0:y0 + H, x0:x0 + W]; z[y0:y0 + H, x0:x0 + W] = np.dstack([q[..., :3], q[..., 3] + k[..., 3] * (1 - q[..., 3])]); np.save(HERE + '/build/sleeper.npy', z)
for q in A: f = floor.copy(); q = q[:514 - y0]; f[y0:y0 + H, x0:x0 + W] = f[y0:y0 + H, x0:x0 + W] * (1 - q[..., 3:]) + q[..., :3]; raw.append(f)
raw = np.stack([np.rint((f * scr).clip(0, 1) * 255).astype('uint8') for f in raw]); d = lambda a, b: float(np.abs(raw[a].astype(int) - raw[b])[y0:, x0:x0 + W].mean())
np.save(HERE + f'/build/full-sleep.npy', raw)
n = [d(i, i + 1) for i in range(len(raw) - 1)]; print('change between pictures: usual', round(float(np.median(n)), 2), 'most', round(max(n), 2), '; last to first', round(d(-1, 0), 2))
np.save(HERE + '/build/sleep.npy', raw[:, y0:, x0:x0 + W]); two = np.concatenate([raw, raw]); big = np.stack([cv2.resize(f[405:514, 90:340], (1000, 436), interpolation=cv2.INTER_CUBIC) for f in two]); I = lambda a: f'-v error -y -f rawvideo -pix_fmt rgb24 -s {a.shape[2]}x{a.shape[1]} -r 24 -i -'; x = '-c:v libx264 -crf 12 -preset fast -pix_fmt yuv420p -movflags +faststart'; B = HERE + '/build/sleep-plain'
for cmd, a in ((f'ffmpeg {I(two)} {x} {B}.mp4', two), (f'ffmpeg {I(big)} {x} {B}-big.mp4', big), (f'ffmpeg {I(raw)} -vf split[a][b];[a]palettegen=255:stats_mode=full[p];[b][p]paletteuse=dither=none:diff_mode=rectangle {B}.gif', raw)): subprocess.run(cmd.split(), input=a.tobytes(), check=True)
T = [0, 30, 52, 57, 60, 66, 72, 119]; Image.fromarray(np.concatenate([np.concatenate([np.concatenate([(O[i] * 255).astype('uint8'), cv2.resize(raw[i][405:514, 90:340], (610, 266), interpolation=cv2.INTER_CUBIC)], 1) for i in T[r:r + 2]], 1) for r in range(0, 8, 2)])).save(B + '.png'); Image.fromarray(raw[0]).save(HERE + '/build/sleep-full.png')
