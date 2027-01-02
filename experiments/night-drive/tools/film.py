"""film.py [rectangles] -> the movies through the real encoder, build/ready.loop, build/stills.png, the GIF. Shows exactly what the watch would draw."""
import sys, os, subprocess; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); B = os.path.abspath('build/enc'); os.makedirs(B, exist_ok=True); os.environ['BUILD'] = B
import numpy as np, struct, json, cells; from concurrent.futures import ProcessPoolExecutor; from PIL import Image, ImageDraw, ImageFont; from drive import *; from paper import XS, YS, FONTS
IN = 12; KEYS = [0, 1, 2, 3, 4, 6, 9]; calls = int(sys.argv[1]) if len(sys.argv) > 1 else 75
if __name__ == '__main__':
    with ProcessPoolExecutor(2) as ex: M = dict(zip(KEYS, ex.map(movie, KEYS)))
    cells.encode(B + '/t.loop', {str(k): dict(plate=m[0] / 255, arrive=[f / 255 for f in m[3][:IN]], branches=[[f / 255 for f in m[3][IN:] + m[3][:IN]]]) for k, m in M.items()}, (CW, CH), calls, fps=16, ahead=2, ming=300, label='Night Drive')
    subprocess.run([sys.executable, 'tools/ready.py', B + '/t.loop', 'build/ready.loop'], check=True); S = {}; U = {}
    b = open('build/ready.loop', 'rb').read(); n = struct.unpack_from('<I', b, 4)[0]; s = json.loads(b[8:8 + n]); at = 8 + n + 1024; k_ = sum(s['n']) + 1; off = struct.unpack_from(f'<{k_ + 1}I', b, at); cnt = [(off[i + 1] - off[i] - 2) // 5 for i in range(k_)]; R = {}
    for k in KEYS:
        v = np.fromfile(f'{B}/d{k}-1.out', 'uint8').reshape(-1, 240, 432, 3)[:N, :CH, :CW]; p = np.fromfile(f'{B}/d{k}-1.under', 'uint8').reshape(240, 432, 3)[:CH, :CW]; v = np.where((v == p).all(-1, keepdims=True), M[k][0], v.astype(float)); S[k] = np.roll(v, IN, 0) # holes: the still picture
        f = s['digits'][str(k)]['first'] + IN; R[k] = np.roll(cnt[f:f + N], IN); d = [np.abs(S[k][i] - S[k][i - 1]).mean() for i in range(N)]
        print('digit', k, 'rectangles', round(np.mean(R[k])), 'most', max(R[k]), '| change a picture: mean', round(np.mean(d), 2), 'most', round(max(d), 2), 'at the join', round(d[0], 2), 'encoder join', round(d[IN], 2), '| KB', round((sum(R[k]) + sum(cnt[f - IN:f])) * 5 / 1024), '| off', round(np.abs(S[k] - np.array(M[k][3]))[:, M[k][1] > .5].mean(), 2))
    im = Image.new('L', (432, 514)); dr = ImageDraw.Draw(im); F = ImageFont.truetype(FONTS + 'Montserrat-Bold.ttf', 30); t = 'FRI 01'; x = 216 - (sum(dr.textlength(c, F) + 3 for c in t) - 3) / 2
    for c in t: dr.text((x, 268), c, 255, font=F, anchor='ls'); x += dr.textlength(c, F) + 3
    q = np.asarray(im)[..., None] / 255.; ys, xs = np.mgrid[:514, :432]; e = np.hypot(np.maximum(0, 106 - np.minimum(xs, 431 - xs)), np.maximum(0, 106 - np.minimum(ys, 513 - ys))); screen = np.clip(106.5 - e, 0, 1)[..., None]
    def phase(t, i): return N // 2 if t[i] in t[:i] else 0  # the same digit twice: half a round later
    def frame(t, n):
        o = np.zeros((514, 432, 3)) + GROUND; o = o * (1 - q) + RIM * q
        for i, c in enumerate(t): k = int(c); o[YS[i // 2]:YS[i // 2] + CH, XS[i % 2]:XS[i % 2] + CW] = full(k, S[k][(n + phase(t, i)) % N], M[k][1], M[k][2])
        return (o * screen).round().clip(0, 255).astype('uint8')
    for t in ('1009', '2346'): r = sum(np.roll(R[int(c)], -phase(t, i)) for i, c in enumerate(t)); print(t, 'all four places: mean', round(r.mean()), 'most', r.max(), 'pictures a second', round(1000 / (28 + .076 * r.mean()), 1), 'least', round(1000 / (28 + .076 * r.max()), 1))
    Image.fromarray(np.concatenate([np.concatenate([frame(t, n) for n in (10, 50, 90, 130)], 1) for t in ('1009', '2346')])).save('build/stills.png')
    for name, t, n in (('a', '1009', 44), ('b', '2346', 88)): Image.fromarray(np.concatenate([frame(t, n + j)[:, :] for j in (0, 1, 2)], 1)).resize((2592, 1028 * 1), 0).save(f'build/next-{name}.png')
    for k in KEYS: Image.fromarray(np.concatenate([np.concatenate([full(k, S[k][a + j], M[k][1], M[k][2])for j in range(0, 20, 4)], 1) for a in (40, 60, 80)]).clip(0, 255).astype('uint8')).resize((1760, 1236), 0).save(f'build/run-{k}.png')
    out = '../../previews/rectangle-ideas/17-night-drive.gif'
    w = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '432x514', '-r', '50/3', '-i', '-', '-vf', 'split[a][b];[a]palettegen=255[p];[b][p]paletteuse=dither=none', out], stdin=subprocess.PIPE)
    [w.stdin.write(frame(t, n).tobytes()) for t in ('1009', '2346') for n in range(N)]; w.stdin.close(); w.wait(); print('gif', os.path.getsize(out) // 1024, 'KB')
