"""film.py -> build/donuts.gif: the finished donuts are sharp pictures; the rectangles of the real encoder are the bare dough over them, the thick lip of the running glaze and plain glaze where a sprinkle will land."""
import sys, os; sys.argv = ['donuts-film.py']; os.environ['FIRST'] = '0:-200'; import time, subprocess; from multiprocessing import get_context; from donuts import *; import rects; from PIL import Image, ImageDraw, ImageFont
rects.CH, rects.CW = BH, BW; rects.B = HERE + '/build/enc'; CALLS = int(os.environ.get('CALLS', 88)); ALL = [('1009', 'strawberry,mint,lemon,lilac', 8), ('1247', 'blue,vanilla,strawberry,chocolate', 5), ('2358', 'lemon,cherry,mint,lilac', 5), ('1836', 'chocolate,lilac,blue,strawberry', 5)]; WAKES = ALL[:int(os.environ.get('WAKES', 4))]; JOBS = [(w, p) for w in range(len(WAKES)) for p in range(4)]; HOLE = np.array([1, 0, 1], 'float32')
def draw(j): w, p = j; t, h, _ = WAKES[w]; d = Donut(t[p], p, h.split(',')[p]); f = [d.frame(i) for i in range(SHOW)]; return d.full, [s[:5] for s in d.spr], np.array([np.where(np.isnan(v), HOLE, np.nan_to_num(v)) for v in f], 'float32')
if __name__ == '__main__':
    t0 = time.time()
    with get_context('spawn').Pool(6) as q: R = dict(zip(JOBS, q.map(draw, JOBS, 1)))
    print('drawn', round(time.time() - t0), 's', flush=True); plate = np.broadcast_to(HOLE, (BH, BW, 3)).copy()
    enc = rects.encode({f'{w}{p}': dict(plate=plate, pics=v[2], calls=CALLS, plan=[CALLS] * 99, ming=20, k=3) for (w, p), v in R.items()}); print('encoded', round(time.time() - t0), 's'); V = {}; n = lambda k: np.array([len(f) for f in enc[k]])
    for (w, p), (full, _, want) in R.items():
        a = np.full((BH, BW, 3), np.nan, 'float32'); out = []; E = []
        for i, f in enumerate(enc[f'{w}{p}']):
            for x, y, x2, y2, k in f: a[y:y2, x:x2] = np.nan if k is None else np.array(k) / 255
            out.append(over(type('o', (), dict(full=full)), a)); E.append((np.isnan(a[..., 0]) != (want[i] == HOLE).all(-1)).mean())
        V[w, p] = out
        if w == 0: print(WAKES[w][0][p], 'rectangles first', n(f'{w}{p}')[0], 'later', n(f'{w}{p}')[1:].mean().round(), '| points open too early or late', round(100 * float(np.mean(E)), 2), '%, covered at the end', int(np.isfinite(a[..., 0]).sum()))
    for w in range(len(WAKES)): a = sum(n(f'{w}{p}') for p in range(4)); print(WAKES[w][0], 'first picture', a[0], 'then at most', a[1:].max(), '=', round(28 + .076 * a[1:].max()), 'of 62 ms, mean', a[1:].mean().round())
    F = ImageFont.truetype(HERE + '/../../assets/fonts/Montserrat-Bold.ttf', 42); K = Image.new('L', (1728, 2056)); ImageDraw.Draw(K).rounded_rectangle((0, 0, 1727, 2055), 360, 255); K = np.asarray(K.resize((432, 514), 3))[..., None] / 255.; out = HERE + '/build/frames'; subprocess.run(['rm', '-rf', out]); os.makedirs(out); N = 0; most = 0
    def save(o): global N; Image.fromarray((o * K * 255).clip(0, 255).astype('uint8')).save(f'{out}/{N:04d}.png'); N += 1
    im = Image.fromarray((wall() * 255).clip(0, 255).astype('uint8')); ImageDraw.Draw(im).text((216, 495), 'SAT 02', font=F, fill=(244, 214, 170), anchor='ms'); W = np.asarray(im) / 255.
    for w, (t, hs, sec) in enumerate(WAKES):
        for i in range(sec * FPS):
            o = W.copy(); air = 0
            for p in range(4): place(o, p, V[w, p][min(i, SHOW - 1)])
            for p in range(4): # sprinkles in the air: small pictures that the code moves
                for x, y, c, k, at in R[w, p][1]:
                    u = (i / FPS - at) / .34 + 1
                    if 0 <= u < 1: a, _ = candy(c, k); X, Y = int(AX[p] + x - 12), int(AY[p] + y - 12 - 74 * (1 - u * u)); b = a[max(0, -Y):]; z = np.s_[max(0, Y):max(0, Y) + len(b), X:X + 24]; o[z] = o[z] * (1 - b[..., 3:]) + b[..., :3] * b[..., 3:]; air += 1
            most = max(most, air); save(o)
        for _ in range(5): save(np.zeros((514, 432, 3)))
    subprocess.run(f'ffmpeg -y -loglevel error -framerate 16 -i {out}/%04d.png -vf "split[a][b];[a]palettegen=stats_mode=full[p];[b][p]paletteuse=dither=bayer:bayer_scale=4" {HERE}/build/donuts.gif', shell=True, check=True)
    st = [0, 10, 20, 30, 42, 110] + ([133 + 24, 133 + 78, 218 + 30, 303 + 36] if len(WAKES) > 3 else [50, 58, 66, 74]); z = [np.asarray(Image.open(f'{out}/{i:04d}.png')) for i in st]; Image.fromarray(np.concatenate([np.concatenate(z[:5], 1), np.concatenate(z[5:], 1)])).save(HERE + '/build/strip.png'); print('sprinkles in the air at most', most, ';', round(time.time() - t0), 's', os.path.getsize(HERE + '/build/donuts.gif') // 1024, 'KB')
