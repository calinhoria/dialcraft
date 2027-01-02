"""The real streams (Pixabay 380877 and 380864, ShunyoNguyen) as small transparent pictures in the gorge: an effect test, not a face.
stream.py -> build/stream.gif (10:09), build/stream-times.png (three times side by side), build/stream-big.png (two pictures, twice the size), and the cost of it
Order from back to front: gorge, pool splash, side and middle streams, strands, lower digits, lower splashes, upper digits, upper splashes, drips and rings (canvas), date"""
import sys, os, io; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import numpy as np, subprocess; from PIL import Image, ImageDraw, ImageFont; from scipy.ndimage import gaussian_filter as G, gaussian_filter1d as G1, label, map_coordinates
from gorge import HH, WW, digits, gorge
FLOOR = 1848 # row of the film where the water lands
LOOP, SEAM = 48, 12
COL = np.array([.86, .96, 1.])
TALL, TOPS, CX, POOL = 172, (78, 276), (122, 310), 466

# ---- pictures from the films ----
def film(n, w, h, x, top, zoom, first, blur=2, loop=LOOP):
    """loop + SEAM pictures (h, w), 0..1. Film at 60 a second, two of its pictures per tick; blur: how many neighbours are laid over each other, which makes the falling drops into strands"""
    cw, ch = round(w / zoom), round(h / zoom); m = (loop + SEAM) * 2 + blur; b = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(first / 60), '-i', f'footage/{n}_large.mp4', '-vf', f'pad=iw+800:ih+800:400:400,crop={cw}:{ch}:{round(x - cw / 2) + 400}:{round(top) + 400},scale={w}:{h}:flags=area,format=gray', '-fps_mode', 'passthrough', '-frames:v', str(m), '-f', 'rawvideo', '-'], capture_output=True, check=True).stdout
    f = np.frombuffer(b, 'uint8').reshape(-1, h, w).astype(float) / 255; assert len(f) == m, len(f); return np.stack([f[i * 2:i * 2 + blur].max(0) for i in range(loop + SEAM)])
def smear(f, s, k): return np.maximum(f * .7, G1(f, s, 1) * k) # drops of neighbouring pictures grow together into threads of water
def tone(f, gain, power=.75): return np.clip((f - .012) * gain, 0, 1) ** power
def noise(h, w, s, seed): a = G(np.random.default_rng(seed).standard_normal((h, w)), s, mode='wrap'); return a / a.std()
def join(f, seed=1):
    """the end runs into the beginning; every patch of the picture changes over at its own moment, so that no moment shows both at once"""
    loop = len(f) - SEAM; h, w = f.shape[1:]; out = f[:loop].copy(); off = np.clip(noise(h, w, 7, seed), -1.6, 1.6) / 1.6
    for i in range(SEAM): u = np.clip(((i + 1) / (SEAM + 1) - .5 - .28 * off) / .4 + .5, 0, 1); out[i] = np.maximum(f[loop + i] * np.minimum(1, 2 - 2 * u), f[i] * np.minimum(1, 2 * u))
    return out
def steps(f): return np.round(f.clip(0, 1) * 15) / 15
def bend(f, curve, more):
    """every column moves down by curve, so that the flat floor of the film lies over the top of the stone"""
    n, h, w = f.shape; y, x = np.mgrid[:h + more, :w]; c = curve(np.arange(w) + .5 - w / 2); return np.stack([map_coordinates(a, [y - c, x], order=1, mode='constant') for a in f])
def splash(w, up, zoom, first, gain, curve, more, high, wide, stream, body=.55, seed=5):
    """spray around a landing point; up: rows above it. high, wide: where it has thinned out to a third. stream: half width of the water that comes from above, 0 = none"""
    f = film(380877, w, up + 3, 497, FLOOR - up / zoom, zoom, first, 2); d = np.arange(w) + .5 - w / 2; y = np.arange(up + 3)[:, None]; near = np.clip((y - (up - 9)) / 7, 0, 1) # 1 in the last rows, where the surface of the film shines
    still = np.median(f, 0); core = np.exp(-(d / (wide * .34)) ** 2); f = np.maximum(0, f - still * (1 - body * core))
    if stream: m = np.exp(-(d / stream) ** 4) * np.clip((up - 14 - y) / 20, 0, 1); f = f * (1 - m) + smear(f, 3, 1.9) * m
    f = tone(f, gain); f *= 1 - near * (1 - core ** .8)
    r = np.hypot(d / wide, np.minimum(0, y - up) / high) * (1 + .16 * noise(up + 3, w, 6, seed)); e = np.exp(-r ** 2.6)
    if stream: e = np.maximum(e, np.exp(-(d / stream) ** 4) * np.ones_like(y))
    edge = np.clip((w / 2 - np.abs(d)) / 14, 0, 1); f *= e * edge; f[:, -3:] *= np.array([.8, .45, .15])[None, :, None]; return steps(join(bend(f, curve, more), seed))
ROUND = lambda d: np.minimum(26, np.abs(d) ** 2.25 / 285) # the mean of the round tops: 3 at 20, 7 at 30, 14 at 40
FLAT = lambda d: np.maximum(0, np.abs(d) - 48) ** 1.6 / 12
def falling(n, w, h, x, top, zoom, first, gain, soft, blur=3, fade=0, s=3.5, k=2.2):
    f = tone(smear(film(n, w, h, x, top, zoom, first, blur), s, k), gain); d = np.abs(np.arange(w) + .5 - w / 2); f *= np.clip((w / 2 - d) / soft, 0, 1)
    if fade: f *= np.clip((h - np.arange(h)) / fade, 0, 1)[:, None]
    return steps(join(f))
def pictures():
    P = {}
    P['up round'] = splash(150, 88, .25, 60, 6.5, ROUND, 24, 40, 52, 15, seed=5); P['up flat'] = splash(150, 88, .25, 60, 6.5, FLAT, 6, 40, 52, 15, seed=5)
    P['low round'] = splash(116, 44, .20, 330, 5.5, ROUND, 22, 24, 40, 0, seed=8); P['low flat'] = splash(116, 44, .20, 330, 5.5, FLAT, 4, 24, 40, 0, seed=8)
    P['pool'] = splash(150, 72, .25, 130, 3.6, lambda d: 0 * d, 0, 26, 46, 15, body=.35, seed=11); P['pool'] *= np.clip(np.arange(75) / 36, 0, 1)[:, None]; P['pool'] = steps(P['pool'])
    P['middle'] = falling(380877, 54, 462, 528, 186, .283, 200, 2.3, 12, 2, 74)
    P['side'] = falling(380864, 30, 440, 522, 186, .283, 120, 3.4, 6, 3, 14)
    P['strand'] = falling(380864, 12, 190, 503, 196, .30, 420, 3.6, 3, 3, s=2.5, k=1.8)
    return P
def weight(c): # as PNGs with 16 steps of transparency
    s = 0
    for a in c: im = Image.fromarray((a * 15).round().astype('uint8')); im.putpalette([int(v * 255) for v in COL] * 16); b = io.BytesIO(); im.save(b, 'PNG', transparency=bytes(i * 17 for i in range(16)), bits=4, optimize=True); s += len(b.getvalue())
    return s / 1024

# ---- what belongs to a digit ----
def outline(z):
    """from the picture of a digit: landing point (x, y), whether the top is flat, and its undersides [(x, y)] outside closed holes"""
    al = z[..., 3] > .5; h, w = al.shape; first = np.where(al.any(0), al.argmax(0), 999); top = first.min(); hi = np.flatnonzero(first <= top + 3); x = int(round(hi.mean())); L, _ = label(np.pad(~al, 1, constant_values=True)); out = L == L[0, 0]; out = out[1:-1, 1:-1]
    return x, int(top), len(hi) > 70, [(c, y) for c in range(3, w - 3) for y in range(12, h) if al[y, c] and (y == h - 1 or out[y + 1, c])]
def place(t, D):
    """digits, landing points, strands and drips of a time"""
    Z, lands, drips, strands = [], [], [], []; r = np.random.default_rng(3); full = np.zeros((HH, WW), bool); own = []
    for i, ch in enumerate(t): z = D[int(ch)]; h, w = z.shape[:2]; x0, y0 = round(CX[i % 2] - w / 2), TOPS[i // 2]; Z.append((z, x0, y0)); full[y0:y0 + h, x0:x0 + w] |= z[..., 3] > .5; own.append(outline(z))
    def fall(x, y): s = np.flatnonzero(full[y + 3:POOL, x]); return (y + 3 + int(s[0]), True) if len(s) else (POOL, False)
    for i, ((z, x0, y0), (lx, ly, flat, under)) in enumerate(zip(Z, own)):
        X, Y = x0 + lx, y0 + ly; lands.append((X, Y, flat, i))
        pts = [(x0 + c, y0 + y) for c, y in under]; d = dict(pts); score = {}
        for x, y in pts:
            e, stone = fall(x, y)
            if e - y < 9 or not 26 < x < WW - 26: continue
            at = [b for a, b in pts if 0 < abs(a - x) <= 5 and abs(b - y) < 12]; score[x, y] = (sum(np.sign(y - b) for b in at) / max(1, len(at)), e - y) # water gathers at the lowest points
        # one strand: where the free fall is longest, a little inside the edge of the stone
        cand = [(min(150, e) + r.random() * 6, x, y) for (x, y), (_, e) in score.items() if e <= 165 and ((x - 4, y) in score or any(abs(a - (x - 4)) < 1 and abs(b - y) < 14 for a, b in score) or any(abs(a - (x + 4)) < 1 and abs(b - y) < 14 for a, b in score))]
        if cand: _, sx, sy = max(cand); strands.append((sx, sy, fall(sx, sy)[0], i * 13 + 4))
        else: sx = -99
        if i > 1: # the water of a lower splash comes off the stone above it
            a = np.flatnonzero(full[:Y - 2, X]); strands.append((X, int(a[-1]) if len(a) else 0, Y + 2, i * 9))
        keep = [(sx, 0)]
        for (x, y), (s, e) in sorted(score.items(), key=lambda q: -(q[1][0] + .6 * r.random() + .004 * min(100, q[1][1]))):
            if len(keep) > 3: break
            if all(abs(x - a) > 15 for a, _ in keep): keep.append((x, y)); e2, stone = fall(x, y); drips.append((x, y, e2, stone, len(drips) * 17 + int(r.integers(0, 8))))
    return Z, lands, strands, drips

# ---- drips and rings: rectangles of one colour ----
def ring(a, b, c): # a flat ellipse of five short glints, the near side brighter; a: half width
    h = max(1, round(a * .24)); q = max(2, a // 2); return [(-q + 1, h, 2 * q - 2, 1, b), (-a, h // 2, max(1, a - q), 1, b * .7), (q, h // 2, max(1, a - q), 1, b * .7)] + ([(-q + 2, -h, 2 * q - 4, 1, b * .5)] if a > 5 else [])
GLINT, DROP = np.array([.30, .46, .52]), np.array([.78, .90, .95])
def rects(drips, feet, k):
    R = []
    for x, y, e, stone, p in drips:
        u = (k + p) % LOOP; hang, fallt = 22, np.sqrt((e - y) / .62)
        if u < hang: # swells: a shine, then a bead, then a longer bead
            s = u / hang; R.append((x, y + 1, 2, 1 + (s > .45) + (s > .8), DROP * (.35 + .5 * s)))
            if s > .6: R.append((x - 1, y + 1, 4, 1, DROP * .45)) # the neck it hangs from
        elif u - hang < fallt: # longer as it gets faster
            v = u - hang + .5; at = y + 2 + .62 * v * v; n = min(13, 2 + int(1.05 * v)); R.append((x, max(y + 1, at - n), 1, n, DROP * .5)); R.append((x, at - 1, 2, 2 + n // 4, DROP)); R = R
        else:
            v = u - hang - fallt
            if stone and v < 4: R += [(x - 2 - int(v * 1.3), e - 3 - int(v), 1, 1, DROP * .7), (x + 3 + int(v * 1.5), e - 2 - int(v), 1, 1, DROP * .6)]
            elif not stone and v < 15: a = 3 + int(v * .95); R += [(x + dx, POOL + 4 + dy, w, h, GLINT * b) for dx, dy, w, h, b in ring(a, 1 - v / 16, 0)]
    for j in range(2): # slow rings in front of the middle stream: only the near side, below the spray
        v = (k + j * 24) % LOOP; a = 18 + int(v * .5); b = .8 * np.sin(np.pi * v / LOOP); q = a // 4; n = a - 2 * q - 2
        if b > .4: y = POOL + 2 + a // 9; R += [(216 - q, y, 2 * q, 1, GLINT * b)] + [(x, y - d, w, 1, GLINT * b * g) for x, w, d, g in ((216 - 2 * q - 2, q, 1, .9), (216 + q + 2, q, 1, .9), (216 - a - 2, n, 2, .75), (216 + 2 * q + 4, n, 2, .75))]
    for j, x in enumerate(feet): # the water moves where a strand reaches the pool
        v = (k * 2 + j * 9) % 16; a = 3 + v // 2; R += [(x + dx, POOL + 1 + dy, w, h, GLINT * c) for dx, dy, w, h, c in ring(a, 1.15 - v / 22, 0)[:3]]
    return [(int(round(x)), int(round(y)), int(w), int(h), c) for x, y, w, h, c in R if c[1] > .17]

# ---- the scene ----
def water(o, a, x, y, k=1., h=None):
    a = a if h is None else a[:h]; h, w = a.shape; y0, x0, y1, x1 = max(0, y), max(0, x), min(HH, y + h), min(WW, x + w); c = o[y0:y1, x0:x1]; m = a[y0 - y:y1 - y, x0 - x:x1 - x, None] * k; c[:] = c * (1 - m) + COL * m
def scene(t, D, P, frames, log=False):
    Z, lands, strands, drips = place(t, D); base = gorge() * .95; F = ImageFont.truetype('../../assets/fonts/Montserrat-Bold.ttf', 21); im = Image.new('L', (WW, HH)); ImageDraw.Draw(im).text((216, 497), 'FRI 01', 255, font=F, anchor='ms'); date = np.asarray(im)[..., None] / 255.
    top = np.zeros((HH, WW))
    for z, x, y in Z: top[y:y + z.shape[0], x:x + z.shape[1]] = np.maximum(top[y:y + z.shape[0], x:x + z.shape[1]], z[..., 3])
    sh = np.clip(1 - .8 * G(np.roll(top, (6, 5), (0, 1)), 6), 0, 1)[..., None]; base *= sh
    Y, X = np.mgrid[:HH, :WW]; e = np.hypot(np.maximum(0, 106 - np.minimum(X, 431 - X)), np.maximum(0, 106 - np.minimum(Y, 513 - Y))); screen = np.clip(106.5 - e, 0, 1)[..., None]; out, most = [], 0
    def stone(o, i): z, x, y = Z[i]; c = o[y:y + z.shape[0], x:x + z.shape[1]]; c[:] = c * (1 - z[..., 3:]) + z[..., :3] * .95
    def burst(o, i, k): x, y, flat, _ = lands[i]; n = ('low ' if i > 1 else 'up ') + ('flat' if flat else 'round'); a = P[n][(k + i * 11 + 5) % LOOP]; water(o, a, x - a.shape[1] // 2, y + 3 - (44 if i > 1 else 88), .85 if i > 1 else 1)
    for k in frames:
        o = base.copy(); water(o, P['pool'][(k + 7) % LOOP], 216 - 75, POOL - 72, .5); water(o, P['middle'][(k + 20) % LOOP], 216 - 27, 0, .5); water(o, P['side'][(k + 9) % LOOP], 30 - 15, POOL - 440, .5); water(o, P['side'][(k + 31) % LOOP], 402 - 15, POOL - 440, .5)
        for x, y, e, p in strands: water(o, P['strand'][(k + p) % LOOP], x - 6, y - 2, .85, min(190, e - y + 4))
        for i in (2, 3): stone(o, i)
        for i in (2, 3): burst(o, i, k)
        for i in (0, 1): stone(o, i)
        for i in (0, 1): burst(o, i, k)
        R = rects(drips, [s[0] for s in strands if s[2] >= POOL], k); most = max(most, len(R))
        for x, y, w, h, c in R: o[max(0, y):y + h, max(0, x):x + w] = c
        o = o * (1 - date) + np.array([.80, .76, .66]) * date; out.append((o * screen * 255).round().clip(0, 255).astype('uint8'))
    if log:
        pts = [P['pool'][0].size, P['middle'][0].size] + [P['side'][0].size] * 2 + [12 * min(190, e - y + 4) for x, y, e, p in strands] + [P[('low ' if i > 1 else 'up ') + ('flat' if f else 'round')][0].size for x, y, f, i in lands]
        print(t, 'pictures a tick', len(pts), 'points a tick', sum(pts), 'most rectangles', most, 'drips', len(drips), 'strands', [(s[0], s[1], s[2]) for s in strands])
    return out
def gif(frames, name):
    p = subprocess.Popen(f'ffmpeg -v error -y -f rawvideo -pix_fmt rgb24 -s 432x514 -r 50/3 -i - -vf split[a][b];[a]palettegen=255[p];[b][p]paletteuse=dither=none {name}'.split(), stdin=subprocess.PIPE); [p.stdin.write(f.tobytes()) for f in frames]; p.stdin.close(); assert p.wait() == 0
if __name__ == '__main__':
    D = digits(TALL, 150); P = pictures(); kb = {n: weight(c) for n, c in P.items()}; print('KB', {n: (round(v), c.shape[1:][::-1]) for (n, v), c in zip(kb.items(), P.values())}, 'in all', round(sum(kb.values())))
    out = scene('1009', D, P, range(LOOP), True); gif(out, 'build/stream.gif'); Image.fromarray(np.concatenate([out[6], out[30]], 1)).resize((1728, 1028), Image.NEAREST).save('build/stream-big.png')
    d = [np.abs(out[i].astype(int) - out[i - 1]).mean() for i in range(LOOP)]; print('change from picture to picture: mean %.2f, most %.2f, at the join %.2f' % (np.mean(d[1:]), max(d[1:]), d[0]))
    Image.fromarray(np.concatenate([out[20]] + [scene(t, D, P, [20], True)[0] for t in ('2346', '1558')], 1)).save('build/stream-times.png')
    if len(sys.argv) > 1: [scene(t, D, P, range(LOOP), True) for t in ('2346', '1558', '0000', '1111', '0717', '1444', '2359', '1838')]
