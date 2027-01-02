"""film.py -> build/bloom.gif: blossoms open over hedge digits. The flowers are a sharp picture; the rectangles of the real encoder are the hedge over it, and the holes in it grow."""
import sys, os; sys.argv = ['bloom-film.py']; os.environ['FIRST'] = '0:-240'; import time, subprocess; from multiprocessing import get_context; from bloom import *; import rects; from PIL import Image, ImageDraw, ImageFont
rects.CH, rects.CW = BH, BW; rects.B = HERE + '/build/enc'; CALLS = int(os.environ.get('CALLS', 84)); ALL = [('1009', 'pink,yellow,white,violet', 8), ('1247', 'orange,rose,violet,yellow', 5), ('2358', 'red,white,yellow,blue', 5), ('1836', 'violet,orange,pink,white', 5)]; WAKES = ALL[:int(os.environ.get('WAKES', 4))]; JOBS = [(w, p) for w in range(len(WAKES)) for p in range(4)]
SHOW = 60
def draw(j): w, p = j; t, h, _ = WAKES[w]; d = Cover(t[p], p, h.split(',')[p]); return d.full, (np.array([d.frame(i) for i in range(SHOW)]) * 255).round().astype('uint8')
def paint(u, fr): # the picture beneath and the rectangles over it
    a = u.copy(); out = []
    for f in fr:
        for x, y, x2, y2, k in f: a[y:y2, x:x2] = u[y:y2, x:x2] if k is None else np.array(k) / 255
        out.append(a.copy())
    return out
if __name__ == '__main__':
    t0 = time.time()
    with get_context('spawn').Pool(6) as q: R = dict(zip(JOBS, q.map(draw, JOBS, 1)))
    print('drawn', round(time.time() - t0), 's', flush=True); clips = {}
    for (w, p), (f, o) in R.items(): clips[f'o{w}{p}'] = dict(plate=f.astype('float32'), pics=(v.astype('float32') / 255 for v in o), calls=CALLS, plan=[CALLS] * 99, ming=int(os.environ.get('MING', 20)), k=3)
    enc = rects.encode(clips); print('encoded', round(time.time() - t0), 's'); V = {}; n = lambda k: np.array([len(f) for f in enc[k]])
    for (w, p), (f, o) in R.items():
        v = V[w, p] = paint(f, enc[f'o{w}{p}']); E = [np.abs(a * 255 - c).mean() for a, c in zip(v, o)]
        if w == 0: print(WAKES[w][0][p], 'rectangles first', n(f'o{w}{p}')[0], 'later', n(f'o{w}{p}')[1:].mean().round(), '| error of 255', round(float(np.mean(E)), 1), 'hedge left at the end', round(float(np.abs(v[-1] - f).mean() * 255), 2))
    for w in range(len(WAKES)): a = sum(n(f'o{w}{p}') for p in range(4)); print(WAKES[w][0], 'first picture', a[0], 'then at most', a[1:].max(), '=', round(28 + .076 * a[1:].max()), 'of 62 ms, mean', a[1:].mean().round())
    F = ImageFont.truetype(HERE + '/../../assets/fonts/Montserrat-Bold.ttf', 42); K = Image.new('L', (1728, 2056)); ImageDraw.Draw(K).rounded_rectangle((0, 0, 1727, 2055), 360, 255); K = np.asarray(K.resize((432, 514), 3))[..., None] / 255.; out = HERE + '/build/frames'; subprocess.run(['rm', '-rf', out]); os.makedirs(out); N = 0
    def cut(hue): a = tinted(hue)[5].copy(); yy, xx = np.mgrid[:160, :160] - 80.; ang = np.abs(np.arctan2(xx, -yy)); a[..., 3] *= np.clip((.62 - ang) * 12, 0, 1) * np.clip((-yy - 12) / 4, 0, 1); return a
    def save(o): global N; Image.fromarray((o * K * 255).clip(0, 255).astype('uint8')).save(f'{out}/{N:04d}.png'); N += 1
    r = np.random.default_rng(3)
    for w, (t, hs, sec) in enumerate(WAKES):
        im = Image.fromarray((garden() * 255).clip(0, 255).astype('uint8')); ImageDraw.Draw(im).text((216, 495), 'SAT 02', font=F, fill=(250, 244, 232), anchor='ms'); W = np.asarray(im) / 255.; fall = [(r.uniform(30, 400), r.uniform(40, 380), 2.0 + j * .6 + r.uniform(0, .3), r.uniform(0, 6), cut(hs.split(',')[j % 4])) for j in range(5)]
        for i in range(sec * FPS):
            o = W.copy(); s = i / FPS
            for p in range(4): place(o, p, V[w, p][min(i, SHOW - 1)])
            for x, y, at, ph, sp in fall: # loose petals: small pictures that the code moves
                u = s - at
                if 0 < u < 5: A = cv2.getRotationMatrix2D((80, 50), 60 * np.sin(u * 2 + ph) + ph * 50, .30); A[:, 2] += (x + 16 * np.sin(u * 2.2 + ph) + 14 * u - 80, y + 58 * u - 50); q = cv2.warpAffine(sp, A, (432, 514), flags=cv2.INTER_AREA); a = q[..., 3:]; o = o * (1 - a) + q[..., :3] * a
            save(o)
        for _ in range(5): save(np.zeros((514, 432, 3)))
    subprocess.run(f'ffmpeg -y -loglevel error -framerate 16 -i {out}/%04d.png -vf "split[a][b];[a]palettegen=stats_mode=full[p];[b][p]paletteuse=dither=bayer:bayer_scale=4" {HERE}/build/bloom.gif', shell=True, check=True)
    st = [0, 14, 24, 34, 44, 100, 133 + 32, 133 + 70, 218 + 36, 303 + 40]; z = [np.asarray(Image.open(f'{out}/{i:04d}.png')) for i in st]; Image.fromarray(np.concatenate([np.concatenate(z[:5], 1), np.concatenate(z[5:], 1)])).save(HERE + '/build/strip.png'); print(round(time.time() - t0), 's', os.path.getsize(HERE + '/build/bloom.gif') // 1024, 'KB')
