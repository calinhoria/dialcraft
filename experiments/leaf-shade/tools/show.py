"""show.py films -> build/leaf-shade.gif, build/stills.png, build/near.png: what the watch draws, wall and date over it"""
import sys, os, subprocess; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(1, '../ink-windows/tools'); import numpy as np; from PIL import Image, ImageDraw, ImageFont; from paper import mask, CW, CH, XS, YS, FONTS; from film import TONE; from replay import play
GREEN, THIN = np.array([6, 50, 36.]), .86 # the wall lets 14 % of the canvas through: so the leaves sway on it too, for nothing
ys, xs = np.mgrid[:514, :432]; e = np.hypot(np.maximum(0, 106 - np.minimum(xs, 431 - xs)), np.maximum(0, 106 - np.minimum(ys, 513 - ys))); screen = np.clip(106.5 - e, 0, 1)[..., None]
def wall(t):
    h = np.zeros((514, 432)); [h.__setitem__((slice(YS[i // 2], YS[i // 2] + CH), slice(XS[i % 2], XS[i % 2] + CW)), mask(c)) for i, c in enumerate(t)]; im = Image.new('L', (432, 514)); d = ImageDraw.Draw(im); F = ImageFont.truetype(FONTS + 'Montserrat-Bold.ttf', 30); s = 'FRI 01'; x = 216 - (sum(d.textlength(c, F) + 3 for c in s) - 3) / 2
    for c in s: d.text((x, 268), c, 255, font=F, anchor='ls'); x += d.textlength(c, F) + 3
    q = np.asarray(im)[..., None] / 255.; h = h[..., None]; a = (1 - h) * THIN; return GREEN * (1 - q) + np.array([250, 244, 210]) * q, np.maximum(a, q)
def frames(t, plan, f='build/leaf-shade.loop'):
    P, a = wall(t); C = [play(f, str(i), plan) for i in range(4)]; n = [sum(c[2][k] for c in C) / 4 for k in range(len(C[0][2]))]; o = []
    for k in range(len(n)):
        s = np.empty((514, 432, 3)); s[:] = TONE[0]
        for i, (p, h, _) in enumerate(C): s[1 + 256 * (i // 2):257 + 256 * (i // 2), 216 * (i % 2):216 + 216 * (i % 2)] = np.where(h[k][..., None], TONE[0], p[k])
        o.append(((P * a + s * (1 - a)) * screen).round().astype('uint8'))
    return np.array(o), [c[2] for c in C]
def gif(F, out): w = subprocess.Popen(f'ffmpeg -v error -y -f rawvideo -pix_fmt rgb24 -s 432x514 -r 50/3 -i - -vf split[a][b];[a]palettegen=255[p];[b][p]paletteuse=dither=none {out}'.split(), stdin=subprocess.PIPE); w.stdin.write(F.tobytes()); w.stdin.close(); w.wait(); print(out, len(F), 'pictures', os.path.getsize(out) // 1024, 'KB')
if __name__ == '__main__':
    plan = [int(v) for v in sys.argv[1]]; A, n = frames('1009', plan); B, _ = frames('2346', plan); N = len(A); r = np.array(n); print('rectangles a place: mean', r.mean().round(1), 'most', r.max(), '| a picture, four places:', r.sum(0).mean().round(), 'most', r.sum(0).max(), '| pictures/s', round(1000 / (28 + .076 * r.sum(0).mean()), 1), 'worst', round(1000 / (28 + .076 * r.sum(0).max()), 1))
    d = np.abs(A.astype(int) - np.roll(A, 1, 0).astype(int)).mean((1, 2, 3)); print('change from picture to picture: mean', d[1:].mean().round(2), 'most', d[1:].max().round(2), 'joins', [d[k].round(2) for k in range(0, N, 160)])
    gif(np.concatenate([A, B]), 'build/leaf-shade.gif'); k = [20, 60, 66, 100] if N == 160 else [20, 62, 160 + 50, 160 + 90]; Image.fromarray(np.concatenate([np.concatenate([X[i] for i in k], 1) for X in (A, B)])).save('build/stills.png')
    s = int(sys.argv[2]) if len(sys.argv) > 2 else 56; Image.fromarray(np.concatenate([np.concatenate([A[s + j][20:240, 200:400] for j in range(r, r + 4)], 1) for r in (0, 4)])).resize((1600, 880), 0).save('build/near.png')
