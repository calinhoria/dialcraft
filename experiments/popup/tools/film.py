"""film.py -> build/popup.gif: while the paper moves, the rectangles of the real encoder are the whole digit, its folds and its shadow; when it stands, the sharp paper picture takes its place."""
import sys, os; sys.argv = ['popup-film.py']; os.environ.setdefault('FIRST', '0:0'); import time, subprocess; from multiprocessing import get_context; from popup import *; import rects; from PIL import Image, ImageDraw, ImageFont
rects.CH, rects.CW = BH, BW; rects.B = HERE + '/build/enc'; CALLS = int(os.environ.get('CALLS', 88)); WAKES = [('1009', 'coral,sun,mint,white', 'zigzag', 7), ('1247', 'orange,lilac,lime,pink', 'map', 5), ('2358', 'white,coral,sun,mint', 'fan', 5), ('1836', 'lime,pink,white,orange', 'stand', 5)]; JOBS = [(w, p) for w in range(4) for p in range(4)]; HOLE = np.array([1, 0, 1], 'float32'); END = round(DONE * FPS)
def draw(j): w, p = j; t, h, kind, _ = WAKES[w]; d = Paper(t[p], h.split(',')[p]); return d.full, d.soft, d.body, np.array([np.where(np.isnan(v), HOLE, np.nan_to_num(v)) for v in (d.frame(kind, (i + 1) / FPS - .06 * p) for i in range(END))], 'float32')
if __name__ == '__main__':
    t0 = time.time()
    with get_context('spawn').Pool(6) as q: R = dict(zip(JOBS, q.map(draw, JOBS, 1)))
    print('drawn', round(time.time() - t0), 's', flush=True); plate = np.broadcast_to(HOLE, (BH, BW, 3)).copy()
    enc = rects.encode({f'{w}{p}': dict(plate=plate, pics=v[3], calls=CALLS, plan=[CALLS] * 99, ming=20, k=2) for (w, p), v in R.items()}); print('encoded', round(time.time() - t0), 's'); V = {}; n = lambda k: np.array([len(f) for f in enc[k]])
    for (w, p), v in R.items():
        own = np.unique(rects.step(v[3][(v[3] != HOLE).any(-1)]), axis=0); near = lambda k: own[((own - np.array(k)) ** 2).sum(1).argmin()] # no colour of another digit
        a = np.full((BH, BW, 3), np.nan, 'float32'); out = []; E = []
        for i, f in enumerate(enc[f'{w}{p}']):
            for x, y, x2, y2, k in f: a[y:y2, x:x2] = np.nan if k is None else near(k) / 255
            out.append(a.copy()); E.append((np.isnan(a[..., 0]) != (v[3][i] == HOLE).all(-1)).mean() * 100)
        V[w, p] = out; print(WAKES[w][2], WAKES[w][0][p], 'outline wrong %, mean', round(np.mean(E), 2), 'most', round(max(E), 1), 'at picture', int(np.argmax(E)), '; last', round(E[-1], 2))
    for w in range(4): a = sum(n(f'{w}{p}') for p in range(4)); print(WAKES[w][0], 'most', a.max(), '=', round(28 + .076 * a.max()), 'of 62 ms, mean', a.mean().round())
    F = ImageFont.truetype(HERE + '/../../assets/fonts/Montserrat-Bold.ttf', 42); K = Image.new('L', (1728, 2056)); ImageDraw.Draw(K).rounded_rectangle((0, 0, 1727, 2055), 360, 255); K = np.asarray(K.resize((432, 514), 3))[..., None] / 255.; out = HERE + '/build/frames'; subprocess.run(['rm', '-rf', out]); os.makedirs(out); N = 0
    def save(o): global N; Image.fromarray((o * K * 255).clip(0, 255).astype('uint8')).save(f'{out}/{N:04d}.png'); N += 1
    tx = Image.new('L', (432, 514)); ImageDraw.Draw(tx).text((216, 495), 'SAT 02', font=F, fill=255, anchor='ms'); tx = np.asarray(tx) / 255.; P = page(); P = P * (1 - .6 * G(move(tx.copy(), 3, 2), 2.2)[..., None]); P = P * (1 - tx[..., None]) + np.array([.95, .95, .95]) * tx[..., None]; CL = [cloud(66), cloud(58)]
    for w, (t, hs, kind, sec) in enumerate(WAKES):
        for i in range(sec * FPS):
            o = P.copy(); s = i / FPS
            for c, (x, y, v) in enumerate(((-16, 90, 3.2), (366, 214, -3.2))): x, y = round(x + v * s), round(y + 3 * np.sin(s * 1.5 + c * 2)); q = CL[c]; q = q[:, max(0, -x):432 - x]; z = np.s_[y:y + len(q), max(0, x):max(0, x) + q.shape[1]]; o[z] = o[z] * (1 - q[..., 3:]) + q[..., :3] * q[..., 3:]
            for p in range(4):
                full, soft, body, _ = R[w, p]
                if i >= END: place(o, p, full); continue
                k = (END - i - 1) // 4; place(o, p, np.dstack([np.broadcast_to(SHADE * .5, (BH, BW, 3)), soft * max(0, .75 - .25 * k)])); f = V[w, p][i]; place(o, p, np.dstack([np.nan_to_num(f), np.isfinite(f[..., 0])]))
            save(o)
        for _ in range(5): save(np.zeros((514, 432, 3)))
    subprocess.run(f'ffmpeg -y -loglevel error -framerate 16 -i {out}/%04d.png -vf "split[a][b];[a]palettegen=stats_mode=full[p];[b][p]paletteuse=dither=bayer:bayer_scale=4" {HERE}/build/popup.gif', shell=True, check=True)
    a, b, c, d = 0, 117, 202, 287; st = [1, 4, 8, 14, 52, 53, 100, b + 5, b + 11, b + 17, c + 3, c + 6, c + 12, c + 24, d + 2, d + 4, d + 7, d + 70]; z = [np.asarray(Image.open(f'{out}/{i:04d}.png')) for i in st]; cv2.imwrite(HERE + '/build/strip.png', cv2.resize(np.concatenate([np.concatenate(z[i:i + 6], 1) for i in (0, 6, 12)]), None, fx=.75, fy=.75, interpolation=cv2.INTER_AREA)[..., ::-1]); print(round(time.time() - t0), 's', os.path.getsize(HERE + '/build/popup.gif') // 1024, 'KB')
