"""film.py -> build/lava.npz and build/lava.gif: the wax as rectangles of the real encoder, painted as the watch would paint them, under the glass."""
import sys, os; sys.argv = ['lava-film.py']; os.environ['FIRST'] = '0:0'; import time as clock, subprocess; from multiprocessing import get_context; from lava import *; import rects; FILM = int(os.environ.get('FILM', 160)); from PIL import Image, ImageDraw, ImageFont
CALLS = int(os.environ.get('CALLS', 92)); WAKES = [('1009', 'pink', 10), ('1247', 'sea', 5), ('2358', 'sun', 5), ('1836', 'lime', 5)]; LEVELS = int(os.environ.get('LEVELS', 6)); TAG = os.environ.get('TAG', ''); rects.B = HERE + '/build/enc' + TAG
if TAG: WAKES = WAKES[:1]
JOBS = sorted({(p, c) for t, _, _ in WAKES for p, c in enumerate(t)})
def draw(j): # wax in red and green, darkness in blue
    p, c = j; B = balls(c, p); far = edt(shape(c) < .5) > 4; o = np.zeros((min(N, FILM), CH, CW, 3), 'uint8')
    for i in range(len(o)): v, k = wax(c, p, i, B), np.rint(dark(i) * 6) / 6; v = np.where(far, 0, np.where(v < .17, 0, .3 + .7 * np.rint(np.clip((v - .3) / .7, 0, 1) * (LEVELS - 1)) / (LEVELS - 1))); o[i] = np.stack([v, v, k], -1) * 255
    return o
if __name__ == '__main__':
    t0 = clock.time()
    with get_context('spawn').Pool(6) as q: P = dict(zip(JOBS, q.map(draw, JOBS, 1)))
    print('drawn', round(clock.time() - t0)); plate = np.zeros((CH, CW, 3), 'float32'); enc = rects.encode({f'{p}_{c}': dict(plate=plate, pics=(a.astype('float32') / 255 for a in P[p, c]), calls=CALLS, plan=[CALLS + 6] * (N + 8), ming=int(os.environ.get('MING', 20)), k=3) for p, c in JOBS}); print('encoded', round(clock.time() - t0))
    PLAY = {}; CNT = {}
    for p, c in JOBS:
        a = np.zeros((CH, CW, 3), 'uint8'); o = []; fr = enc[f'{p}_{c}']; CNT[p, c] = np.array([len(r) for r in fr])
        for i in list(range(len(fr))) + (list(range(SHOW, N)) if len(fr) == N else []):
            for x, y, x2, y2, k in fr[i]: a[y:y2, x:x2] = (0, 0, 0) if k is None else k
            o.append(a.copy())
        PLAY[p, c] = o; m = shape(c) > .5; e = [np.abs(q[m].astype(int) - P[p, c][i if i < N else i - LOOP][m]).mean() for i, q in enumerate(o)]; e += [np.nan] * (N + LOOP - len(e)); print(p, c, 'rectangles mean', round(CNT[p, c].mean()), 'most', CNT[p, c].max(), '| error of 255: waking', round(np.nanmean(e[:SHOW]), 1), 'loop', round(np.nanmean(e[SHOW:N]), 1), 'second round', round(np.nanmean(e[N:]), 1))
    for t, _, _ in WAKES: s = sum(CNT[p, c] for p, c in enumerate(t)); print(t, 'heaviest picture', s.max(), 'rectangles =', round(28 + .076 * s.max()), 'of 62 ms, mean', round(s.mean()))
    F = ImageFont.truetype(HERE + '/../../assets/fonts/Montserrat-Bold.ttf', 34); K = Image.new('L', (1728, 2056)); ImageDraw.Draw(K).rounded_rectangle((0, 0, 1727, 2055), 360, 255); K = np.asarray(K.resize((432, 514), 3))[..., None] / 255.; out = HERE + '/build/frames' + TAG; subprocess.run(['rm', '-rf', out]); os.makedirs(out); n = 0
    def save(o): global n; Image.fromarray((o * K * 255).clip(0, 255).astype('uint8')).save(f'{out}/{n:04d}.png'); n += 1
    for t, name, sec in WAKES:
        L = LOOKS[name]; W, _ = wall(t, L); im = Image.fromarray((W * 255).clip(0, 255).astype('uint8')); ImageDraw.Draw(im).text((216, 495), 'SAT 02', font=F, fill=tuple(int(255 * v) for v in L['rim']), anchor='ms'); W = np.asarray(im) / 255.
        for i in range(sec * FPS):
            o = W.copy()
            for p, c in enumerate(t):
                a = PLAY[p, c][i] / 255.; v, d = (a[..., 0] * 3 + a[..., 1] * 5) / 8, a[..., 2]; k = np.clip(v / .2, 0, 1)[..., None]; q = liquid(L) * (1 - k) + ramp(v, L) * k; q = np.rint(q * 15) / 15 * (k > 0) + q * (k == 0); q = q * (1 - .8 * d[..., None]); al, r = cover(c); q += (np.array(L['rim']) - q) * (r * (1 - .5 * dark(i).mean()))[..., None]
                s = o[PY[p]:PY[p] + CH, PX[p]:PX[p] + CW]; h, w = s.shape[:2]; s[:] = (s + (q - s) * al[..., None])[:h, :w]
            save(o)
        for _ in range(6): save(np.zeros((514, 432, 3)))
    subprocess.run(f'ffmpeg -y -loglevel error -framerate 16 -i {out}/%04d.png -vf "split[a][b];[a]palettegen=stats_mode=full[p];[b][p]paletteuse=dither=bayer:bayer_scale=4" {HERE}/build/lava{TAG}.gif', shell=True, check=True)
    pick = [3, 8, 14, 22, 30, 40, 55, 70, 85, 100] if TAG else [3, 8, 16, 48, 80, 112, 144, 166 + 60, 166 + 86 + 60, 166 + 2 * 86 + 60]; r = [np.asarray(Image.open(f'{out}/{i:04d}.png')) for i in pick]; Image.fromarray(np.concatenate([np.concatenate(r[:5], 1), np.concatenate(r[5:], 1)])).save(HERE + f'/build/strip{TAG}.png'); print(round(clock.time() - t0), 's', os.path.getsize(HERE + f'/build/lava{TAG}.gif') // 1024, 'KB')
