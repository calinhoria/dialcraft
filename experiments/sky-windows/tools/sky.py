"""Sky Windows, effect test. Real clouds (Pixabay 116039, NickyPe) as a rectangle movie in grey steps; holes show a still sky. One movie, coloured by the hour.
sky.py [rectangles] -> build/sky.gif, build/sky.png"""
import sys, os, subprocess, time; H_ = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(1, H_ + '/../../ink-windows/tools'); B = os.path.abspath('build/enc'); os.makedirs(B, exist_ok=True); os.environ['BUILD'] = B
import numpy as np; from PIL import Image, ImageDraw, ImageFont; from scipy.ndimage import gaussian_filter as G
import cells; from paper import mask, CW, CH, XS, YS, FONTS
HH, WW, LOOP, FADE, IN = 462, 352, 128, 24, 8
def film(x=700, first=10):
    """(n, HH, WW) 0 = open sky, .2..1 = cloud from shadow to light"""
    n = LOOP + FADE; b = subprocess.run(['ffmpeg', '-v', 'error', '-i', 'footage/day.mp4', '-vf', f'trim=start_frame={first},setpts=PTS-STARTPTS,fps=16,crop=823:1080:{x}:0,scale={WW}:{HH}:flags=area,format=rgb24', '-frames:v', str(n), '-f', 'rawvideo', '-'], capture_output=True, check=True).stdout
    f = np.frombuffer(b, 'uint8').reshape(-1, HH, WW, 3).astype('float32') / 255; assert len(f) == n, len(f)
    c = np.clip((f[..., 0] / (f[..., 2] + .02) - .36) / .34, 0, 1); l = np.clip((f @ np.array([.3, .59, .11], 'float32') - .42) / .5, 0, 1); c = np.stack([G(p, 2.2) for p in c]); l = np.stack([G(p, 2.2) for p in l]); c = G(c, (1.5, 0, 0)); l = G(l, (1.5, 0, 0)); v = np.clip((c - .42) / .12, 0, 1) * (.3 + .7 * l)
    o = v[:LOOP].copy()
    for i in range(FADE): u = (i + 1) / (FADE + 1); u = u * u * (3 - 2 * u); o[i] = v[LOOP + i] * (1 - u) + v[i] * u
    return np.where(o < .2, 0, np.maximum(o, .3))
# sky from top to bottom, then the clouds from thin edge over shadow to light
MOODS = dict(dawn=([(92, 128, 190), (190, 160, 200), (255, 178, 140)], [(224, 150, 160), (236, 158, 152), (255, 196, 158), (255, 236, 204)]), day=([(18, 88, 196), (40, 128, 224), (110, 184, 245)], [(150, 184, 226), (170, 196, 228), (222, 232, 244), (255, 255, 255)]),
    dusk=([(98, 66, 160), (168, 66, 128), (226, 92, 84)], [(214, 84, 108), (226, 92, 100), (255, 144, 92), (255, 212, 136)]), night=([(34, 54, 138), (42, 70, 160), (62, 98, 184)], [(90, 120, 196), (108, 138, 206), (156, 180, 228), (214, 228, 250)]))
def ramp(stops, x, at=None): s = np.array(stops, float); at = np.linspace(0, 1, len(s)) if at is None else at; return np.stack([np.interp(x, at, s[:, i]) for i in range(3)], -1)
def sky(m):
    o = np.repeat(ramp(MOODS[m][0], np.linspace(0, 1, 514))[:, None], 432, 1)
    if m == 'night':
        r = np.random.default_rng(8)
        for _ in range(190): y, x = r.integers(20, 494), r.integers(20, 412); b = r.random() ** 3; o[y:y + 1 + (b > .5), x:x + 1 + (b > .5)] = 150 + 105 * b
    return o
def colours(m): return (np.rint(ramp(MOODS[m][1], np.arange(256) / 255, [.1, .3, .62, .95]) / 17) * 17)
def card(t):
    hole = np.zeros((514, 432)); [hole.__setitem__((slice(YS[i // 2], YS[i // 2] + CH), slice(XS[i % 2], XS[i % 2] + CW)), mask(c)) for i, c in enumerate(t)]
    im = Image.new('L', (432, 514)); d = ImageDraw.Draw(im); F = ImageFont.truetype(FONTS + 'Montserrat-Bold.ttf', 30); s = 'FRI 01'; w = sum(d.textlength(c, F) + 3 for c in s) - 3; x = 216 - w / 2
    for c in s: d.text((x, 268), c, 255, font=F, anchor='ls'); x += d.textlength(c, F) + 3
    q = np.asarray(im)[..., None] / 255.; p = np.array([9, 13, 28.]) * (1 - q) + np.array([248, 232, 208.]) * q; sh = np.clip(1 - np.roll(G(hole, 4), (3, 2), (0, 1)), 0, 1) * .6; a = 1 - hole * (1 - sh); return p, a[..., None]
if __name__ == '__main__':
    calls = int(sys.argv[1]) if len(sys.argv) > 1 else 70; t0 = time.time(); V = film(); F = [np.repeat(p[..., None], 3, -1) for p in V]; print('cloud', round(float((V > 0).mean()) * 100), '% of the field'); cut = lambda p, i: p[YS[i // 2] - 26:YS[i // 2] - 26 + CH, XS[i % 2] - 40:XS[i % 2] - 40 + CW]
    arrive = [F[-1] * ((k + 1) / IN) for k in range(IN)]
    cells.encode(B + '/t.loop', {str(i): dict(plate=np.zeros((CH, CW, 3)), arrive=[cut(p, i) for p in arrive], branches=[[cut(p, i) for p in F]]) for i in range(4)}, (CW, CH), calls, fps=16, ahead=4, ming=500, label='Clouds')
    subprocess.run([sys.executable, '../burning-timber/tools/ready.py', B + '/t.loop', B + '/ready.loop'], check=True); print('ready file', os.path.getsize(B + '/ready.loop') // 1024, 'KB')
    rows = CH; S = [np.fromfile(f'{B}/d{i}-1.out', 'uint8').reshape(-1, 240, 432, 3)[:LOOP, :rows, :CW, 0] for i in range(4)]
    ys, xs = np.mgrid[:514, :432]; e = np.hypot(np.maximum(0, 106 - np.minimum(xs, 431 - xs)), np.maximum(0, 106 - np.minimum(ys, 513 - ys))); screen = np.clip(106.5 - e, 0, 1)[..., None]
    shots = [('0712', 'dawn'), ('1248', 'day'), ('1935', 'dusk'), ('2206', 'night')]; L = [(card(t), sky(m), colours(m)) for t, m in shots]
    def frame(s, k, real=False):
        (p, a), o, col = L[s]; o = o.copy()
        for i in range(4):
            v = np.rint(cut(V[k], i) * 255).astype(int) if real else S[i][k]; q = o[YS[i // 2]:YS[i // 2] + CH, XS[i % 2]:XS[i % 2] + CW]; q[:] = np.where((v > 8)[..., None], col[v], q)
        return ((p * a + o * (1 - a)) * screen).round().clip(0, 255).astype('uint8')
    d = [float(np.mean([np.abs(S[i][k].astype(int) - S[i][k - 1]).mean() for i in range(4)])) for k in range(LOOP)]; print('change a picture: mean', round(np.mean(d), 2), 'most', round(max(d[1:]), 2), 'at the join', round(d[0], 2))
    Image.fromarray(np.concatenate([np.concatenate([frame(1, k + j) for j in (0, 16, 32, 48)], 1) for k in (0, 64)])).save('build/moves.png')
    w = subprocess.Popen('ffmpeg -v error -y -f rawvideo -pix_fmt rgb24 -s 432x514 -r 50/3 -i - -vf split[a][b];[a]palettegen=255[p];[b][p]paletteuse=dither=none build/sky.gif'.split(), stdin=subprocess.PIPE); [w.stdin.write(frame(n // 64, n % LOOP).tobytes()) for n in range(256)]; w.stdin.close(); w.wait()
    Image.fromarray(np.concatenate([np.concatenate([frame(s, 40 + s * 20, r) for s in range(4)], 1) for r in (False, True)])).save('build/sky.png'); print(round(time.time() - t0), 's', os.path.getsize('build/sky.gif') // 1024, 'KB gif')
