"""Draws the LCD characters: seven-segment digits and fourteen-segment letters, every one in the same cell, so the unlit ('ghost') 8 sits exactly behind."""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
SS = 8
D7 = dict(zip('0123456789', ['abcdef', 'bc', 'abged', 'abgcd', 'fgbc', 'afgcd', 'afgedc', 'abc', 'abcdefg', 'abcdfg'])); D7['-'] = 'g'
L14 = dict(A='abcefgG', B='abcdGil', C='adef', D='abcdil', E='adefgG', F='aefg', G='acdefG', H='bcefgG', I='adil', J='bcde', L='def', M='bcefhj', N='bcefhm',
           O='abcdef', P='abefgG', R='abefgGm', S='acdfgG', T='ail', U='bcdef', V='efkj', W='bcefkm', Y='hjl')
ALL14 = 'abcdefgGhijklm'
def polys(w, h, t, fourteen=False):
    m = h / 2; c = t * .30; q = t / 2
    P = {'a': [(c, 0), (w - c, 0), (w - t, t), (t, t)], 'd': [(c, h), (w - c, h), (w - t, h - t), (t, h - t)],
         'f': [(0, c), (t, t), (t, m - q), (q, m), (0, m)], 'e': [(0, h - c), (t, h - t), (t, m + q), (q, m), (0, m)],
         'b': [(w, c), (w - t, t), (w - t, m - q), (w - q, m), (w, m)], 'c': [(w, h - c), (w - t, h - t), (w - t, m + q), (w - q, m), (w, m)]}
    if not fourteen:
        P['g'] = [(q, m), (t, m - q), (w - t, m - q), (w - q, m), (w - t, m + q), (t, m + q)]; return P
    x = w / 2; u = t * .46; z = t * .95                          # u: half the width of the centre strokes, z: thickness of a diagonal, measured upright
    P['g'] = [(q, m), (t, m - q), (x - q * .4, m - q), (x, m), (x - q * .4, m + q), (t, m + q)]; P['G'] = [(w - a, b) for a, b in P['g']]
    P['i'] = [(x - u, t), (x + u, t), (x + u, m - q), (x, m), (x - u, m - q)]; P['l'] = [(a, h - b) for a, b in P['i']]
    P['h'] = [(t, t), (t + u * .9, t), (x - u, m - q - z), (x - u, m - q), (x - u * 1.9, m - q), (t, t + z)]
    P['j'] = [(w - a, b) for a, b in P['h']]; P['k'] = [(a, h - b) for a, b in P['h']]; P['m'] = [(w - a, h - b) for a, b in P['h']]
    return P
class Set:
    """cell (cw, ch): the character is w x h with stroke t, leaning by `lean` px at the top, padded so the shadow stays inside the cell"""
    def __init__(s, w, h, t, gap, lean, pad=(2, 2, 4, 5), fourteen=False):
        s.w, s.h, s.t, s.gap, s.lean, s.pad, s.f = w, h, t, gap, lean, pad, fourteen; s.done = {}
        s.cw, s.ch = round(w + lean + pad[0] + pad[2]), round(h + pad[1] + pad[3])
    def mask(s, segs):
        out = np.zeros((s.ch * SS, s.cw * SS), np.uint8); P = polys(s.w, s.h, s.t, s.f)
        for k in segs:
            if k in s.done: out = np.maximum(out, s.done[k]); continue      # every segment is drawn once and reused
            im = Image.new('L', (s.cw * SS, s.ch * SS)); pts = [((s.pad[0] + x + s.lean * (1 - y / s.h)) * SS, (s.pad[1] + y) * SS) for x, y in P[k]]
            ImageDraw.Draw(im).polygon(pts, fill=255)
            n = max(1, round(s.gap * SS / 2)) * 2 + 1
            im = im.filter(ImageFilter.MinFilter(n)).filter(ImageFilter.GaussianBlur(SS * .55)).point(lambda v: 255 if v > 127 else 0)
            s.done[k] = np.array(im); out = np.maximum(out, s.done[k])
        return Image.fromarray(out)
    def segs(s, ch): return (L14 if s.f and ch.isalpha() else D7)[ch]
    def ghost_segs(s): return ALL14 if s.f else 'abcdefg'
def small(mask): return mask.resize((mask.width // SS, mask.height // SS), Image.BOX)
def cloud(w, h, seed, soft):
    """smooth random unevenness, -1 .. 1"""
    n = Image.fromarray((np.random.default_rng(seed).random((h + 40, w + 40)) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(soft)); a = np.array(n).astype(float)[20:-20, 20:-20]
    return np.clip((a - a.mean()) / (a.std() * 2 + 1e-6), -1, 1)
def ink(mask, rgb, alpha=.94, shadow=.24, off=(2, 3), blur=1.0, shade=(38, 46, 34)):
    """dark crystal with its own soft shadow on the reflector behind it"""
    a = np.array(small(mask.filter(ImageFilter.GaussianBlur(SS * .28)))).astype(float) / 255
    a *= alpha * (1 - .035 + .035 * cloud(a.shape[1], a.shape[0], a.shape[1] * 7 + a.shape[0], 5) + .02 * cloud(a.shape[1], a.shape[0], 5, .7))      # liquid crystal is never perfectly even
    sh = Image.new('L', mask.size); sh.paste(mask, (round(off[0] * SS), round(off[1] * SS)))
    b = np.array(small(sh.filter(ImageFilter.GaussianBlur(blur * SS)))).astype(float) / 255 * shadow
    o = a + b * (1 - a); rgbm = (np.array(rgb) * a[..., None] + np.array(shade) * (b * (1 - a))[..., None]) / np.maximum(o, 1e-4)[..., None]
    return Image.fromarray(np.dstack([rgbm, o * 255]).round().clip(0, 255).astype(np.uint8), 'RGBA')
def flat(mask, rgb, alpha=1.):
    a = np.array(small(mask)).astype(float) * alpha
    return Image.fromarray(np.dstack([np.full(a.shape + (3,), rgb, float), a]).round().astype(np.uint8), 'RGBA')
