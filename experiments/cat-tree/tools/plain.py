"""plain.py: footage/seedance-walk.mp4 untouched over the room: all its pictures, 24 a second, own colours; only the green is taken out and its green light on the fur -> build/plain.mp4, plain.gif"""
import sys, os; HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); import numpy as np, cv2, subprocess; from PIL import Image
M = ('-left' if 'left' in sys.argv else '') + ('-back' if os.environ.get('UP') else '') # left: the same clip mirrored, the cat comes from the left
yy, xx = np.mgrid[:514, :432].astype('float32'); dx = np.maximum(106 - xx - .5, xx + .5 - 326).clip(0); dy = np.maximum(106 - yy - .5, yy + .5 - 408).clip(0); scr = (dx ** 2 + dy ** 2 <= 106 ** 2)[..., None]
room = np.asarray(Image.open(HERE + '/sheets/room.png').convert('RGB').resize((432, 514), 1)) / 255. * scr; h = 243; UP = int(os.environ.get('UP', 0)); y0 = 502 - 224 - UP; v = cv2.VideoCapture(HERE + '/footage/seedance-walk.mp4'); out = []; seam = []; cat = []
while True:
    ok, p = v.read()
    if not ok: break
    p = p[..., ::-1].astype('float32') / 255; k = (p[..., 1] - np.maximum(p[..., 0], p[..., 2])) / np.maximum(p[..., 1], .05); a = 1 - np.clip((k - .24) / .14, 0, 1); n, lab, st, _ = cv2.connectedComponentsWithStats((a > .6).astype('uint8')); a *= cv2.dilate(np.isin(lab, [i for i in range(1, n) if st[i][4] > 300]).astype('uint8'), np.ones((5, 5))); a = np.clip((a - .2) / .7, 0, 1)
    c = p.copy(); c[..., 1] = np.minimum(c[..., 1], np.maximum(c[..., 0], c[..., 2])); q = cv2.resize(np.dstack([c * a[..., None], a]), (432, h), interpolation=cv2.INTER_AREA); q = q[:, ::-1] if 'left' in M else q
    f = room.copy(); e = min(h, 514 - y0); f[y0:y0 + e] = f[y0:y0 + e] * (1 - q[:e, :, 3:]) + q[:e, :, :3]; f = (f * scr).clip(0, 1); o = np.rint(f * 255).astype('uint8'); out.append(o); g = o.astype(int); seam.append(int(((g[..., 1] > g[..., 0] + 25) & (g[..., 1] > g[..., 2] + 25) & (np.abs(f - room).max(-1) > .1)).sum())); cat.append(int((q[..., 3] > .5).sum()))
raw = np.stack(out); print(len(raw), 'pictures; green pixels left, most in a picture', max(seam), '; cat seen in pictures', next(i for i, c in enumerate(cat) if c > 20), 'to', max(i for i, c in enumerate(cat) if c > 20)); I = '-v error -y -f rawvideo -pix_fmt rgb24 -s 432x514 -r 24 -i -'
np.save(HERE + f'/build/full-plain{M}.npy', raw)
for cmd in (f'ffmpeg {I} -c:v libx264 -crf 12 -preset slow -pix_fmt yuv420p -movflags +faststart {HERE}/build/plain{M}.mp4', f'ffmpeg {I} -vf split[a][b];[a]palettegen=255:stats_mode=full[p];[b][p]paletteuse=dither=none:diff_mode=rectangle {HERE}/build/plain{M}.gif'): subprocess.run(cmd.split(), input=raw.tobytes(), check=True)
np.save(HERE + f'/build/plain{M}.npy', raw[:, 330:514]); i = np.linspace(20, 236, 24).astype(int); Image.fromarray(np.concatenate([np.concatenate([raw[j][330:514] for j in i[r:r + 4]], 1) for r in range(0, 24, 4)])).save(HERE + f'/build/plain{M}.png')
