"""City lights: every digit is a house. A window is one rectangle that changes its colour; walls, frames, curtains and the shape of the digit are a still, see-through picture on top. city.py [glances] -> build/city-lights.gif, .png"""
import sys, os, subprocess, numpy as np, cv2; HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); ARG = sys.argv[1:]; sys.argv = ['city.py']; sys.path.insert(0, HERE + '/../sun-smoke/tools')
from screen import GLASS, PLACE, mask, xx, yy; from PIL import Image
e = lambda u: (lambda q: q * q * (3 - 2 * q))(np.clip(u, 0, 1)); blur = lambda a, s: cv2.GaussianBlur(a.astype('float32'), (0, 0), float(s)); M = 88; PX, PY, WW, WH = 13, 15, 10, 11 # raster and size of a window
WARM = np.array([(1, .80, .42), (1, .70, .30), (1, .88, .60), (1, .76, .36), (.98, .92, .76), (1, .62, .24)]); TV = np.array([(.45, .70, 1), (.62, .82, 1)]); DARK = np.array([(34, 34, 51), (51, 51, 68), (17, 17, 34)]) / 255
def night(r): # the sky over a town far away
    a = np.array([.016, .026, .062]) + (yy / 514)[..., None] * np.array([.020, .026, .048]); x = 0
    for layer, (lo, hi, c) in enumerate(((150, 290, (.020, .030, .062)), (60, 190, (.011, .016, .034)))):
        x = -8
        while x < 432:
            w = int(r.integers(26, 54)); h = int(r.integers(lo, hi)); a[514 - h:, max(0, x):max(0, x + w)] = c
            for wy in range(514 - h + 6, 508, 9):
                for wx in range(x + 5, x + w - 5, 7):
                    if r.random() < .13 and 0 <= wx < 428: a[wy:wy + 3, wx:wx + 3] = np.array([.34, .24, .11]) * (.5 + .4 * layer)
            x += w + int(r.integers(0, 7))
    return a
def house(t):
    m = mask(t); W = []; frame = np.ones((514, 432)); r = np.random.default_rng(7); shade = np.zeros((514, 432))
    for p, (x0, y0) in enumerate(PLACE):
        for j in range(14):
            for i in range(14):
                x, y = x0 + 12 + i * PX + 2, y0 + 18 + j * PY + 2
                if x + WW > 432 or y + WH > 480 or (p % 2 == 0 and x > 212): continue
                q = m[y:y + WH, x:x + WW]
                if q.mean() < .30: continue
                W.append((x, y, p, j, i)); frame[y:y + WH, x:x + WW] = 0; k = r.random(); s = np.zeros((WH, WW)); s[:, WW // 2] = .55; s[3 if k < .5 else 0] = .5 if k < .5 else 0
                if k < .30: s[:, :2] = .32; s[:, -2:] = .32
                elif k < .45: s[:4] = .38
                elif k < .55: s[6:, 2:5] = .45
                s += np.linspace(0, .22, WH)[:, None]; shade[y:y + WH, x:x + WW] = s.clip(0, .8)
    return m, np.array(W), frame, shade
def glance(t, k):
    r = np.random.default_rng(40 + k); m, W, frame, shade = house(t); back = night(np.random.default_rng(3)); n = len(W); h = blur(m, 1.6); gy, gx = np.gradient(h); wall = np.array([.150, .125, .118]) * (1 + np.clip((gx + gy) * 3.5, -.6, 1.9))[..., None]; wall = wall * (1 + .10 * (yy % PY < 1))[..., None]; kind = r.random(n); warm = WARM[r.integers(0, 6, n)] * r.uniform(.80, 1.0, (n, 1)); col = np.where((kind < .05)[:, None], TV[r.integers(0, 2, n)], warm); dark = DARK[r.integers(0, 3, n)]; lit = kind < .88
    floor = W[:, 3]; floors = 13; on = .12 + (floors - floor) * .075 + (W[:, 2] % 2) * .10 + r.uniform(0, .26, n); last = np.full((n, 3), -1.); B = np.zeros((514, 432, 3)); out = []; cnt = []; flip = {}
    for i in range(M):
        s = i / 16; c = np.where((lit & (s >= on))[:, None], col, dark); u = s - on; flash = lit & (u >= 0) & (u < .13); c[flash] = c[flash] * .35 + .68; tv = (kind < .05) & lit & (s > on); c[tv] *= .72 + .28 * np.sin(s * (7 + kind[tv] * 90) + kind[tv] * 999)[:, None]
        if s > 1.7 and i % 3 == 0: j = int(r.integers(n)); lit[j] = not lit[j] if r.random() < .5 or not lit[j] else lit[j]; on[j] = s
        q = np.rint(c.clip(0, 1) * 15) / 15; ch = np.nonzero(np.abs(q - last).max(1) > 0)[0]; cnt.append(len(ch))
        for j in ch: x, y = W[j, :2]; B[y:y + WH, x:x + WW] = q[j]; last[j] = q[j]
        g = B * (1 - frame[..., None]); glow = np.stack([blur(g[..., z], 7) for z in range(3)], 2) * 0 # the watch cannot mix light into the wall: none is shown
        a = wall * frame[..., None] + B * (1 - shade[..., None]) * (1 - frame[..., None]); out.append(((a * m[..., None] + back * (1 - m[..., None])).clip(0, 1) * GLASS[..., None] * 255).astype('uint8'))
    lum = lambda s: (lambda v: np.where(v <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4) @ np.array([.2126, .7152, .0722]))(s / 255.); C = [(lum(out[i])[m > .95].mean() + .05) / (lum(out[i])[(m < .05) & GLASS].mean() + .05) for i in (0, 8, 16, 24, 80)]; print(t, n, 'windows; rectangles first', cnt[0], 'later most', max(cnt[1:]), '=', round(28 + .076 * max(cnt[1:])), 'of 62 ms; contrast at 0, .5, 1, 1.5, 5 s', ' '.join(f'{c:.1f}' for c in C)); return out
if __name__ == '__main__':
    G = [glance(t, k) for k, t in enumerate(['1009', '0836', '2147'][:int(ARG[0]) if ARG else 3])]; fr = sum((g + [np.zeros_like(g[0])] * 5 for g in G), [])
    f = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '432x514', '-r', '16.667', '-i', '-', '-vf', 'split[a][b];[a]palettegen=255:stats_mode=full[p];[b][p]paletteuse=dither=none:diff_mode=rectangle', HERE + '/build/city-lights.gif'], stdin=subprocess.PIPE); f.communicate(np.stack(fr).tobytes())
    Image.fromarray(np.concatenate([np.concatenate([g[i] for i in (0, 8, 14, 22, 80)], 1) for g in G])).save(HERE + '/build/city-lights.png')
