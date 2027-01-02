"""Fresh Paint, effect test. A coat runs down the cell: behind its edge the new digit (coat colour) and the new wall, ahead of it the old digit. One movie a pair of digits, recoloured by a table.
paint.py [rectangles] -> ../../previews/rectangle-ideas/18-fresh-paint.gif, build/stills.png"""
import sys, os, subprocess, time; H_ = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H_); R_ = H_ + '/..'; B = os.path.abspath(R_ + '/build/enc'); os.makedirs(B, exist_ok=True); os.environ['BUILD'] = B
import numpy as np; from PIL import Image, ImageDraw, ImageFont; from scipy.ndimage import distance_transform_edt as E
import cells; from paper import mask, CW, CH, XS, YS, FONTS
GIF = R_ + '/../../previews/rectangle-ideas/18-fresh-paint.gif'
WALL = (255, 238, 221); BLUE, DEEP = (0, 34, 187), (0, 17, 136); CORAL, LIPC = (255, 102, 85), (204, 51, 51); GREEN, LIPG = (0, 153, 102), (0, 102, 68)
N, FPS, SUB = 30, 16, 20; Yg, Xg = np.mgrid[:CH, :CW].astype(float) + .5; S = lambda u: np.clip(u, 0, 1) ** 2 * (3 - 2 * np.clip(u, 0, 1))
def smin(a, b, k): h = np.maximum(k - np.abs(a - b), 0) / k; return np.minimum(a, b) - h * h * k / 4   # the fillet surface tension makes
def capsule(x, y0, y1, r0, r1): u = np.clip((Yg - y0) / max(y1 - y0, 1e-3), 0, 1); return np.hypot(Xg - x, Yg - (y0 + u * (y1 - y0))) - (r0 + (r1 - r0) * u)
def coat(a, b, seed):
    """N distance fields: < 0 = covered by the new coat. Drips hang where both digits have most paint."""
    r = np.random.default_rng(seed); c = (np.minimum(mask(a), mask(b)) > .5).sum(0).astype(float); c = np.convolve(c, np.ones(25) / 25, 'same'); xs = []
    top = c[20:-20].max()
    while len(xs) < 2:
        q = c.copy(); q[:20] = q[-20:] = -1; [q.__setitem__(slice(max(0, int(x) - 42), int(x) + 42), -1) for x in xs]
        if q.max() < .55 * top: break
        xs.append(float(q.argmax()))
    D = [dict(x=x, p=-34., m=r.uniform(.55, 1.15) + .25 * (i == 0), v=0., run=i == 0) for i, x in enumerate(xs)]; ph = r.uniform(0, 6.28, 3); Y = -34.; out = []; dt = 1 / FPS / SUB
    for n in range(N):
        for s in range(SUB):
            t = (n + s / SUB) / N; V = 150 * (.55 + .45 * S(t / .25)) + 90 * S((t - .7) / .3); Y += V * dt
            for d in D:   # the bead swells while it hangs, runs when it is heavy, leaves paint behind and slows down again
                if d['m'] > 1.15: d['run'] = True
                if d['m'] < .62: d['run'] = False
                d['m'] += dt * (-1.5 if d['run'] else 1.9); go = V * (1.75 if d['run'] else .55); d['v'] += (go - d['v']) * dt / .07; d['p'] = max(d['p'] + d['v'] * dt, Y + 4)
        x = Xg[0]; f = Y + 7 * np.sin(x / 31 + ph[0] + t) + 4 * np.sin(x / 17 + ph[1] - t); g = np.gradient(f); z = (Yg - f) / np.sqrt(1 + g * g)
        for d in D:
            rb = 8.5 + 4.5 * d['m']; lead = d['p'] - Y; rn = max(5.5, rb * .95 - lead * .09); z = smin(z, smin(capsule(d['x'], Y - 12, d['p'], rn + 3, rn), np.hypot(Xg - d['x'], Yg - d['p']) - rb, 10), 22)
        out.append(z)
    return out
def near(c, hole): i = E(~hole, return_distances=False, return_indices=True); return c[i[0], i[1]]   # under the mask colours may bleed: fewer rectangles
def over(p, col, a): return p * (1 - a[..., None]) + np.array(col, float) * a[..., None]
def change(a, b, old, new, lip, seed):
    A, Q = mask(a), mask(b); hole = np.maximum(A, Q) > .02; Ao, Bo = near(A > .5, hole), near(Q > .5, hole); w = lambda m, c, e: np.where(m[..., None], np.array(c, float), np.array(e, float))
    before, after, edge = w(Ao, old, WALL), w(Bo, new, WALL), w(Bo, lip, WALL); F = []
    for z in coat(a, b, seed):
        up = (z < 0) * 1.; dn = np.full_like(z, 99); dn[:-5] = z[5:]; dn[-5:] = z[-1:]; body = (np.maximum(z, dn) < 0) * 1.; F.append(over(over(before, 0, up) + edge * up[..., None], 0, body) + after * body[..., None])
    F[-1] = after.copy(); return before / 255, [f / 255 for f in F]
DRIP = {'1': (107, 0, 168), '4': (119, 82, 182)}   # x, top, end of the run; one short table row a digit
def quiet(c, n=56):
    """One slow fat drip in a deeper tone: gathers at the top rim, runs, hangs, runs on, is absorbed."""
    x, top, end = DRIP[c]; base = np.broadcast_to(np.array(BLUE, float), (CH, CW, 3)).copy(); F = []; p = float(top); L = end - top
    for k in range(n):
        u = k / n; go = S((u - .12) / .3) * .48 + S((u - .5) / .24) * .52; p = top + 4 + (L - 20) * go; hang = np.exp(-((u - .48) / .07) ** 2); rb = 15 * S(u / .14) + 2.5 * hang; dry = S((u - .70) / .24); rb *= 1 - .35 * S((u - .76) / .2)
        tail = min(p, max(top - 24, p - 62 + 48 * S((u - .72) / .22))); rn = max(.1, rb * .62); z = smin(capsule(x, tail, p, rn * .3, rn), np.hypot(Xg - x, Yg - p) - rb, 12); q = np.array(DEEP, float) + (np.array(BLUE, float) - np.array(DEEP, float)) * dry
        F.append(over(base, q, np.clip(.5 - z, 0, 1) * (rb > 1) * (k < n - 2)))
    return base / 255, [f / 255 for f in F]
def date():
    im = Image.new('L', (432, 514)); d = ImageDraw.Draw(im); F = ImageFont.truetype(FONTS + 'Montserrat-Bold.ttf', 30); s = 'FRI 01'; w = sum(d.textlength(c, F) + 3 for c in s) - 3; x = 216 - w / 2
    for c in s: d.text((x, 268), c, 255, font=F, anchor='ls'); x += d.textlength(c, F) + 3
    return np.asarray(im) / 255.
def enc(name, clips, calls):
    cells.encode(f'{B}/{name}.loop', {k: dict(plate=p, arrive=F, branches=[[F[-1]] * 3]) for k, (p, F) in clips.items()}, (CW, CH), calls, fps=FPS, ahead=3, ming=int(os.environ.get('GAIN', 40)), label=name)
    subprocess.run([sys.executable, H_ + '/ready.py', f'{B}/{name}.loop', f'{B}/{name}-ready.loop'], check=True); print(name, 'ready', round(os.path.getsize(f'{B}/{name}-ready.loop') / 1024, 1), 'KB'); o = {}; n = {}
    for k, (p, F) in clips.items():
        o[k] = np.fromfile(f'{B}/d{k}-0.out', 'uint8').reshape(-1, 240, 432, 3)[:len(F), :CH, :CW].copy(); b = open(f'{B}/d{k}-0.bin', 'rb').read(); q = 0; l = []
        while q < len(b): c = int.from_bytes(b[q:q + 2], 'little'); l.append(c); q += 2 + 4 * c
        l = l[:len(F)]; n[k] = l; print(' ', k, 'rectangles mean', round(np.mean(l), 1), 'most', max(l), 'bytes', sum(l) * 4 + 2 * len(l), 'pictures a second at mean / most', round(1000 / (28 + .076 * np.mean(l)), 1), round(1000 / (28 + .076 * max(l)), 1))
    return o, n
PAIRS = {'91': ('0', '1', BLUE, CORAL, LIPC, 5), '90': ('9', '0', BLUE, CORAL, LIPC, 8), '67': ('6', '7', BLUE, GREEN, LIPG, 3)}
if __name__ == '__main__':
    calls = int(sys.argv[1]) if len(sys.argv) > 1 else 88; t0 = time.time()
    C, nc = enc('coat', {k: change(*v) for k, v in PAIRS.items()}, calls); Q, nq = enc('drip', {c: quiet(c) for c in DRIP}, 40)
    ys, xs = np.mgrid[:514, :432]; e = np.hypot(np.maximum(0, 106 - np.minimum(xs, 431 - xs)), np.maximum(0, 106 - np.minimum(ys, 513 - ys))); screen = np.clip(106.5 - e, 0, 1)[..., None]; back = over(np.broadcast_to(np.array(WALL, float), (514, 432, 3)), BLUE, date()); M = {c: mask(c) for c in '0123456789'}
    flat = lambda col: np.broadcast_to(np.array(col, float), (CH, CW, 3)); show = lambda c, p: over(flat(WALL), 0, M[c] if isinstance(c, str) else c) + p * (M[c] if isinstance(c, str) else c)[..., None]
    QUIET, HOLD = 56, 9; SCENES = [('1009', {0: '1'}, {3: ('90', 0), 2: ('91', 4)}), ('2346', {2: '4'}, {3: ('67', 0)})]; LEN = QUIET + N + 4 + HOLD
    def frame(s, k):
        T, drip, ch = SCENES[s]; o = back.copy()
        for i, c in enumerate(T):
            p = show(c, flat(BLUE))
            if i in drip and k < QUIET: p = show(c, Q[drip[i]][k].astype(float))
            if i in ch:
                key, lag = ch[i]; j = k - QUIET - lag; a, b, _, new = PAIRS[key][:4]
                if 0 <= j < N: p = show(np.maximum(M[a], M[b]), C[key][j].astype(float))
                elif j >= N: p = show(b, flat(new))
            o[YS[i // 2]:YS[i // 2] + CH, XS[i % 2]:XS[i % 2] + CW] = p
        return (o * screen).round().clip(0, 255).astype('uint8')
    A = [frame(s, k) for s in (0, 1) for k in range(LEN)]; d = [np.abs(A[i].astype(int) - A[i - 1]).mean() for i in range(len(A))]; print('join of a scene: first drip picture against the still digit', np.abs(A[0].astype(int) - frame(0, QUIET - 1)).mean().round(3), 'last coat picture against the finished digits', d[QUIET + N + 4].round(3), '; time cut', d[0].round(1), d[LEN].round(1), '; length', len(A) / FPS, 's')
    w = subprocess.Popen(f'ffmpeg -v error -y -f rawvideo -pix_fmt rgb24 -s 432x514 -r 50/3 -i - -vf split[a][b];[a]palettegen=255[p];[b][p]paletteuse=dither=none {GIF}'.split(), stdin=subprocess.PIPE); [w.stdin.write(a.tobytes()) for a in A]; w.stdin.close(); w.wait()
    pick = [20, 34, QUIET + 8, QUIET + 14, QUIET + 20, QUIET + 26]; Image.fromarray(np.concatenate([np.concatenate([A[s * LEN + k] for k in pick], 1) for s in (0, 1)])).save(R_ + '/build/stills.png')
    Image.fromarray(np.concatenate([np.concatenate([A[s * LEN + QUIET + k][270:500, 30:402] for k in range(c, c + 4)], 1) for s in (0, 1) for c in (10, 14)])).save(R_ + '/build/near.png'); Image.fromarray(A[QUIET + 15]).resize((864, 1028), 0).save(R_ + '/build/big.png')
    Image.fromarray(np.concatenate([np.concatenate([A[s * LEN + k][y:y + 210, 36:212] for k in range(2, 56, 5)], 1) for s, y in ((0, 24), (1, 280))])).save(R_ + '/build/drips.png')
    Image.fromarray(np.concatenate([np.concatenate([A[s * LEN + QUIET + k][276:494, 36:396] for k in range(c, c + 5)], 1) for s, c in ((0, 2), (0, 20), (0, 25), (1, 1), (1, 20), (1, 25))])).save(R_ + '/build/ends.png')
    print(round(time.time() - t0), 's', os.path.getsize(GIF) // 1024, 'KB gif')
