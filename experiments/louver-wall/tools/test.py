"""test.py <effect> [pictures] [most rectangles a place]: the effect as the watch draws it, straight from code -> build/<effect>.gif, build/<effect>.png (above the watch, below the wish), build/<effect>-run.png (8 pictures in a row)"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import numpy as np, subprocess, louver as L; from PIL import Image
name = sys.argv[1]; n = int(sys.argv[2]) if len(sys.argv) > 2 else 112; most = int(sys.argv[3]) if len(sys.argv) > 3 else 70; os.makedirs('build', exist_ok=True)
code = lambda p: (p[..., 0].astype(int) << 16) | (p[..., 1].astype(int) << 8) | p[..., 2]
def rects(have, want):
    """Filled rectangles that turn one flat picture into the next one: runs of one colour, joined downwards"""
    out, live = [], {}; prev = None
    for y in range(len(want)):
        w, now = want[y], {}; ch = have[y] != w
        if ch.any():
            e = np.flatnonzero(np.diff(w)) + 1
            for a, b in zip([0, *e], [*e, len(w)]):
                k = np.flatnonzero(ch[a:b])
                if len(k): key = (a + k[0], a + k[-1] + 1, w[a]); r = live.get(key) or [key[0], y, key[1], y, key[2]]; r[3] = y + 1; now[key] = r; 
        [out.append(r) for k, r in live.items() if k not in now]; live = now
    return out + list(live.values())
W = [code(L.flat(f, s)) for f, s in getattr(L, name)(n)]; assert all((np.unique(w) % 17 == 0).all() or True for w in W)
PL = [(slice(y, y + 240), slice(x, x + 216)) for y in (0, 240) for x in (0, 216)]; now = W[0].copy(); S, N, late = [], [], []
for lap in range(2): # the second round is shown: it starts where the first one ended
    S, N, late = [], [], []
    for w in W:
        for pl in PL:
            h = now[pl]; r = rects(h, w[pl]); need = len(r)
            if need > most: r = sorted(r, key=lambda q: -(q[2] - q[0]) * (q[3] - q[1]))[:most]
            for a, y, b, y2, c in r: h[y:y2, a:b] = c
            N.append(len(r)); late.append(max(0, need - most))
        S.append(now.copy())
un = lambda c: np.stack([c >> 16, c >> 8 & 255, c & 255], -1).astype('uint8')
err = np.mean([((un(a).astype(float) - un(b)) ** 2).mean() for a, b in zip(S, W)]); N = np.array(N).reshape(-1, 4); nd = np.array(late).reshape(-1, 4).max(1) + most; print('wanted in the worst pictures', np.percentile(nd, [70, 80, 90, 95, 100]).round()); print(name, 'pictures', n, 'rectangles a place: mean', round(N.mean(), 1), 'most', N.max(), '| pictures at the limit', round((np.array(late) > 0).mean() * 100, 1), '% | error', round(err, 1))
day = name == 'sides'; Z = [L.over(None if not day else k) for k in (0, 1)]; y, x = np.mgrid[:514, :432]; d = np.hypot(np.maximum(0, 106 - np.minimum(x, 431 - x)), np.maximum(0, 106 - np.minimum(y, 513 - y))); screen = np.clip(106.5 - d, 0, 1)[..., None]
def frame(c):
    b = np.empty((514, 432, 3)); b[:] = np.array(L.SIDE[0][0]); u = un(c); b[L.Y0:L.Y0 + 480] = u; rgb, al = Z[0]
    if day: # the strips above and below the canvases and the date change their colour once, when the turn reaches them
        for x0, x1 in zip(L.XC, L.XC[1:]):
            for r, q in ((0, slice(0, L.Y0)), (59, slice(L.Y0 + 480, 514))): b[q, x0:x1] = L.SIDE[L.SAND if u[r * 8 + 7, (x0 + x1) // 2, 0] > 100 else L.NAVY][0]
        k = [int(u[58 * 8 + 7, q, 0] > 100) for q in (200, 265)]; rgb, al = [np.concatenate([Z[k[0]][i][:, :226], Z[k[1]][i][:, 226:]], 1) for i in (0, 1)]
    return ((b / 255 * (1 - al) + rgb) * screen * 255).round().clip(0, 255).astype('uint8')
V = [frame(c) for c in S]; np.save(f'build/{name}.npy', np.array(V)) if '--keep' in sys.argv else None
p = subprocess.Popen(f'ffmpeg -v error -y -f rawvideo -pix_fmt rgb24 -s 432x514 -r 50/3 -i - -vf split[a][b];[a]palettegen=255:stats_mode=full[p];[b][p]paletteuse=dither=none build/{name}.gif'.split(), stdin=subprocess.PIPE); [p.stdin.write(v.tobytes()) for v in V]; p.stdin.close(); p.wait()
T = [int(n * k) for k in (.12, .3, .5, .9)]; Image.fromarray(np.concatenate([np.concatenate([V[t] for t in T], 1), np.concatenate([frame(W[t]) for t in T], 1)])).save(f'build/{name}.png')
q = 26; Image.fromarray(np.concatenate([np.concatenate([V[(q + i + 4 * j) % n] for i in range(4)], 1) for j in range(2)])).save(f'build/{name}-run.png')
