"""peek.py: footage/seedance-peek.mp4 untouched in the hole of the upper 0: all its pictures, 24 a second, own colours; only the green is taken out, and the rim of the 0 hides what is behind it -> build/peek-plain.mp4, .gif, -big.mp4, .png"""
import os; HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); import numpy as np, cv2, subprocess; from PIL import Image
yy, xx = np.mgrid[:514, :432].astype('float32'); dx = np.maximum(106 - xx - .5, xx + .5 - 326).clip(0); dy = np.maximum(106 - yy - .5, yy + .5 - 408).clip(0); scr = (dx ** 2 + dy ** 2 <= 106 ** 2)[..., None]
R = np.asarray(Image.open(HERE + '/sheets/room.png').convert('RGB')); room = cv2.resize(R, (432, 514), interpolation=cv2.INTER_AREA) / 255. * scr
W, H = 154, 87; CX = 295.5; LEDGE = 173 # the clip at .24; middle of the hole; where the paws lie
d = (cv2.GaussianBlur(R, (0, 0), 3).max(-1) < 150).astype('uint8'); n, lab = cv2.connectedComponents(d); hole = (lab == lab[330, 785]).astype('uint8'); hole[440:, 722:853] = 1; hole = cv2.morphologyEx(hole, cv2.MORPH_CLOSE, np.ones((25, 25))); hole[:200] = 0; cs, _ = cv2.findContours(hole, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); hole = cv2.drawContours(np.zeros_like(hole), [max(cs, key=cv2.contourArea)], -1, 1, -1); print('hole', [int(v * .3757) for v in (np.nonzero(hole[:440])[1].min(), np.nonzero(hole[:440])[1].max(), np.nonzero(hole)[0].min())])
hole = cv2.resize(hole.astype('float32'), (432, 514), interpolation=cv2.INTER_AREA)
v = cv2.VideoCapture(HERE + '/footage/seedance-peek.mp4'); A = []; O = []
while True:
    ok, p = v.read()
    if not ok: break
    p = p[..., ::-1].astype('float32') / 255; k = (p[..., 1] - np.maximum(p[..., 0], p[..., 2])) / np.maximum(p[..., 1], .05); a = 1 - np.clip((k - .24) / .14, 0, 1); n, lab, st, _ = cv2.connectedComponentsWithStats((a > .6).astype('uint8')); a *= cv2.dilate(np.isin(lab, [i for i in range(1, n) if st[i][4] > 40]).astype('uint8'), np.ones((3, 3))); a = np.clip((a - .2) / .7, 0, 1)
    O.append(p); c = p.copy(); c[..., 1] = np.minimum(c[..., 1], np.maximum(c[..., 0], c[..., 2])); A.append(np.dstack([c * a[..., None], a]))
m = A[60][..., 3] > .5; X = np.nonzero(m.any(0))[0]; body = np.nonzero(m[:, 205:215].any(1))[0].max() + 1; print(len(A), 'pictures; cat x', X.min(), X.max(), 'ledge line', body, 'paws to', np.nonzero(m.any(1))[0].max()); mid = 330
x0 = round(CX - mid * W / 640); y0 = round(LEDGE - body * H / 360); out = []; seen = []
for q in A:
    q = cv2.resize(q, (W, H), interpolation=cv2.INTER_AREA); f = room.copy(); x1 = min(432, x0 + W); q = q[:, :x1 - x0] * hole[y0:y0 + H, x0:x1, None]; f[y0:y0 + H, x0:x1] = f[y0:y0 + H, x0:x1] * (1 - q[..., 3:]) + q[..., :3]; out.append(np.rint((f * scr).clip(0, 1) * 255).astype('uint8')); seen.append(int((q[..., 3] > .5).sum()))
raw = np.stack(out); s = [i for i, c in enumerate(seen) if c > 3]; print('cat seen in pictures', s[0], 'to', s[-1])
np.save(HERE + f'/build/full-peek.npy', raw)
big = np.stack([cv2.resize(f[70:215, 205:385], (1080, 870), interpolation=cv2.INTER_CUBIC) for f in raw]); I = lambda a: f'-v error -y -f rawvideo -pix_fmt rgb24 -s {a.shape[2]}x{a.shape[1]} -r 24 -i -'; x = '-c:v libx264 -crf 12 -preset slow -pix_fmt yuv420p -movflags +faststart'
for cmd, a in ((f'ffmpeg {I(raw)} {x} {HERE}/build/peek-plain.mp4', raw), (f'ffmpeg {I(big)} {x} {HERE}/build/peek-plain-big.mp4', big), (f'ffmpeg {I(raw)} -vf split[a][b];[a]palettegen=255:stats_mode=full[p];[b][p]paletteuse=dither=none:diff_mode=rectangle {HERE}/build/peek-plain.gif', raw)): subprocess.run(cmd.split(), input=a.tobytes(), check=True)
src = lambda i: cv2.resize(O[i][:, 110:550], (354, 290), interpolation=cv2.INTER_AREA) * 255
T = [9, 13, 16, 18, 21, 30, 48, 70, 88, 92, 98, 106, 110, 112, 114, 116]; Image.fromarray(np.concatenate([np.concatenate([np.concatenate([src(i).astype('uint8'), cv2.resize(big[i], (360, 290), interpolation=cv2.INTER_AREA)], 1) for i in T[r:r + 3]], 1) for r in range(0, 15, 3)])).save(HERE + '/build/peek-plain.png')
cat = np.stack([(q[..., 3] > .9) for q in A]); print('fur colour, original', (np.stack(O)[cat].mean(0) * 255).round(1), 'mine', (np.stack([q[..., :3] for q in A])[cat].mean(0) * 255).round(1))
Image.fromarray(raw[30]).save(HERE + '/build/peek-full.png')
