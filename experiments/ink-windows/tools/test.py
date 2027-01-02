"""test.py <effect> [seconds] [rectangles]: an effect as the watch draws it (encoder, 16 steps of colour, 16 pictures a second) under the paper -> build/<effect>.gif, build/<effect>.png"""
import sys, os, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); name = sys.argv[1]; B = os.path.abspath('build/' + name); os.makedirs(B, exist_ok=True); os.environ['BUILD'] = B
import numpy as np, subprocess, ink, cells; from paper import sheet, CW, CH, XS, YS
n = int(float(sys.argv[2] if len(sys.argv) > 2 else 7) * 16); calls = int(sys.argv[3]) if len(sys.argv) > 3 else 70; t0 = time.time(); F = np.array(getattr(ink, name)(n + 4), 'float32'); print(name, 'made', round(time.time() - t0), 's')
cut = lambda p, i: p[YS[i // 2] - 26:YS[i // 2] - 26 + CH, XS[i % 2] - 40:XS[i % 2] - 40 + CW]; plate = np.broadcast_to(ink.NAVY, (CH, CW, 3)).astype(float)
cells.encode(B + '/t.loop', {str(i): dict(plate=plate, arrive=[cut(p, i) for p in F[:20]], branches=[[cut(p, i) for p in F[20:n]]]) for i in range(4)}, (CW, CH), calls, fps=16, ahead=4, ming=500)
rows = round(CH * 240 / 514); idx = (np.arange(CH) * rows / CH).astype(int); S = [np.concatenate([np.fromfile(f'{B}/d{i}-{k}.out', 'uint8').reshape(-1, 240, 432, 3)[:m, :rows, :CW] for k, m in ((0, 20), (1, n - 20))]) for i in range(4)]
rgb, a = sheet(); ys, xs = np.mgrid[0:514, 0:432]; d = np.maximum(0, 106 - np.minimum(xs, 431 - xs)) ** 2 + np.maximum(0, 106 - np.minimum(ys, 513 - ys)) ** 2; screen = np.clip(106.5 - np.sqrt(d), 0, 1)[..., None]
def frame(t, real=False):
    o = np.broadcast_to(ink.NAVY, (514, 432, 3)).copy()
    for i in range(4): o[YS[i // 2]:YS[i // 2] + CH, XS[i % 2]:XS[i % 2] + CW] = cut(F[t], i) if real else S[i][t][idx] / 255.
    return ((rgb * a[..., None] + o * (1 - a[..., None])) * screen * 255).round().astype('uint8')
p = subprocess.Popen(f'ffmpeg -v error -y -f rawvideo -pix_fmt rgb24 -s 432x514 -r 50/3 -i - -vf split[a][b];[a]palettegen=200[p];[b][p]paletteuse=dither=none build/{name}.gif'.split(), stdin=subprocess.PIPE); [p.stdin.write(frame(t).tobytes()) for t in range(n)]; p.stdin.close(); p.wait()
from PIL import Image; Image.fromarray(np.concatenate([np.concatenate([frame(int(n * k)) for k in (.15, .5, .95)], 1), np.concatenate([frame(int(n * k), True) for k in (.15, .5, .95)], 1)])).save(f'build/{name}.png')
[os.remove(os.path.join(B, f)) for f in os.listdir(B)]; print(name, 'done', round(time.time() - t0), 's', os.path.getsize(f'build/{name}.gif') // 1024, 'KB')
