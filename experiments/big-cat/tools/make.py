"""make.py [rectangles] -> ../../previews/rectangle-ideas/20-big-cat.gif, build/stills.png, build/close.png. The cat is one movie for all digits: 4 canvases of 108 x 200 side by side, digits and date are pictures above it."""
import sys, os, subprocess, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); B = os.path.abspath('build/enc'); os.makedirs(B, exist_ok=True); os.environ['BUILD'] = B
import numpy as np; from PIL import Image, ImageDraw, ImageFont; import cells, cat; from paper import mask, FONTS
CW, X = 108, (0, 108, 216, 324); calls = int(sys.argv[1]) if len(sys.argv) > 1 else 90; t0 = time.time(); F = cat.film(); N = len(F); print('film', N, round(time.time() - t0), 's')
cut = lambda p, i: p[:, X[i]:X[i] + CW]; plate = np.zeros((cat.HH, CW, 3)) + cat.BLUE / 255
assert max(np.abs(F[0] - cat.BLUE / 255).max(), np.abs(F[-1] - cat.BLUE / 255).max()) == 0, 'the cat must be out at the join'
cells.encode(B + '/t.loop', {str(i): dict(plate=plate, arrive=[plate] * 2, branches=[[cut(p, i) for p in F]]) for i in range(4)}, (CW, cat.HH), calls, fps=16, ahead=3, ming=int(os.environ.get('G', 40)), label='Big Cat')
subprocess.run([sys.executable, '../burning-timber/tools/ready.py', B + '/t.loop', B + '/ready.loop'], check=True); print('ready file', round(os.path.getsize(B + '/ready.loop') / 1024), 'KB, packed', round(os.path.getsize(B + '/t.loop') / 1024), 'KB')
import struct
def counts(i):
    b = open(f'{B}/d{i}-1.bin', 'rb').read(); q = 0; o = []
    while q < len(b): k = struct.unpack_from('<H', b, q)[0]; o.append(k); q += 2 + k * 4
    return o[:N]
C = np.array([counts(i) for i in range(4)]); t = C.sum(0); print('a canvas: mean', C.mean().round(1), 'most', C.max(), '| a picture, all four: mean', t.mean().round(), 'most', t.max(), '| pictures a second by the rule: mean', round(1000 / (28 + .076 * t.mean()), 1), 'worst', round(1000 / (28 + .076 * t.max()), 1))
S = np.concatenate([np.fromfile(f'{B}/d{i}-1.out', 'uint8').reshape(-1, 240, 432, 3)[:N, :cat.HH, :CW] for i in range(4)], 2)
true = (np.array(F) * 255).round(); print('left over at the join: pixels wrong', int((np.abs(S[-1].astype(int) - S[0]).max(-1) > 0).sum()), '| error over the film', np.abs(S - true).mean().round(2))
seam = [np.abs(S[:, :, x - 1:x + 1].astype(float) - true[:, :, x - 1:x + 1]).mean().round(2) for x in X[1:]]; print('error beside the seams', seam)
ys, xs = np.mgrid[:514, :432]; e = np.hypot(np.maximum(0, 106 - np.minimum(xs, 431 - xs)), np.maximum(0, 106 - np.minimum(ys, 513 - ys))); screen = np.clip(106.5 - e, 0, 1)[..., None]
ORANGE, CREAM = np.array([255, 128, 8.]), np.array([255, 244, 222.]); DY = (14, 300)
def card(t):
    a = np.zeros((514, 432))
    for i, c in enumerate(t): m = np.asarray(Image.fromarray((mask(c) * 255).astype('uint8')).resize((176, 200), Image.LANCZOS)) / 255.; a[DY[i // 2]:DY[i // 2] + 200, (40, 216)[i % 2]:(40, 216)[i % 2] + 176] = m
    im = Image.new('L', (432 * 4, 514 * 4)); d = ImageDraw.Draw(im); f = ImageFont.truetype(FONTS + 'Montserrat-Bold.ttf', 104); s = 'FRI 01'; w = sum(d.textlength(c, f) + 12 for c in s) - 12; x = 864 - w / 2
    for c in s: d.text((x, 260 * 4), c, 255, font=f, anchor='ls'); x += d.textlength(c, f) + 12
    return a[..., None], (np.asarray(im.resize((432, 514), Image.LANCZOS)) / 255.)[..., None]
L = [card(t) for t in ('1009', '2346')]
def frame(s, k, src=S):
    a, d = L[s]; o = np.zeros((514, 432, 3)) + cat.BLUE; o[cat.Y0:cat.Y0 + cat.HH] = src[k]; o = o * (1 - a) + ORANGE * a; o = o * (1 - d) + CREAM * d; return (o * screen).round().clip(0, 255).astype('uint8')
ks = [28, 46, 82, 90, 112, 130, 184, 208]; Image.fromarray(np.concatenate([np.concatenate([frame(s, k) for k in ks[j:j + 4]], 1) for s, j in ((0, 0), (0, 4), (1, 0), (1, 4))])).save('build/stills.png')
Image.fromarray(np.concatenate([np.concatenate([frame(0, 36 + j, q)[190:330, 20:420] for q in (S, true)], 1) for j in range(4)])).resize((1600, 1120), Image.NEAREST).save('build/close.png')
Image.fromarray(np.concatenate([np.concatenate([S[30 + i + j] for j in range(3)], 1) for i in (0, 3, 6, 9)])).save('build/drawn.png')
out = '../../previews/rectangle-ideas/20-big-cat.gif'
w = subprocess.Popen('ffmpeg -v error -y -f rawvideo -pix_fmt rgb24 -s 432x514 -r 50/3 -i - -vf split[a][b];[a]palettegen=255[p];[b][p]paletteuse=dither=none'.split() + [out], stdin=subprocess.PIPE); [w.stdin.write(frame(s, k).tobytes()) for s in (0, 1) for k in range(N)]; w.stdin.close(); w.wait(); print(round(time.time() - t0), 's', os.path.getsize(out) // 1024, 'KB gif')
