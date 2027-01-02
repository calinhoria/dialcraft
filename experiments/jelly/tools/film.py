"""film.py: build/jelly.gif, the whole test, drawn from the rectangles of build/movies.pkl like the watch draws them, and the still sheet"""
import sys, os, pickle, shutil; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from jelly import *; from movies import draw, table; from PIL import ImageDraw, ImageFont
M = pickle.load(open(HERE + '/build/movies.pkl', 'rb')); D = cut(); TAB = [table(k) for k in range(4)]; PL = [(10, 4), (216, 4), (10, 270), (216, 270)]; BARE = {}; FULL = {}
def stills(d, k):
    if (d, k) not in BARE: a, t, g = Body(D[d]).picture(); BARE[d, k] = np.rint(colour(k, a, t, g)); FULL[d, k] = np.rint(colour(k, a, with_bubbles(D[d], t), g))
    return BARE[d, k], FULL[d, k]
yy, xx = np.mgrid[:514 * 4, :432 * 4] / 4. + .125; q = np.hypot(np.maximum(np.maximum(106 - xx, xx - 326), 0), np.maximum(np.maximum(106 - yy, yy - 408), 0)); MASK = (q < 106).reshape(514, 4, 432, 4).mean((1, 3))[..., None]
f = ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Rounded Bold.ttf', 30); im = Image.new('L', (432, 514)); ImageDraw.Draw(im).text((216, 255), 'FRI 01', font=f, fill=255, anchor='mm'); DATE = np.asarray(im, float)[..., None] / 255
class Place:
    def __init__(s, k, d): s.k, s.d, s.m, s.i, s.c, s.dy = k, d, None, 0, None, 0
    def play(s, kind): s.m = M[s.d, kind]['rects']; s.i = 0; s.c = stills(s.d, s.k)[0].copy()
    def tick(s):
        n = 0
        if s.m is not None:
            if s.i == len(s.m): s.m = None
            else: draw(s.c, s.m[s.i], stills(s.d, s.k)[0], TAB[s.k]); n = len(s.m[s.i]); s.i += 1
        return n
    def show(s, o):
        p = s.c if s.m is not None else stills(s.d, s.k)[1]; x, y = PL[s.k]; y += s.dy; b = min(514, y + CH)
        if y < 514: z = o[y:b, x:x + CW]; z[:] = np.minimum(z, p[:b - y]) if s.dy else p[:b - y]
P = [Place(k, d) for k, d in enumerate((1, 0, 0, 9))]; T = 146; film = []; count = []; busy = []
DOWN = [-4, 8, 40, 105, 200]; UP = [170, 75, 12, -14, -18, -9]; A = 40; E = {}
def at(t, f): E.setdefault(t, []).append(f)
for k, t in enumerate((1, 3, 4, 6)): at(t, lambda k=k: P[k].play('wake'))
def go(t, k, new):
    at(t, lambda: setattr(P[k], 'm', None))
    for i, v in enumerate(DOWN): at(t + i, lambda v=v: setattr(P[k], 'dy', v))
    at(t + len(DOWN), lambda: setattr(P[k], 'd', new))
    for i, v in enumerate(UP): at(t + len(DOWN) + i, lambda v=v: setattr(P[k], 'dy', v))
    def land(): P[k].dy = 0; P[k].play('plop')
    at(t + len(DOWN) + len(UP), land); return t + len(DOWN) + len(UP)
l = go(A, 3, 0); at(l + 1, lambda: P[1].play('tremble')); l2 = go(A + 4, 2, 1); at(l2 + 1, lambda: P[0].play('tremble')); TAP = 88
at(TAP + 1, lambda: P[1].play('poke'))
for t in range(T):
    for e in E.get(t, []): e()
    n = [p.tick() for p in P]; count.append(sum(n)); busy.append(sum(p.m is not None for p in P)); o = np.zeros((514, 432, 3)) + CREAM
    for p in P: p.show(o)
    o = o + (np.array([61, 0, 82.]) - o) * DATE
    if TAP - 2 <= t <= TAP + 2: r = np.hypot(xx - 392, yy - 84).reshape(514, 4, 432, 4).mean((1, 3)); o = o + (np.array([90, 80, 90.]) - o) * (np.clip(20 - r, 0, 1) * .35)[..., None]
    lit = min(1, t / 2, (T - 1 - t) / 4) if t < T - 1 else 0; film.append((o * MASK * lit).clip(0, 255).astype('uint8'))
run = [c for c in count if c]; print('pictures', T, 'seconds', T / 16, 'rectangles a picture, all places: mean', round(np.mean(run)), 'most', max(run), 'ms mean', round(28 + .076 * np.mean(run), 1), 'most', round(28 + .076 * max(run), 1))
ims = [Image.fromarray(f) for f in film]; s = Image.new('RGB', (432 * 4, 514)); [s.paste(ims[i], (j * 432, 0)) for j, i in enumerate((36, 4, 58, 93))]
pal = s.quantize(255, method=Image.Quantize.MEDIANCUT, dither=0) if 0 else s.quantize(255, method=Image.Quantize.FASTOCTREE, dither=0); g = [i.quantize(palette=pal, dither=0) for i in ims]
cs = [round((i + 1) * 6.25) - round(i * 6.25) for i in range(T)]; g[0].save(HERE + '/build/jelly.gif', save_all=True, append_images=g[1:], duration=[c * 10 for c in cs], loop=0, optimize=False, disposal=1); print('gif KB', os.path.getsize(HERE + '/build/jelly.gif') // 1024)
pick = [36, 4, 7, 11, l, l + 2]; w = Image.new('RGB', (432 * 6, 514)); [w.paste(ims[i], (j * 432, 0)) for j, i in enumerate(pick)]; w.save(HERE + '/build/jelly-stills.png'); np.save(HERE + '/build/film.npy', np.array(film)); print('pick', pick)
