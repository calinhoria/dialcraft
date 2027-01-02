"""The curtain: a folded line that hangs in the sky and flows, every point of it sends a ray upwards. Where the line folds over itself more rays lie behind each other and it is brighter.
film(look) -> (N, 480, 432) 0..1 glow; tones(v) -> number of the band"""
import numpy as np; from scipy.ndimage import gaussian_filter as G
N, W, H, T2 = 192, 432, 480, 2 * np.pi
def waves(s, t, seed, ks, ns, amp=1): # every wave goes a whole number of times round in a loop
    r = np.random.default_rng(seed); return sum(amp / (1 + .25 * i) * np.sin(T2 * (k * s - n * t) + r.uniform(0, T2)) for i, (k, n) in enumerate(zip(ks, ns)))
LOOKS = dict(soft=dict(fold=30, blur=(2, 11), ray=.16, tall=390), rays=dict(fold=30, blur=(2, 8), ray=.34, tall=390))
def picture(k, look):
    L = LOOKS[look]; t = k / N; s = np.linspace(-.3, 1.3, 1500); d = s[1] - s[0]
    x = s * W + L['fold'] * waves(s, t, 3, (2, 3.3), (1, 1)) ; y = 405 - 175 * s + 24 * np.sin(T2 * (.9 * s - t) + 1) + 20 * waves(s, t, 5, (1.7, 3.1), (1, 1))
    ray = waves(s, t, 7, (9, 14, 23), (1, -1, 2)) / 2.1; slow = waves(s, t, 9, (1.3, 2.2), (-1, 1)) / 1.8
    c = (t * 1.7 - .35); pulse = np.exp(-((s - c) / .09) ** 2)  # a ripple of light, once in a loop, out of sight at the join
    bright = (1 + L['ray'] * ray) * (1 + .22 * slow) * (1 + .45 * pulse); tall = L['tall'] * (1 + .5 * L['ray'] * ray + .16 * slow + .12 * pulse)
    u = (y[:, None] - np.arange(H)[None]) / tall[:, None]; up = np.maximum(u, 0); p = np.clip(1 - up, 0, 1) ** 1.5 * .9 + .75 * np.exp(-(up / .2) ** 2)
    o = np.zeros((W + 80, H)); n = np.zeros((2, W + 80)); i = np.floor(x + 40).astype(int); f = (x + 40 - i)
    for a, w in ((i, 1 - f), (i + 1, f)): m = (a >= 0) & (a < W + 80); np.add.at(o, a[m], p[m] * (bright * w)[m][:, None]); np.add.at(n[0], a[m], w[m]); np.add.at(n[1], a[m], (w * y)[m])
    g = G(o.T * d * W, L['blur'])[:, 40:-40]; n = G(n, (0, 13))[:, 40:-40] # one clean hem: below it there is only night
    return np.where(np.arange(H)[:, None] < n[1] / n[0], 1 - np.exp(-1.05 * np.maximum(g, 1e-6) ** .62), 0)
LEVEL = (.20, .36, .48, .565)
TONE = np.array([(0, 0, 0), (68, 34, 136), (136, 68, 204), (17, 119, 136), (17, 187, 136)], 'uint8') # 0 = open sky
def film(look):
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(2) as e: return np.array(list(e.map(lambda k: picture(k, look), range(N))), 'float32')
def tones(v): return sum((v > l).astype('uint8') for l in LEVEL)
