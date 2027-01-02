"""scene.py peek|climb|nap|walk: the cat in the room, 80 pictures, 16 a second, drawn as rectangles with the real encoder -> build/<name>.gif, build/<name>.png"""
import sys, os; HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [HERE + '/tools', HERE + '/../square-digits/tools']
import numpy as np, cv2, subprocess; from PIL import Image; from sheet import cut, between; 
name = sys.argv[1]; sys.argv[0] = f'cat-{name}.py'; import rects; rects.B = HERE + '/build/enc-' + name; rects.HERE = HERE + '/../square-digits'
N = 80; yy, xx = np.mgrid[:514, :432].astype('float32'); dx = np.maximum(106 - xx - .5, xx + .5 - 326).clip(0); dy = np.maximum(106 - yy - .5, yy + .5 - 408).clip(0); scr = (dx ** 2 + dy ** 2 <= 106 ** 2)
room = np.asarray(Image.open(HERE + '/sheets/room.png').convert('RGB').resize((432, 514), 1)) / 255. * scr[..., None]
def put(f, s, ax, ay, x, y, deg=0): # picture f, its point (ax, ay) at (x, y) of the screen
    M = cv2.getRotationMatrix2D((0, 0), deg, s); M[:, 2] = np.array([x, y]) - M[:, :2] @ np.array([ax, ay]); k = max(1e-3, .32 / s); g = cv2.GaussianBlur(f, (0, 0), k); return cv2.warpAffine(g, M, (432, 514), flags=cv2.INTER_LINEAR)
def at(F, t): i = int(np.floor(t)); return between(F[i % len(F)], F[(i + 1) % len(F)], t - i)
def over(q, light=1., shade=None):
    u = room * (1 - (shade if shade is not None else 0 * xx))[..., None]; return (u * (1 - q[..., 3:]) + q[..., :3] * (light[..., None] if np.ndim(light) else light)).clip(0, 1) * scr[..., None]
def hole(x, y, w, h, more): # opening of a digit, and the edge below it for the paws
    c = (((xx - x - w / 2) / (w / 2 + 1)) ** 2 + ((yy - y - h / 2 - 4) / (h / 2 + 7)) ** 2); m = np.clip((1.04 - c) * 12, 0, 1); return np.maximum(m, ((yy > y + h * .8) & (yy < y + h + more) & (xx > x + 1) & (xx < x + w - 1)) * 1.)
def foot(f): y, x = np.nonzero(f[..., 3] > .5); b = y.max(); z = x[y > b - 14]; return (z.min() + z.max()) / 2, b
def fur(q): # calmer pattern; the tint of the fur from its surroundings, so single pixels are not green or violet
    q = cv2.GaussianBlur(q, (0, 0), .55); a = q[..., 3]; L = q[..., :3] @ np.array([.3, .59, .11], 'float32'); d = q[..., :3] - L[..., None]; w = cv2.GaussianBlur(a, (0, 0), 5) + 1e-4; m = cv2.GaussianBlur(d * 1., (0, 0), 5) / w[..., None] * a[..., None]
    k = np.clip((np.abs(d).max(-1) - .10) / .08, 0, 1)[..., None]; return np.dstack([(L[..., None] + m * (1 - k) + d * k).clip(0, 1), a]).astype('float32')
def steps(p, m): # the 16 steps a colour has on the watch: for the cat the one of 8 neighbours that keeps the tint best
    lo = np.floor(p * 15); C = np.stack([(lo + np.array(o)).clip(0, 15) / 15 for o in np.ndindex(2, 2, 2)]); e = C - p; L = e @ np.array([.3, .59, .11]); c = L ** 2 + 2.5 * ((e[..., 0] - e[..., 1]) ** 2 + (e[..., 1] - e[..., 2]) ** 2); b = np.take_along_axis(C, c.argmin(0)[None, ..., None], 0)[0]; return np.where(m[..., None], b, p)
pics = []
if name == 'peek':
    F = cut('peek', 6, 5); A = [foot(f) for f in F]; n = np.arange(N); T = np.interp(n, [0, 11, 17, 27, 31, 36, 42, 46, 48, 51, 54, 56, 61, 79], [6, 6, 7, 11, 12, 15, 17, 17, 18, 21, 23, 24, 25, 25]); ease = lambda v: v * v * (3 - 2 * v)
    down = 46 * (1 - ease(np.clip(n / 11, 0, 1))) + 66 * ease(np.clip((n - 67) / 9, 0, 1)); m = hole(266, 85, 57, 87, 3) * (yy < 171); light = np.clip(.62 + (yy - 100) / 120, .6, 1)
    for t, d in zip(T, down): j = int(t); q = between(*[put(F[k], .35, *A[k], 294.5, 170 + d) for k in (j, j + 1)], t - j) * m[..., None]; pics.append(over(q, light))
if name == 'nap':
    F = cut('nap', 6, 4); T = np.interp(np.arange(N), [0, 18, 40, 44, 56, 60, 66, 72, 79], [0, 5, 11, 12, 17, 18, 20, 20, 23]); m = hole(96, 304, 57, 95, 3); light = np.clip(.7 + (yy - 330) / 200, .7, 1)
    for t in T: pics.append(over(put(at(F, t), .43, 40, 241, 97, 399) * m[..., None], light))
if name == 'climb':
    F = cut('climb', 8, 3); sm = lambda a: np.array([np.dot(np.take(a, range(i - 1, i + 2), mode='wrap'), [.25, .5, .25]) for i in range(24)], float)
    front = np.array([167, 149, 144, 124, 111, 103, 88, 79, 71, 65, 63, 59, 61, 69, 81, 92, 102, 117, 127, 139, 148, 152, 157, 162.]); hind = np.array([237, 233, 228, 226, 229, 236, 242, 245, 244, 218, 205, 198, 191, 190, 188, 194, 199, 201, 206, 208, 217, 219, 224, 228.])
    S = .56; E = np.interp(np.arange(600), [250, 260, 280, 300, 320, 340, 360, 380, 400, 420, 440, 600], [326, 340, 361, 372, 378, 381, 381, 379, 373, 368, 366, 366]); E = np.convolve(np.pad(E, 12, 'edge'), np.ones(25) / 25, 'valid')
    fv = lambda a, t: np.interp(t % 24, np.arange(25), np.r_[a, a[0]]); y = 548.; t = 0.; P = []; speed = lambda i: 1.5
    while len(P) < N: # a gripping paw stays where it is: first the hind one, then the front one
        P.append((t, y)); f = y - S * (240 - fv(front, t)); n = np.floor(len(P) * 1.5 + 1.5) if f > 300 or 1 < t % 24 < 22.5 else t
        if n == t: P += [(t, y)] * (N - len(P)); break
        for u in np.arange(t, n - .01, .25): a = hind if (u % 24) < 8 else front; d = fv(a, u + .25) - fv(a, u); y -= S * (d if abs(d) < 12 else 0)
        t = n
    print('climbs', round(P[0][1] - P[-1][1]), 'px, arrives after', round(next((i for i, p in enumerate(P) if p == P[-1]), N) / 16, 1), 's')
    for i, (t, y) in enumerate(P):
        r = i / 16; f = y - S * (240 - fv(front, t)); h = y; c = np.interp([f, (f + h) / 2, h], np.arange(600), E); tilt = float(np.clip(np.degrees(np.arctan2(c[2] - c[0], h - f)), -4, 24)); g = at(F, t)
        if i and P[i] == P[i - 1]: # it holds on: the tail goes on swinging, the body breathes
            Y, X = np.mgrid[:g.shape[0], :g.shape[1]].astype('float32'); k = np.clip((Y - 235) / 90, 0, 1) ** 1.6; g = cv2.remap(g, (X - k * 13 * np.sin((r - P.index(P[-1]) / 16) * 3.3)).astype("float32"), Y, cv2.INTER_LINEAR)
        sh = put(g, S, 80, 240, c[2] - 5, y + 5, tilt)[..., 3]; sh = cv2.GaussianBlur(sh, (0, 0), 3) * 0; pics.append(over(put(g, S, 80, 240, c[2] + 1, y, tilt), .97, sh))
if name == 'walk': # the real cat of footage/tabby-walk.mp4, every second of its 24 pictures a second; it goes as fast as its standing paws move back
    from video import cat; F, step = cat(HERE + '/footage/tabby-walk.mp4', 6.8); S = .46; go = np.r_[0, np.cumsum(step)] * S * .96; X0 = 322; print('walks', round(go[2 * N - 2]), 'px')
    for i in range(N):
        x = X0 - go[2 * i]; q = put(F[2 * i], S, 88, 231, x, 497); s = np.clip(1 - ((xx - x - 52) / 62) ** 2 - ((yy - 497) / 7) ** 2, 0, 1) * .5; pics.append(over(q, 1.1, s))
if name == 'cross': # footage/seedance-walk.mp4, fixed camera: in from the right, stop, look, out on the left; the cat smaller than the video allows, so steps repeat at both ends
    from cross import load, place; F = load(HERE + '/footage/seedance-walk.mp4'); p = place(F); S = .72
    def near(a, b): q = cv2.warpAffine(F[b], np.float32([[1, 0, p[a] - p[b]], [0, 1, 0]]), (427, 240)); return float(np.abs(F[a][90:] - q[90:]).sum() / F[a][90:, :, 3].sum() / 3)
    best = lambda lo, hi, n: min((near(a, b) + near(a + 2, min(b + 2, len(F) - 1)) * .5 + near(a - 2, b - 2) * .5, a, b) for a in range(lo, hi) for b in range(a + n, min(hi, a + 38)) if (b - a) % 2 == 0); q1, a1, b1 = best(50, 78, 14); q2, a2, b2 = best(166, 203, 24); print('steps repeat', a1, b1, round(q1 / 2, 3), 'and', a2, b2, round(q2 / 2, 3), 'longer', [round(v, 2) if v < 1 else v for v in best(166, 203, 26)])
    seq = []; off = 0. # (frame, how far the picture is moved, frame to mix in, its move, how much)
    def run(a, b): seq.extend([i, off, None, 0, 0] for i in range(a, b, 2))
    def back(a, b): # from frame b on to frame a, the body goes on where it is
        global off; new = off + p[b] - p[a]
        off = new
    IN = 2; off = -IN * (p[b1] - p[a1]); start = off
    for k in range(IN): run(a1, b1); back(a1, b1)
    off = round(off, 6); run(a1, 166 + (a1 % 2)); e = a2 + (a2 - a1) % 2; run(166 + (a1 % 2), e); D = p[b2] - p[a2]; run(e, b2)
    X = lambda t: 106 + S * t; right = lambda: X(seq[-1][1] + np.nonzero((F[seq[-1][0]][..., 3] > .5).any(0))[0].max())
    while right() > 4 and len(seq) < 200: back(a2, b2); run(a2, b2)
    while right() < -6: seq.pop()
    N = len(seq); print('pictures', N, '=', round(N / 16, 1), 's; looks at you from', round(next(i for i, q in enumerate(seq) if q[0] >= 108) / 16, 1), 's')
    for i, o, j, o2, w in seq:
        q = put(F[i], S, 0, 221, X(o), 497)
        if j is not None and w: q = between(q, put(F[j], S, 0, 221, X(o2), 497), w)
        c = np.nonzero((F[i][..., 3] > .5).any(0))[0]; c = X(o + (c.min() + min(c.max(), c.min() + 200)) / 2); s = np.clip(1 - ((xx - c) / 68) ** 2 - ((yy - 497) / 7) ** 2, 0, 1) * .5; pics.append(steps(over(fur(q), 1.1, s), q[..., 3] > .5))
pics = np.stack(pics); mv = (np.abs(pics - room).max(-1) > .02).any(0); Y, X = np.nonzero(mv); x0, x1, y0, y1 = X.min(), X.max() + 1, Y.min(), Y.max() + 1; turn = y1 - y0 > 240; print(name, 'box', x0, y0, x1, y1)
T = (lambda p: p[y0:y1, x0:x1].transpose(1, 0, 2)) if turn else (lambda p: p[y0:y1, x0:x1]); u = T(room); rects.CH, rects.CW = u.shape[:2]; assert rects.CH <= 240 and rects.CW <= 432
enc = rects.encode({name: dict(plate=u, pics=[T(p) for p in pics], calls=int(os.environ.get('CALLS', 320)), ming=20)})[name]; s = np.rint(room * 255); plate = s.copy(); out = []; n = [len(r) for r in enc]
for r in enc:
    for a, b, c, d, col in r:
        if turn: a, b, c, d = b, a, d, c
        k = np.s_[y0 + b:y0 + d, x0 + a:x0 + c]; s[k] = plate[k] if col is None else col
    out.append(s.astype('uint8').copy())
print('rectangles first', n[0], 'later mean', round(np.mean(n[1:])), 'most', max(n[1:]), '; slowest', round(28 + .076 * max(n[1:])), 'of 62 ms; error', round(float(np.mean([np.abs(o / 255. - p)[mv].mean() for o, p in zip(out, pics)])) * 100, 2), '%')
raw = np.stack(out + [out[-1]] * 6); g = subprocess.Popen(f'ffmpeg -v error -y -f rawvideo -pix_fmt rgb24 -s 432x514 -r 16 -i - -vf split[a][b];[a]palettegen=255:stats_mode=full[p];[b][p]paletteuse=dither=none:diff_mode=rectangle {HERE}/build/{name}.gif'.split(), stdin=subprocess.PIPE); g.communicate(raw.tobytes())
p = [0, 4, 9, 14, 20, 27, 35, 43, 50, 58, 66, 76] if N == 80 else [round(i * (N - 1) / 14) for i in range(15)]; c = [max(0, min(x0, 432 - 180)), max(0, y0 - 10), 0, 0]; c = (0, 400, 432, 514) if name in ('walk', 'cross') else (230, 60, 400, 200) if name == 'peek' else (40, 285, 210, 425) if name == 'nap' else (270, 220, 432, 514)
Z = [Image.fromarray(out[i]).crop(c) for i in p]; w, h = Z[0].size; k = 2 if w < 300 else 1; q = 6 if w < 300 else 3; o = Image.new('RGB', (q * (w * k + 4), (len(p) // q) * (h * k + 4)))
for i, z in enumerate(Z): o.paste(z.resize((w * k, h * k), 0), (i % q * (w * k + 4), i // q * (h * k + 4)))
o.save(f'{HERE}/build/{name}.png')
