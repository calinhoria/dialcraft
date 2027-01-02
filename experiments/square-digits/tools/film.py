"""film(name, render, plate, back, glances): every glance = time + 80 pictures of each digit, as rectangles with the real encoder, 16 a second -> build/name.gif, build/name.png
render(digit, rng, place) -> (pictures (n, CH, CW, 3) 0..1, plate)"""
import numpy as np, os, subprocess, sys, multiprocessing as mp; from PIL import Image; from digits import CH, CW; import rects
AT = [(32, 26), (216, 26), (32, 248), (216, 248)]; N = 80; LOOP = 42; OM = 2 * np.pi / (LOOP / 16)
SHOW = lambda name: N + (LOOP if os.environ.get('FACE') else 0)
def back(i): # how much of the picture one loop earlier is mixed in: the end of the loop runs into its beginning
    return float(np.clip((i - (N + LOOP - 12)) / 12, 0, 1))
def lum(a): a = np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4); return a @ np.array([.2126, .7152, .0722])
JOB = None
def job(a): return JOB(a[0], np.random.default_rng(a[1]), a[2], a[3])
def film(name, render, back, times, calls=82, shape=None, k=3, seed=1):
    back = list(back) if isinstance(back, (list, tuple)) else [back] * len(times); yy, xx = np.mgrid[:514, :432]; dx = np.maximum(106 - xx - .5, xx + .5 - 326).clip(0); dy = np.maximum(106 - yy - .5, yy + .5 - 408).clip(0); scr = (dx ** 2 + dy ** 2 <= 106 ** 2)
    step = lambda c: np.rint(c.clip(0, 1) * 255) / 255; BG = [step(np.asarray(b, float) * scr[..., None]) for b in back]; clips = {}; global JOB; JOB = render
    with mp.get_context('fork').Pool(4) as pool: done = iter(pool.map(job, [(c, seed * 1000 + g * 10 + p, p, g) for g, t in enumerate(times) for p, c in enumerate(t)], 1))
    for g, t in enumerate(times):
        bg = BG[g]
        for p, c in enumerate(t):
            pics, a = next(done) # pics: picture with its own cover (n, CH, CW, 4)
            x, y = AT[p]; u = bg[y:y + CH, x:x + CW]; mix = lambda q: u * (1 - q[..., 3:]) + q[..., :3] * q[..., 3:]; plate = mix(a); clips[f'{g}{p}'] = dict(plate=plate, pics=[np.where((q[..., 3:] < .02), plate if 0 else u, mix(q)) for q in pics], calls=calls, ming=60, k=k)
    enc = rects.encode(clips); count = []; out = []; vals = []
    for g, t in enumerate(times):
        bg = BG[g]; s = (bg * 255).copy()
        for p in range(4): x, y = AT[p]; s[y:y + CH, x:x + CW] = clips[f'{g}{p}']['plate'] * 255
        for i in range(N):
            for p in range(4):
                x, y = AT[p]; r = enc[f'{g}{p}'][i]; count.append(len(r)); u = clips[f'{g}{p}']['plate'] * 255
                for x1, y1, x2, y2, col in r: s[y + y1:y + y2, x + x1:x + x2] = u[y1:y2, x1:x2] if col is None else col
            out.append(s.astype('uint8'))
            if i in (0, 8, 40, 79) and shape:
                m = np.zeros((514, 432), bool)
                for p in range(4): x, y = AT[p]; m[y:y + CH, x:x + CW] |= shape(t[p]) > .9
                near = np.zeros_like(m); near[20:480, 26:406] = 1; L = lum(s / 255); L2 = lum(bg); vals.append(((L[m].mean() + .05) / (L2[near].mean() + .05), (np.percentile(L[m], 10) + .05) / (L2[near].mean() + .05)))
        out += [np.zeros((514, 432, 3), 'uint8')] * 5
    print(name, 'rectangles a digit: mean', round(np.mean(count), 1), 'most', max(count), '| contrast digit:background / darkest tenth, at 0, 0.5, 2.5, 5 s:', ' '.join(f'{a:.1f}/{b:.1f}' for a, b in vals))
    raw = np.stack(out); f = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '432x514', '-r', '16.667', '-i', '-', '-vf', 'split[a][b];[a]palettegen=255:stats_mode=full[p];[b][p]paletteuse=dither=none:diff_mode=rectangle', f'build/{name}.gif'], stdin=subprocess.PIPE); f.communicate(raw.tobytes())
    pick = [0, 4, 12, 24, 40, 79]; rows = [np.concatenate([out[g * (N + 5) + i] for i in pick], 1) for g in range(len(times))]; Image.fromarray(np.concatenate(rows)).resize((432 * 6 * 2 // 3, 514 * len(times) * 2 // 3), 1).save(f'build/{name}.png')
