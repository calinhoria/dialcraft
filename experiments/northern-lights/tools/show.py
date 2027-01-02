"""show.py name [gif] -> build/<name>.png (stills), -near.png (8 neighbours), numbers; gif: the GIF"""
import sys, os, subprocess; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from face import *; from replay import play; import aurora as A
name = sys.argv[1]; f = f'build/{name}.loop'; own = name.endswith('-own'); q = np.load(f'build/{name.split("-")[0]}.npy')
def frames(t):
    C = [play(f, f'{i}{t[i]}' if own else str(i), [0, 0]) for i in range(4)]; C = [(p[A.N:], h[A.N:], n[A.N:]) for p, h, n in C]; o = np.repeat(sky()[None], A.N, 0)
    for i, (p, h, _) in enumerate(C): z = o[:, 240 * (i // 2):240 * (i // 2) + 240, 216 * (i % 2):216 * (i % 2) + 216]; z[:] = np.where(h[..., None], z, p)
    return o, np.array([c[2] for c in C])
S = {}; r = []
for t in ('1009', '2346'):
    o, n = frames(t); r.append(n); S[t] = np.array([join(p, t) for p in o]); d = np.abs(S[t].astype(int) - np.roll(S[t], 1, 0)).mean((1, 2, 3)); want = sky()[None].repeat(A.N, 0); want[:, :480] = np.where(q[..., None] > 0, A.TONE[q], want[:, :480]); see = (digits(t) < .5) & (screen[..., 0] > .5); off = (np.abs(o - want).max(-1) > 8)[:, see].mean()
    print(t, 'rectangles a place: mean', n.mean().round(1), 'places', n.mean(1).round(), 'most', n.max(), '| four places', n.sum(0).mean().round(), 'most', n.sum(0).max(), '| pictures/s', round(1000 / (28 + .076 * n.sum(0).mean()), 1), 'worst', round(1000 / (28 + .076 * n.sum(0).max()), 1), '| change mean', d[1:].mean().round(2), 'most', d[1:].max().round(2), 'join', d[0].round(2), '| visible points of a wrong colour', round(off * 100, 2), '%')
Image.fromarray(np.concatenate([np.concatenate([S[t][k] for k in (10, 50, 90, 130)], 1) for t in S])).save(f'build/{name}.png')
Image.fromarray(np.concatenate([np.concatenate([S['1009'][60 + j + k][150:400, 0:250] for j in range(4)], 1) for k in (0, 4)])).resize((2000, 1000), 0).save(f'build/{name}-near.png')
if 'gif' in sys.argv:
    out = '../../previews/rectangle-ideas/19-northern-lights.gif'; w = subprocess.Popen(f'ffmpeg -v error -y -f rawvideo -pix_fmt rgb24 -s 432x514 -r 50/3 -i - -vf split[a][b];[a]palettegen=255[p];[b][p]paletteuse=dither=none {out}'.split(), stdin=subprocess.PIPE); w.stdin.write(S['1009'].tobytes() + S['2346'].tobytes()); w.stdin.close(); w.wait(); print(out, os.path.getsize(out) // 1024, 'KB'); os.replace(f'build/{name}.png', 'build/stills.png')
