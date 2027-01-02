"""Mirror digits: every digit is a disco ball in its own shape. A mirror is one rectangle on the canvas that changes its colour; the dark joints, the bevel of the mirrors and the edge of the digits are a still, see-through picture on top, so everything stays sharp. Lights circle around; a mirror flashes when it throws one of them at the eye. Little stars are small pictures that are moved.
mirrors.py [glances] -> build/mirrors.gif, build/mirrors.png"""
import sys, os, subprocess, numpy as np, cv2; HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); ARG = sys.argv[1:]; sys.argv = ['mirrors.py']; sys.path.insert(0, HERE + '/../sun-smoke/tools')
from screen import GLASS, PLACE, xx, yy, shape; from PIL import Image
e = lambda u: (lambda q: q * q * (3 - 2 * q))(np.clip(u, 0, 1)); blur = lambda a, s: cv2.GaussianBlur(a.astype('float32'), (0, 0), float(s)); PITCH = 10.; LIMIT = 328; M = 104
SETS = [[(1, .12, .62), (.05, .78, 1), (1, .70, .12), (.58, .22, 1)], [(.10, .45, 1), (.15, .95, 1), (.55, .75, 1), (.35, .25, 1)], [(1, .42, .06), (1, .16, .40), (1, .78, .20), (1, .30, .75)]] # party, ice, sunset
def lay(time): # the mirrors: rectangle, direction, place; and the picture that lies on top
    r = np.random.default_rng(11); T = []; cover = np.ones((514, 432), 'float32'); joint = np.zeros((514, 432), 'float32'); light = np.zeros_like(joint)
    for p, c in enumerate(time):
        x, y = PLACE[p]; s = shape(c); m = np.zeros((514, 432), 'float32'); w = min(s.shape[1], 432 - x); m[y:y + s.shape[0], x:x + w] = s[:, :w]; u = np.zeros_like(m)
        for _ in range(900): u[1:-1, 1:-1] = (u[:-2, 1:-1] + u[2:, 1:-1] + u[1:-1, :-2] + u[1:-1, 2:]) * .25 * (m[1:-1, 1:-1] > .5) + .25 * (m[1:-1, 1:-1] > .5)
        h = blur(np.sqrt(u * 2.2), 2); gy, gx = np.gradient(h); nz = 1 / np.sqrt(gx ** 2 + gy ** 2 + 1); nx, ny = -gx * nz, -gy * nz; U, V = (xx + 6 * nx) / PITCH, (yy + 6 * ny) / PITCH; iu, iv = np.floor(U).astype(int), np.floor(V).astype(int); wide = cv2.dilate(m, np.ones((3, 3))) > .5
        fu, fv = U - iu, V - iv; edge = np.minimum(np.minimum(fu, 1 - fu), np.minimum(fv, 1 - fv)) * PITCH; joint = np.where(m > .02, np.clip(1.35 - edge, 0, 1), joint); light = np.where(m > .02, np.clip(.30 - np.minimum(fu, fv), 0, .2) - np.clip(.30 - np.minimum(1 - fu, 1 - fv), 0, .2), light); cover = np.minimum(cover, 1 - m)
        for k in np.unique((iv * 1000 + iu)[wide]):
            q = (iv * 1000 + iu == k) & wide; yy_, xx_ = np.nonzero(q)
            if len(xx_) < 6: continue
            T.append((int(np.percentile(xx_, 3)), int(np.percentile(yy_, 3)), int(np.percentile(xx_, 97)) + 1, int(np.percentile(yy_, 97)) + 1, nx[q].mean(), ny[q].mean(), xx_.mean(), yy_.mean(), p))
    T = np.array(T); return T, cover, joint, light
def wall(c): # a nearly black wall with a few dim spots
    a = np.zeros((514, 432, 3), 'float32') + np.array([.012, .010, .022]); q = np.random.default_rng(4)
    for k in range(9): d = np.hypot((xx - q.uniform(0, 432)) * 1.0, (yy - q.uniform(0, 514)) * 1.25); a += .11 * np.exp(-(d / q.uniform(13, 24)) ** 4)[..., None] * np.array(c[k % 4])
    return a
def star(k): # a small star, k: how big
    n = 21; y, x = np.mgrid[-n:n + 1, -n:n + 1].astype('float32'); s = np.exp(-np.abs(x) / (1.0 + k * 1.0) - np.abs(y) / (7 * k + .1)) + np.exp(-np.abs(y) / (1.0 + k * 1.0) - np.abs(x) / (7 * k + .1)); return np.clip(s, 0, 1) * (np.hypot(x, y) < n)
def glance(time, seed, cols):
    T, cover, joint, light = lay(time); r = np.random.default_rng(seed); n = len(T); cols = np.array(cols); jx, jy = r.normal(0, .13, n), r.normal(0, .13, n); own = r.uniform(-.13, .13, n); px, py = (T[:, 6] - 216) / 216, (T[:, 7] - 250) / 257; nx, ny = T[:, 4] * .62 + px * .42 + jx, T[:, 5] * .62 + py * .42 + jy; l = np.maximum(1, np.hypot(nx, ny) / .97); nx, ny = nx / l, ny / l; nz = np.sqrt(1 - nx ** 2 - ny ** 2); R = np.stack([2 * nz * nx, 2 * nz * ny, 2 * nz ** 2 - 1], 1)
    lamps = [(k * 2 * np.pi / 7 + r.uniform(-.2, .2), r.uniform(-.75, .6), cols[k % 4], r.uniform(.75, 1.25)) for k in range(7)]; back = wall(cols); B = np.zeros((514, 432, 3), 'float32'); last = np.zeros((n, 3), int) - 99; out = []; count = []; delay = .05 + .95 * (T[:, 6] * .55 + T[:, 7] * .85) / 640; dim = np.stack([.25 + .35 * own] * 3, 1) * np.array([.9, .95, 1.15])
    silver = np.clip(.68 - .20 * R[:, 1] + .10 * R[:, 0] + own * 1.2, .42, .95)[:, None] * np.array([.92, .96, 1.06])
    for i in range(M):
        t = i / 16; th = .75 * t + 1.9 * (1 - np.exp(-1.6 * t)); c = silver.copy(); flash = np.zeros(n)
        for ph, h, k, sp in lamps: a = ph + th * (1 if sp > 1 else .8); q = np.sqrt(1 - h * h); d = R @ np.array([np.sin(a) * q, h, np.cos(a) * q]); g = np.exp(7 * (d - 1))[:, None]; c = c * (1 - .78 * g) + k * g * 1.08; flash += np.exp(90 * (d - 1))
        c = c + np.clip(flash, 0, 1)[:, None] * 1.1; on = e((t - delay) / .22)[:, None]; front = np.exp(-((t - delay - .16) / .09) ** 2)[:, None] * (.55 + 2 * np.abs(own))[:, None]; c = dim * (1 - on) + c * on + front * (.35 + .65 * cols[(T[:, 8].astype(int) + 1) % 4]) * 1.3; C = np.rint(np.clip(c, 0, 1) * 15).astype(int)
        d = np.abs(C - last).sum(1); o = np.argsort(-d)[:LIMIT if i else n]; o = o[d[o] > 1]; count.append(len(o))
        for j in o: x0, y0, x1, y1 = T[j, :4].astype(int); B[y0:y1, x0:x1] = C[j] / 15; last[j] = C[j]
        a = B * (1 - .76 * joint[..., None]); a = np.where(light[..., None] > 0, a + (1 - a) * light[..., None] * .9, a * (1 + light[..., None] * 1.7)); a = a * (1 - cover[..., None]) + back * cover[..., None]
        if i == 0: age = np.zeros(6) + 9; at = [(0, 0)] * 6
        for k in range(6): # stars on the brightest flashes
            age[k] += 1 / 16
            if age[k] > .45 and r.random() < .30 and t > .15:
                j = np.argmax((flash * on[:, 0] + front[:, 0] * .8) * r.uniform(.3, 1, n) * np.array([min([1] + [np.hypot(T[j, 6] - q[0], T[j, 7] - q[1]) / 190 for q in at]) for j in range(n)])); at[k] = (int(T[j, 6]), int(T[j, 7])); age[k] = 0
            if age[k] < .42 and at[k][0]:
                s = star(np.sin(np.pi * (age[k] + .03) / .45))[..., None]; X, Y = at[k]; x0, y0 = max(0, X - 21), max(0, Y - 21); x1, y1 = min(432, X + 22), min(514, Y + 22); s = s[y0 - Y + 21:y1 - Y + 21, x0 - X + 21:x1 - X + 21]; a[y0:y1, x0:x1] = a[y0:y1, x0:x1] * (1 - s) + s
        out.append((np.clip(a, 0, 1) * GLASS[..., None] * 255).astype('uint8'))
    lum = lambda s: (lambda v: np.where(v <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4) @ np.array([.2126, .7152, .0722]))(s / 255.); ins, bg = cover < .05, (cover > .95) & GLASS; L = [(lum(out[i])[ins].mean() + .05) / (lum(out[i])[bg].mean() + .05) for i in (0, 16, 32, 80)]; print(time, n, 'mirrors; rectangles first', count[0], 'later mean', round(np.mean(count[1:])), 'most', max(count[1:]), '=', round(28 + .076 * max(count[1:])), 'of 62 ms; contrast at 0, 1, 2, 5 s', ' '.join(f'{v:.1f}' for v in L)); return out
if __name__ == '__main__':
    G = [glance(t, 5 + k, SETS[k]) for k, t in enumerate(['1009', '0836', '2147'][:int(ARG[0]) if ARG else 3])]; fr = sum((g + [np.zeros_like(g[0])] * 5 for g in G), [])
    f = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '432x514', '-r', '16.667', '-i', '-', '-vf', 'split[a][b];[a]palettegen=255:stats_mode=full[p];[b][p]paletteuse=dither=none:diff_mode=rectangle', HERE + '/build/mirrors.gif'], stdin=subprocess.PIPE); f.communicate(np.stack(fr).tobytes())
    Image.fromarray(np.concatenate([np.concatenate([g[i] for i in (0, 7, 14, 24, 90)], 1) for g in G])).save(HERE + '/build/mirrors.png')
