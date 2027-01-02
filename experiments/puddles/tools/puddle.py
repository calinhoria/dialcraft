"""Neon puddles: the digits are puddles on wet asphalt, a real picture of the lights of a town lies under the canvas. Drops fall, real waves run to the shore and back; the rectangles are only where the reflection is bent. puddle.py [glances] -> build/neon-puddles.gif, .png"""
import sys, os, numpy as np, cv2; HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); ARG = sys.argv[1:]; NAME = os.path.basename(__file__)[:-3]; sys.argv = [NAME + ".py"]; sys.path.insert(0, HERE + "/../sun-smoke/tools")
sys.path.insert(0, HERE + "/../square-digits/tools"); import screen; from screen import GLASS, AT, mask, film, xx, yy; screen.HERE = HERE
e = lambda u: (lambda q: q * q * (3 - 2 * q))(np.clip(u, 0, 1)); blur = lambda a, s: cv2.GaussianBlur(a.astype("float32"), (0, 0), float(s)); M, TOTAL = 84, 380
def noise(r, s, n=4): return sum(cv2.resize(r.random((int(514 / s * 2 ** k) + 3, int(432 / s * 2 ** k) + 3)).astype("float32"), (432, 514), interpolation=cv2.INTER_CUBIC) * .5 ** k for k in range(n)) / sum(.5 ** k for k in range(n))
OUT, OVER = 'neon-puddles', None; HUES = [[(1, .12, .58), (.10, .75, 1), (1, .50, .12), (.62, .25, 1)], [(.12, .55, 1), (.20, .95, .80), (.70, .30, 1), (1, .25, .62)], [(1, .42, .10), (1, .15, .35), (1, .78, .25), (.40, .45, 1)]]
def town(r, hues): # columns of light, smeared downwards
    a = np.zeros((514, 432, 3)) + np.array([.11, .10, .20]); x = -10; k = 0
    while x < 440: w = r.uniform(15, 23); c = np.array(hues[k % 4]); wob = (noise(r, 60) - .5) * 16; col = np.exp(-((xx + wob - x) / w) ** 2) * (.55 + .75 * noise(r, 120, 2)); core = np.exp(-((xx + wob * 1.3 - x) / (w * .35)) ** 2) * noise(r, 70, 3); a += col[..., None] * c * .95 + core[..., None] * .42; x += r.uniform(36, 48); k += 1
    return a.clip(0, 1)
PAIRS = [((1, .08, .60), (.10, .95, 1)), ((.06, .42, 1), (1, .18, .62)), ((.60, .20, 1), (.62, 1, .12)), ((0, .78, .60), (1, .48, .08))] # the water, its outline: pink and cyan, blue and pink, violet and lime, green and orange
def water(r, c): return np.broadcast_to(np.rint(np.array(c) * 15) / 15, (514, 432, 3)).copy() # one solid colour, one that the canvas can show exactly: only the rings are seen on it
def street(r): g = r.standard_normal((514, 432)); g = blur(g, .8) * 2.2 + blur(r.standard_normal((514, 432)), 2) * 3; return (np.array([.040, .042, .054]) * (1 + .38 * g)[..., None]).clip(0, .16)
def glance(t, k):
    r = np.random.default_rng(70 + k); m = mask(t); city = town(r, HUES[k]).astype('float32'); road = street(r); rim = np.clip(m - blur(np.roll(m, (2, 2), (0, 1)), 1.5), 0, 1); edge = lambda a: (a * (1 - .55 * np.clip(1 - blur(np.roll(m, (3, 2), (0, 1)), 2), 0, 1))[..., None]) * m[..., None] + (road + rim[..., None] * .0) * (1 - m[..., None])
    fin = edge(city).clip(0, 1); w = cv2.resize(m.astype('float32'), (216, 257), interpolation=cv2.INTER_AREA) > .5; h = np.zeros((257, 216), 'float32'); v = h.copy(); Y, X = np.mgrid[:257, :216]; P = np.argwhere(w); drops = []; s = .08
    while s < M / 16: y, x = P[r.integers(len(P))]; drops.append((int(s * 16), y, x, r.uniform(.8, 1.25))); s += r.uniform(.07, .16) if s < 1.1 else r.uniform(.25, .45)
    out = []
    for i in range(M):
        for f, y, x, z in drops:
            if f == i: h -= 5.0 * z * np.exp(-((Y - y) ** 2 + (X - x) ** 2) / 15) * w
        for _ in range(5): # waves; the shore throws them back
            q = np.pad(h, 1, mode='edge'); W = np.pad(w, 1); lap = sum((q[sl] - h) * W[sl] for sl in (np.s_[:-2, 1:-1], np.s_[2:, 1:-1], np.s_[1:-1, :-2], np.s_[1:-1, 2:])); v = (v + .30 * lap) * .966; h = (h + v) * w
        H = cv2.resize(blur(h, .7), (432, 514), interpolation=cv2.INTER_CUBIC); gy, gx = np.gradient(H); bent = cv2.remap(city, (xx + gx * 110).astype('float32'), (yy + gy * 150).astype('float32'), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT); lit = np.clip(-(gx * .6 + gy) * 3.4, -.55, 1); a = bent * (1 + np.minimum(lit, 0) + 1.3 * np.maximum(lit, 0))[..., None] + np.maximum(lit, 0)[..., None] ** 1.5 * .5; calm = np.hypot(gx, gy) < .028; a = np.where(calm[..., None], city, a); out.append(edge(a).clip(0, 1))
    return np.array(out, 'float32'), fin.astype('float32')
if __name__ == "__main__":
    T = ["1009", "0836", "2147"][:int(ARG[0]) if ARG else 3]; G = [glance(t, k) for k, t in enumerate(T)]; D = np.zeros((4, M))
    for a, f in G:
        for p, (x, y) in enumerate(AT): q = np.concatenate([f[None], a])[:, y:y + 240, x:x + 216]; D[p] += np.sqrt(np.abs(np.diff(q, axis=0)).mean((1, 2, 3)))
    D = D + .05 * D.max(); plan = np.floor(TOTAL * D / D.sum(0)).astype(int); plan[:, 0] = 120; os.environ.setdefault("PICK", "0 6 12 18 25 40 70"); film(OUT, [(a, None) for a, _ in G], 95, plan=plan, over=OVER, under=[f for _, f in G])
    lum = lambda s: (lambda v: np.where(v <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4) @ np.array([.2126, .7152, .0722]))(s)
    for t, (a, f) in zip(T, G): m = mask(t); print(t, "contrast at 0, .5, 1, 1.5, 4 s", " ".join(f"{(lum(q)[m > .95].mean() + .05) / (lum(q)[(m < .05) & GLASS].mean() + .05):.1f}" for q in (a[0], a[8], a[16], a[24], a[64])))
