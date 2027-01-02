"""The pools with the real water as small still pictures (one movie of 216 x 240 for all four places, each at another moment) and only the fish as rectangles -> build/pictures.gif and what the pictures weigh"""
import sys, os, io; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import numpy as np, subprocess, tide; from tide import *; from PIL import Image
N, LOOP = 112, 64; f = footage(LOOP + 16, .8, .40); f = [v[:240, :216] for v in f]
for i in range(16): w = (i + 1) / 17; f[i] = f[LOOP + i] * (1 - w) + f[i] * w # the end runs into the beginning
f = f[:LOOP]; y = np.linspace(0, 1, 7); R = np.array([(0, .33, .44), (.01, .45, .54), (.05, .57, .63), (.17, .70, .72), (.42, .84, .82), (.74, .95, .90), (.95, 1, .97)])
def water(v): v = np.clip(.10 + .95 * v, 0, 1) ** .9; return np.dstack([np.interp(v, y, R[:, j]) for j in range(3)])
W = [(water(v) * 255).round().astype('uint8') for v in f]; pal = Image.fromarray(np.concatenate(W[::8])).quantize(32); P = [Image.fromarray(w).quantize(palette=pal, dither=Image.Dither.NONE) for w in W]; size = []
for q in P: b = io.BytesIO(); q.save(b, 'PNG', optimize=True); size.append(len(b.getvalue()))
print('pictures', LOOP, 'KB each', round(np.mean(size) / 1024, 1), 'together', sum(size) // 1024, 'KB'); W = [np.asarray(q.convert('RGB')) / 255. for q in P]
under, overs, which, F = pools(N, [np.zeros((HH, WW))] * N); d = np.hypot(np.maximum(0, 106 - np.minimum(X, 431 - X)), np.maximum(0, 106 - np.minimum(Y, 513 - Y))); screen = np.clip(106.5 - d, 0, 1)[..., None]; out = []
for t in range(N):
    o = np.zeros((HH, WW, 3))
    for i, (x, yy) in enumerate(((0, 34), (216, 34), (0, 274), (216, 274))): o[yy:yy + 240, x:x + 216] = W[(t + i * 17) % LOOP]
    fish_ = np.abs(F[t] - under).max(-1) > .02; o[fish_] = F[t][fish_]; out.append((lay(o, overs[0]) * screen * 255).round().clip(0, 255).astype('uint8'))
p = subprocess.Popen('ffmpeg -v error -y -f rawvideo -pix_fmt rgb24 -s 432x514 -r 50/3 -i - -vf split[a][b];[a]palettegen=255[p];[b][p]paletteuse=dither=none build/pictures.gif'.split(), stdin=subprocess.PIPE); [p.stdin.write(o.tobytes()) for o in out]; p.stdin.close(); p.wait()
Image.fromarray(np.concatenate([out[i] for i in (13, 40, 67, 95)], 1)).save('build/pictures.png')
