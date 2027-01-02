"""face.py <folder of the project> -> build/puddles/recipe.json: a wet street in the light of both colours; water in one colour in the shape of the digit; the rings (canvas); the neon tube around it and its light on the stones; date, always-on, code"""
import sys, os; DEST = os.path.abspath(sys.argv[1]); sys.argv = ['puddles-face.py']
import numpy as np; from PIL import Image; from puddle import HERE, GLASS, PAIRS, water, blur, xx, yy; import kit; from kit import pic, shape, CELL, CW, CH, X, Y; from scipy.ndimage import distance_transform_edt as edt, zoom
RIM = 14; WX, WY = 40, 150; # the same piece of water as in pack.py
RIM = 14; e = lambda u: (lambda q: q * q * (3 - 2 * q))(np.clip(u, 0, 1)); g = np.asarray(Image.open(HERE + '/art/street.png').convert('L').resize((432, 514), 3)).astype('float32') / 255; g = g / np.maximum(blur(g, 70), .02); g = np.clip((g - np.percentile(g, 3)) / (np.percentile(g, 99.3) - np.percentile(g, 3)), 0, 1); backs = []; covers = {}; prev = []
def street(a, b): # stones nearly black, their wet edges catch the light: one colour from the left, the other from the right
    k = e((xx + .35 * (yy - 257) - 90) / 250)[..., None]; t = np.array(a) * (1 - k) + np.array(b) * k; side = .74 + .30 * np.abs((xx - 216) / 216) ** 1.5; low = 1 - .55 * e((yy - 462) / 14) * e((90 - np.abs(xx - 216)) / 26); return (np.array([.018, .018, .028]) + (g ** 1.3 * side * low)[..., None] * (t * .58 + .07)).clip(0, 1)
def edge(c): m = np.pad(np.clip(shape(c)[CELL], 0, 1), RIM); big = zoom(m, 3, order=1) > .5; return ((edt(~big) - edt(big))[1::3, 1::3] / 3).astype('float32') # points to the edge, outside above 0
def glitter(d, c, water): # fine grains in the water, most a little lighter, some a little darker; the largest are the places where sparkles light up
    r = np.random.default_rng(300 + int(c)); light = np.zeros_like(d); dark = np.zeros_like(d); big = []
    for y, x in np.argwhere((d < -3.5) & (r.random(d.shape) < .030)): (light if r.random() < .72 else dark)[y, x] = r.uniform(.25, .75)
    deep = np.argwhere(d < -8); r.shuffle(deep)
    for y, x in deep:
        if len(big) < 30 and all(np.hypot(y - v, x - u) > 15 for v, u in big): big.append((y, x)); light[y, x] = 1; light[[y - 1, y + 1, y, y], [x, x, x - 1, x + 1]] = .5
    return light, dark, [int(v) - RIM for y, x in big for v in (x, y)]
def cover(d, neon, gl):
    neon = np.array(neon); out = np.exp(-np.maximum(d, 0) / 5.0) * e((16 - d) / 9) * .62; inn = np.exp(-np.maximum(-d, 0) / 3.0) * .45; A = np.where(d > 0, out, inn); t = d - .2; tube = e((3.6 - np.abs(t)) / 1.2); hot = e((1.9 - np.abs(t)) / 1.4) * .82; lamp = neon * (1 - hot[..., None]) + hot[..., None]; rgb = neon * (A * (1 - tube))[..., None] + lamp * tube[..., None]; A = A * (1 - tube) + tube; light, dark, _ = gl; rgb = rgb * (1 - light[..., None]) + light[..., None]; A2 = A * (1 - light) + light; rgb = rgb * (1 - dark[..., None] * .7); A = A2 * (1 - dark * .7) + dark * .7; return np.dstack([(rgb / np.maximum(A, 1e-6)[..., None]).clip(0, 1), A])
spots = {}; plates = {}
def spark(k): v, u = np.mgrid[-13:14, -13:14].astype('float32'); s = np.exp(-np.abs(u) / (.7 + k * .6) - np.abs(v) / (4.2 * k + .1)) + np.exp(-np.abs(v) / (.7 + k * .6) - np.abs(u) / (4.2 * k + .1)) + .8 * np.exp(-(u ** 2 + v ** 2) / (5 * k)); return np.dstack([np.ones((27, 27, 3)), np.clip(s, 0, 1) * (np.hypot(u, v) < 13)])
for h, (a, b) in enumerate(PAIRS):
    backs.append(pic(f'back_{h}.png', street(a, b) * GLASS[..., None], 256)); w = water(np.random.default_rng(70), a)[WY:WY + CH, WX:WX + CW]
    for c in '0123456789':
        d = edge(c); z = np.dstack([w, e((2.4 - d[RIM:-RIM, RIM:-RIM]) / 1.5)]); n = pic(f'digit_{h}_{c}.png', z); gl = glitter(d, c, a); spots[c] = gl[2]; k = cover(d, b, gl); covers[h, c] = pic(f'cover_{h}_{c}.png', k)
        if h == 0: plates[c] = n; u = np.pad(z, ((RIM, RIM), (RIM, RIM), (0, 0))); A = k[..., 3:] + u[..., 3:] * (1 - k[..., 3:]); prev.append(pic(f'preview_{c}__src.png', np.dstack([(k[..., :3] * k[..., 3:] + u[..., :3] * u[..., 3:] * (1 - k[..., 3:])) / np.maximum(A, 1e-6), A])))
kit.common(backs[0], plates, {c: covers[0, c] for c in '0123456789'}, prev, (232, 232, 244), [.62, .64, .76], RIM, [pic(f'star_{i}.png', spark(k)) for i, k in enumerate((.35, .7, 1.))])
b = open(HERE + '/build/puddles.glow', 'rb').read(); kit.recipe(HERE, 'puddles', 'Neon Puddles', 'Puddles on a wet street at night, lit by a neon tube around them: water and light are a pair of neon colours, another pair at every waking.', DEST, dict(movie='puddles.bin', hues=len(PAIRS), paper=1, round=96, rim=RIM, pairs=1, stars=4, star=13, spots=spots, dx=[0] * 4, dy=[0] * 4), ['glow.js'], b'LOOP' + b[4:])
