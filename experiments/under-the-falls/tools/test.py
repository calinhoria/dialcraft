"""test.py <effect> [seconds] [rectangles]: as the watch draws it -> build/<effect>.gif, .png (above the watch, below the original), -run.png (6 pictures in a row). 'raw' as 2nd word: no encoder, quick look"""
import sys, os, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); name = sys.argv[1]; raw = 'raw' in sys.argv; A = [v for v in sys.argv[2:] if v != 'raw']; B = os.path.abspath('build/' + name); os.makedirs(B, exist_ok=True); os.environ['BUILD'] = B
import numpy as np, subprocess, falls, cells; from PIL import Image
n = int(float(A[0] if A else 7) * 16); calls = int(A[1]) if len(A) > 1 else 70; t0 = time.time(); Q = getattr(falls, name)(n); plate, F, PL, over = Q['plate'], Q['pictures'], Q['cells'], Q['over']; print(name, 'made', round(time.time() - t0), 's', PL)
CW, CH = max(p[2] for p in PL), 240
def cut(p, i): x, y, w = PL[i]; o = np.zeros((CH, CW, 3)); o[:, :w] = p[y:y + CH, x:x + w]; return o
if not raw:
    F4 = F + F[:4]
    cells.encode(B + '/t.loop', {str(i): dict(plate=cut(plate, i), arrive=[cut(p, i) for p in F4[:12]], branches=[[cut(p, i) for p in F4[12:n]]]) for i in range(4)}, (CW, CH), calls, fps=16, ahead=3, ming=500)
    S = [np.concatenate([np.fromfile(f'{B}/d{i}-{k}.out', 'uint8').reshape(-1, 240, 432, 3)[:m, :CH, :CW] for k, m in ((0, 12), (1, n - 12))]) for i in range(4)]; U = [cells.grid(cut(plate, i), CH)[:CH, :CW] for i in range(4)]
d = np.hypot(np.maximum(0, 106 - np.minimum(falls.X, 431 - falls.X)), np.maximum(0, 106 - np.minimum(falls.Y, 513 - falls.Y))); screen = np.clip(106.5 - d, 0, 1)[..., None]
def frame(t, real=False):
    o = F[t] if real or raw else plate.copy()
    if not (real or raw):
        for i, (x, y, w) in enumerate(PL): s = S[i][t][:, :w]; hole = (s == U[i][:, :w]).all(-1); v = o[y:y + CH, x:x + w]; v[~hole] = s[~hole] / 255.
    if over is not None: o = o * (1 - over[1][..., None]) + over[0] * over[1][..., None]
    return (np.clip(o * screen, 0, 1) * 255).round().astype('uint8')
Image.fromarray(np.concatenate([np.concatenate([frame(int(n * k), r) for k in (.12, .5, .9)], 1) for r in ((True,) if raw else (False, True))])).save(f'build/{name}.png'); Image.fromarray(np.concatenate([np.concatenate([frame(60 + i + j) for i in range(3)], 1) for j in (0, 3)])).save(f'build/{name}-run.png')
if not raw:
    p = subprocess.Popen(f'ffmpeg -v error -y -f rawvideo -pix_fmt rgb24 -s 432x514 -r 50/3 -i - -vf split[a][b];[a]palettegen=255[p];[b][p]paletteuse=dither=none build/{name}.gif'.split(), stdin=subprocess.PIPE); [p.stdin.write(frame(t).tobytes()) for t in range(n)]; p.stdin.close(); p.wait(); [os.remove(os.path.join(B, f)) for f in os.listdir(B)]; print(name, 'done', round(time.time() - t0), 's', os.path.getsize(f'build/{name}.gif') // 1024, 'KB')
