"""test.py <effect> [seconds] [rectangles]: the effect as the watch draws it -> build/<effect>.gif, build/<effect>.png (above the watch, below the original)"""
import sys, os, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); name = sys.argv[1]; B = os.path.abspath('build/' + name); os.makedirs(B, exist_ok=True); os.environ['BUILD'] = B
import numpy as np, subprocess, night, cells; from PIL import Image
CW, CH = 184, 238; PL = [(8, 14), (190, 14), (34, 252), (218, 252)] # the cell of each digit
n = int(float(sys.argv[2] if len(sys.argv) > 2 else 7) * 16); calls = int(sys.argv[3]) if len(sys.argv) > 3 else 70; t0 = time.time(); plate, F = getattr(night, name)(n + 4); print(name, 'made', round(time.time() - t0), 's'); cut = lambda p, i: p[PL[i][1]:PL[i][1] + CH, PL[i][0]:PL[i][0] + CW]
cells.encode(B + '/t.loop', {str(i): dict(plate=cut(plate, i), arrive=[cut(p, i) for p in F[:12]], branches=[[cut(p, i) for p in F[12:n]]]) for i in range(4)}, (CW, CH), calls, fps=16, ahead=4, ming=500)
S = [np.concatenate([np.fromfile(f'{B}/d{i}-{k}.out', 'uint8').reshape(-1, 240, 432, 3)[:m, :CH, :CW] for k, m in ((0, 12), (1, n - 12))]) for i in range(4)]; U = [cells.grid(cut(plate, i), CH)[:CH, :CW] for i in range(4)]
d = np.hypot(np.maximum(0, 106 - np.minimum(night.X, 431 - night.X)), np.maximum(0, 106 - np.minimum(night.Y, 513 - night.Y))); screen = np.clip(106.5 - d, 0, 1)[..., None]
def frame(t, real=False):
    top = getattr(night, 'over_' + name, lambda o, t: o)
    if real: return (top(F[t].copy(), t) * screen * 255).round().astype('uint8')
    o = plate.copy()
    for i in range(4): hole = (S[i][t] == U[i]).all(-1); c = cut(o, i); c[~hole] = S[i][t][~hole] / 255.
    return (top(o, t) * screen * 255).round().astype('uint8')
p = subprocess.Popen(f'ffmpeg -v error -y -f rawvideo -pix_fmt rgb24 -s 432x514 -r 50/3 -i - -vf split[a][b];[a]palettegen=255[p];[b][p]paletteuse=dither=none build/{name}.gif'.split(), stdin=subprocess.PIPE); [p.stdin.write(frame(t).tobytes()) for t in range(n)]; p.stdin.close(); p.wait()
Image.fromarray(np.concatenate([np.concatenate([frame(int(n * k), r) for k in (.12, .5, .9)], 1) for r in (False, True)])).save(f'build/{name}.png'); [os.remove(os.path.join(B, f)) for f in os.listdir(B)]; print(name, 'done', round(time.time() - t0), 's', os.path.getsize(f'build/{name}.gif') // 1024, 'KB')
