"""test.py <effect> [seconds] [rectangles]: the effect as the watch draws it -> build/<effect>.gif, build/<effect>.png (above the watch, below the original), build/<effect>-run.png (12 poses in a row)"""
import sys, os, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); name = sys.argv[1]; B = os.path.abspath('build/' + name); os.makedirs(B, exist_ok=True); os.environ['BUILD'] = B
import numpy as np, subprocess, clay, cells; from PIL import Image
Y, X = np.mgrid[0:514, 0:432]; n = int(float(sys.argv[2] if len(sys.argv) > 2 else 7) * 16); calls = int(sys.argv[3]) if len(sys.argv) > 3 else 70; t0 = time.time(); plate, C, *top = getattr(clay, name)(n + 4); CH, CW = C[0][2].shape[:2]; print(name, 'made', round(time.time() - t0), 's')
d = np.hypot(np.maximum(0, 106 - np.minimum(X, 431 - X)), np.maximum(0, 106 - np.minimum(Y, 513 - Y))); screen = np.clip(106.5 - d, 0, 1)[..., None]; to8 = lambda o: (o * screen * 255).round().astype('uint8'); dry = len(sys.argv) > 4
if not dry:
    cells.encode(B + '/t.loop', {str(i): dict(plate=c[2], arrive=c[3][:12], branches=[c[3][12:n]]) for i, c in enumerate(C)}, (CW, CH), calls, fps=16, ahead=int(os.environ.get('AHEAD', 2)), ming=300)
    S = [np.concatenate([np.fromfile(f'{B}/d{i}-{k}.out', 'uint8').reshape(-1, 240, 432, 3)[:m, :CH, :CW] for k, m in ((0, 12), (1, n - 12))]) for i in range(4)]; U = [cells.grid(c[2], CH)[:CH, :CW] for c in C]
def frame(t, real=False):
    o = plate.copy()
    for i, (x, y, p, F, *still) in enumerate(C):
        h = min(CH, 514 - y); q = o[y:y + h, x:x + CW]; v = F[t] if real else S[i][t] / 255.; hole = (np.abs(F[t] - p).max(-1) < .004) if real else (S[i][t] == U[i]).all(-1); q[~hole[:h]] = v[:h][~hole[:h]]
        if still and still[0][t] is not None: v = still[0][t]; on = np.abs(v - p).max(-1)[:h] > .004; q[on] = v[:h][on]
    if top: o = o * (1 - top[0][..., 3:]) + top[0][..., :3]
    return to8(o)
a = int(os.environ.get('FROM', 12)); Image.fromarray(np.concatenate([np.concatenate([frame(a + 2 * (r * 6 + c) + 1, dry)[::2, ::2] for c in range(6)], 1) for r in range(2)])).save(f'build/{name}-run.png')
if not dry:
    p = subprocess.Popen(f'ffmpeg -v error -y -f rawvideo -pix_fmt rgb24 -s 432x514 -r 50/3 -i - -vf split[a][b];[a]palettegen=255[p];[b][p]paletteuse=dither=none build/{name}.gif'.split(), stdin=subprocess.PIPE); [p.stdin.write(frame(t).tobytes()) for t in range(n)]; p.stdin.close(); p.wait()
    Image.fromarray(np.concatenate([np.concatenate([frame(int(n * k), r) for k in (.17, .5, .85)], 1) for r in (False, True)])).save(f'build/{name}.png'); [os.remove(os.path.join(B, f)) for f in os.listdir(B)]
print(name, 'done', round(time.time() - t0), 's')
