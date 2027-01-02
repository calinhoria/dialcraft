"""day.py: 40 seconds of the face as drawn by the watch: the grey cat sleeps, moves once, lies still 5-10 s by chance; in one pause a minute the tabby peeks -> build/day.mp4, day.gif (12 pictures a second); compare.mp4: original | rectangles for the three scenes"""
import numpy as np, cv2, subprocess, random; L = lambda n: np.load(f'build/{n}.npy', mmap_mode='r'); random.seed(5)
s, k, w = L('real-sleep-12'), L('real-peek-12'), L('real-walk-12'); rest = np.array(s[0]); out = []; t = 0; log = []; peeked = False
while len(out) < 480:
    out += [s[i] for i in range(0, 120, 2)]; p = random.uniform(5, 10); n = round(p * 12); q = [rest] * n; log.append(f'{len(out) / 12:.1f}s still for {p:.1f}s')
    if not peeked and len(out) > 200:
        a = 6; n = max(n, a + 62); q = [rest] * n; log.append(f'peek at {(len(out) + a) / 12:.1f}s, still {n / 12:.1f}s'); peeked = True
        for j in range(60): f = rest.copy(); f[80:200, 240:350] = k[j * 2][80:200, 240:350]; q[a + j] = f
    out += q
out = np.stack(out[:480]); print(log)
def film(a, o, fps, gif=False):
    i = f'-v error -y -f rawvideo -pix_fmt rgb24 -s {a.shape[2]}x{a.shape[1]} -r {fps} -i -'; b = a.tobytes(); subprocess.run(f'ffmpeg {i} -c:v libx264 -crf 12 -pix_fmt yuv420p -movflags +faststart build/{o}.mp4'.split(), input=b, check=True)
    if gif: subprocess.run(f'ffmpeg {i} -vf split[a][b];[a]palettegen=255:stats_mode=full[p];[b][p]paletteuse=dither=none:diff_mode=rectangle build/{o}.gif'.split(), input=b, check=True)
film(out, 'day', 12, True); film(np.array(w[::2]), 'real-walk', 12, True)
pair = lambda a, b: [np.concatenate([a[i], b[i]], 1) for i in range(len(a))]; film(np.stack(pair(L('full-plain'), w) + pair(L('full-peek'), k) + pair(L('full-sleep'), s)), 'compare', 24)
