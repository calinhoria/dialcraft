"""film.py -> build/serpents.gif: the rectangles of the real encoder are the coloured bodies that slide in and keep gliding; over them the see-through scales in eight steps; the head that lifts is a small picture moved by code."""
import sys, os; sys.argv = ['serpents-film.py']; os.environ.setdefault('FIRST', '0:0'); import time, subprocess; from multiprocessing import get_context; from serpents import *; import rects; from PIL import Image, ImageDraw, ImageFont
rects.CH, rects.CW = BH, BW; rects.B = HERE + '/build/enc'; CALLS = int(os.environ.get('CALLS', 88)); WAKES = [('1009', 'emerald,coral,python,blue', 2, 6), ('1247', 'python,blue,emerald,coral', 0, 5), ('2358', 'coral,emerald,blue,python', 3, 5), ('1836', 'blue,python,coral,emerald', 2, 5)]; JOBS = [(w, p) for w in range(4) for p in range(4)]; HOLE = np.array([1, 0, 1], 'float32'); LATE = .09
def draw(j): w, p = j; t, h, _, sec = WAKES[w]; d = Snake(t[p], h.split(',')[p]); n = sec * FPS; T = [(i + 1) / FPS - LATE * p for i in range(n)]; return d.scales, [d.phase(s) for s in T], [d.eyes(s) for s in T], d.end, np.array([np.where(np.isnan(v), HOLE, np.nan_to_num(v)) for v in map(d.frame, T)], 'float32')
if __name__ == '__main__':
    t0 = time.time()
    with get_context('spawn').Pool(6) as q: R = dict(zip(JOBS, q.map(draw, JOBS, 1)))
    print('drawn', round(time.time() - t0), 's', flush=True); plate = np.broadcast_to(HOLE, (BH, BW, 3)).copy()
    enc = rects.encode({f'{w}{p}': dict(plate=plate, pics=v[4], calls=CALLS, plan=[CALLS] * 200, ming=20, k=3) for (w, p), v in R.items()}); print('encoded', round(time.time() - t0), 's'); V = {}; n = lambda k: np.array([len(f) for f in enc[k]])
    for (w, p), v in R.items():
        own = np.unique(rects.step(v[4][(v[4] != HOLE).any(-1)]), axis=0); near = lambda k: own[((own - np.array(k)) ** 2).sum(1).argmin()]; a = np.full((BH, BW, 3), np.nan, 'float32'); out = []; E = []
        for i, f in enumerate(enc[f'{w}{p}']):
            for x, y, x2, y2, k in f: a[y:y2, x:x2] = np.nan if k is None else near(k) / 255
            out.append(a.copy()); E.append((np.abs(np.where(np.isnan(a), HOLE, a) - v[4][i]).max(-1) > .05).mean() * 100)
        V[w, p] = out; print(WAKES[w][0][p], WAKES[w][1].split(',')[p], 'rect sliding in', n(f'{w}{p}')[:34].mean().round(), 'gliding', n(f'{w}{p}')[40:].mean().round(), 'wrong points %', round(np.mean(E[:34]), 1), round(np.mean(E[40:]), 1))
    for w in range(4): a = sum(n(f'{w}{p}') for p in range(4)); print(WAKES[w][0], 'most', a.max(), '=', round(28 + .076 * a.max()), 'of 62 ms, mean', a.mean().round())
    F = ImageFont.truetype(HERE + '/../../assets/fonts/Montserrat-Bold.ttf', 42); K = Image.new('L', (1728, 2056)); ImageDraw.Draw(K).rounded_rectangle((0, 0, 1727, 2055), 360, 255); K = np.asarray(K.resize((432, 514), 3))[..., None] / 255.; out = HERE + '/build/frames'; subprocess.run(['rm', '-rf', out]); os.makedirs(out); N = 0; H = heads(); EYE = eye(); PIC = {}
    def save(o): global N; Image.fromarray((o * K * 255).clip(0, 255).astype('uint8')).save(f'{out}/{N:04d}.png'); N += 1
    im = Image.fromarray((ground() * 255).astype('uint8')); ImageDraw.Draw(im).text((216, 495), 'SAT 02', font=F, fill=(236, 232, 214), anchor='ms'); W = np.asarray(im) / 255.; BLACK = np.zeros((BH, BW, 3))
    for w, (t, hs, hd, sec) in enumerate(WAKES):
        for i in range(sec * FPS):
            o = W.copy()
            for p in range(4): f = V[w, p][i]; place(o, p, np.dstack([np.nan_to_num(f), np.isfinite(f[..., 0])])); place(o, p, np.dstack([BLACK, R[w, p][0][R[w, p][1][i]]])); [stick(o, EYE, AX[p] + x, AY[p] + y) for x, y in R[w, p][2][i]]
            s = i / FPS - LATE * hd - IN * .92
            if s > 0: # the head: 8 sizes while it lifts, then it sways and the tongue flicks
                k = min(7, int(s * 11)); rise = k / 7; z = s - .75; lick = [0, 1, 2, 3, 2, 3, 3, 2, 1, 0]; q = (z % 1.7) * FPS / 1.3; tg = lick[int(q)] if z > 0 and q < 10 else 0; key = (hs.split(',')[hd], k, tg); PIC[key] = PIC.get(key) if key in PIC else head(H[key[0]], round(46 + 34 * (rise ** .8)), tg); x, y = R[w, hd][3]; stick(o, PIC[key], AX[hd] + x + (5 * np.sin(z * 2.1) if z > 0 else 0), AY[hd] + y + 8 + 6 * rise + (1.5 * np.sin(z * 3.3) if z > 0 else 0))
            save(o)
        for _ in range(5): save(np.zeros((514, 432, 3)))
    subprocess.run(f'ffmpeg -y -loglevel error -framerate 16 -i {out}/%04d.png -vf "split[a][b];[a]palettegen=max_colors=160:stats_mode=full[p];[b][p]paletteuse=dither=none:diff_mode=rectangle" {HERE}/build/serpents.gif', shell=True, check=True)
    b, c, d = [101 + 85 * k for k in range(3)]; z = [np.asarray(Image.open(f'{out}/{i:04d}.png')) for i in (5, 13, 24, 38, 62, b + 10, b + 75, c + 18, c + 80, d + 75)]; cv2.imwrite(HERE + '/build/strip.png', np.concatenate([np.concatenate(z[:5], 1), np.concatenate(z[5:], 1)])[..., ::-1]); print(len(PIC), 'head pictures;', round(time.time() - t0), 's', os.path.getsize(HERE + '/build/serpents.gif') // 1024, 'KB')
