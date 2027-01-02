"""test.py <effect> [seconds] [rectangles]: the effect as the watch draws it -> build/<effect>.gif, build/<effect>.png (above the watch, below the original). Four canvases of 216 x 240; the 34 rows above them stay still"""
import sys, os, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); name = sys.argv[1]; B = os.path.abspath('build/' + name); os.makedirs(B, exist_ok=True); os.environ['BUILD'] = B
import numpy as np, subprocess, tide, cells; from PIL import Image
CW, CH = 216, 240; PL = [(0, 34), (216, 34), (0, 274), (216, 274)]
n = int(float(sys.argv[2] if len(sys.argv) > 2 else 7) * 16); calls = int(sys.argv[3]) if len(sys.argv) > 3 else 70; t0 = time.time(); under, overs, which, F = getattr(tide, name)(n + 4); print(name, 'made', round(time.time() - t0), 's'); cut = lambda p, i: p[PL[i][1]:PL[i][1] + CH, PL[i][0]:PL[i][0] + CW]
for p in F: p[:34] = under[:34]
d = np.hypot(np.maximum(0, 106 - np.minimum(tide.X, 431 - tide.X)), np.maximum(0, 106 - np.minimum(tide.Y, 513 - tide.Y))); screen = np.clip(106.5 - d, 0, 1)[..., None]
if '-o' in sys.argv: Image.fromarray(np.concatenate([(tide.lay(F[t], overs[which[t]]) * screen * 255).round().astype('uint8') for t in np.linspace(0, n - 1, 6).astype(int)], 1)).save(f'build/{name}-o.png'); sys.exit()
cells.encode(B + '/t.loop', {str(i): dict(plate=cut(under, i), arrive=[cut(p, i) for p in F[:12]], branches=[[cut(p, i) for p in F[12:n]]]) for i in range(4)}, (CW, CH), calls, fps=16, ahead=4, ming=int(os.environ.get("MG", 200)))
S = [np.concatenate([np.fromfile(f'{B}/d{i}-{k}.out', 'uint8').reshape(-1, 240, 432, 3)[:m, :CH, :CW] for k, m in ((0, 12), (1, n - 12))]) for i in range(4)]; U = [cells.grid(cut(under, i), CH)[:CH, :CW] for i in range(4)]
def frame(t, real=False):
    o = F[t] if real else under.copy()
    if not real:
        for i in range(4): hole = (S[i][t] == U[i]).all(-1); c = cut(o, i); c[~hole] = S[i][t][~hole] / 255.
    return (tide.lay(o, overs[which[t]]) * screen * 255).round().clip(0, 255).astype('uint8')
p = subprocess.Popen(f'ffmpeg -v error -y -f rawvideo -pix_fmt rgb24 -s 432x514 -r 50/3 -i - -vf split[a][b];[a]palettegen=255[p];[b][p]paletteuse=dither=none build/{name}.gif'.split(), stdin=subprocess.PIPE); [p.stdin.write(frame(t).tobytes()) for t in range(n)]; p.stdin.close(); p.wait()
Image.fromarray(np.concatenate([np.concatenate([frame(int(n * k), r) for k in (.12, .36, .6, .85)], 1) for r in (False, True)])).save(f'build/{name}.png')
Image.fromarray(np.concatenate([np.concatenate([frame(int(n * .3) + 3 * k + 24 * j) for k in range(4)], 1) for j in range(2)])).save(f'build/{name}-run.png'); [os.remove(os.path.join(B, f)) for f in os.listdir(B)]; print(name, 'done', round(time.time() - t0), 's', os.path.getsize(f'build/{name}.gif') // 1024, 'KB')
