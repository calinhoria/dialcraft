"""lava.py: the lamp digits. wax(c, place, t) -> how thick the wax is 0..1 in the cell of a digit; wall, liquid and the glass rim over the canvas.
The wax is a few soft balls that climb and sink along the strokes of the digit and melt together where they meet; every path closes after LOOP pictures."""
import sys, os, numpy as np; HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.append(HERE + '/../square-digits/tools')
from digits import shape, CH, CW, X0, Y0, DW, DH; from scipy.interpolate import CubicSpline; from scipy.ndimage import distance_transform_edt as edt, gaussian_filter as G
PX, PY = [44 - X0, 228 - X0] * 2, [38 - Y0] * 2 + [256 - Y0] * 2; SHOW, LOOP, FPS = 64, 160, 16; N = SHOW + LOOP
# ways from the bottom to the top of each digit, in the 160 x 196 box
SIX = [[(88, 172), (40, 150), (27, 110), (42, 55), (110, 22)], [(88, 172), (130, 135), (112, 98), (70, 94)]]
WAYS = {'0': [[(80, 174), (27, 98), (80, 22)], [(80, 174), (133, 98), (80, 22)]], '1': [[(106, 176), (106, 100), (102, 30)], [(106, 176), (106, 90), (92, 26), (26, 24)]],
 '2': [[(130, 173), (30, 172), (72, 138), (112, 96), (126, 58), (85, 24), (30, 36)], [(40, 172), (72, 138), (112, 96), (124, 54), (85, 24)]], '3': [[(40, 172), (95, 172), (134, 132), (96, 92), (124, 40), (30, 22)], [(95, 172), (134, 132), (100, 92), (110, 50), (118, 24)]],
 '4': [[(116, 178), (116, 146), (60, 146), (38, 122), (80, 20)], [(116, 178), (116, 100), (116, 84)], [(28, 146), (36, 124), (86, 14)]], '5': [[(30, 168), (92, 173), (133, 131), (90, 90), (44, 76), (48, 24), (130, 22)], [(92, 173), (133, 131), (90, 90), (44, 70), (52, 24)]],
 '6': SIX, '7': [[(56, 180), (96, 106), (138, 30)], [(56, 180), (104, 90), (132, 26), (24, 22)]], '8': [[(80, 174), (27, 138), (70, 88), (120, 54), (80, 22)], [(80, 174), (133, 138), (90, 88), (40, 54), (80, 22)]], '9': [[(160 - x, 196 - y) for x, y in reversed(w)] for w in SIX]}
WAYS['9'] = [WAYS['9'][0], [(133, 100), (90, 102), (48, 98), (30, 61), (72, 24)]]
yy, xx = np.mgrid[:CH, :CW].astype('float32'); gx, gy = xx - X0, yy - Y0
def route(w): w = np.array(w, float); d = np.r_[0, np.cumsum(np.hypot(*np.diff(w, axis=0).T))]; s = CubicSpline(d / d[-1], w, bc_type='natural'); return s, s.derivative(), d[-1]
def climb(p): # 0 bottom .. 1 top: waits below, rises, waits above, sinks
    p = p % 1; u = np.interp(p, [0, .08, .5, .6, 1], [0, 0, 1, 1, 0]); return u * u * (3 - 2 * u)
def balls(c, place): # evenly spaced on every way, big and small in turn: after half a turn each one stands where the next but one was, so the movie closes after LOOP pictures although a full turn takes 20 s
    r = np.random.default_rng(ord(c) * 7 + place * 31 + 5); o = []
    for j, w in enumerate(WAYS[c]):
        R = route(w); n = 2 if R[2] < 110 else 4; ph = r.uniform(0, .25) + j * .12; size = np.array([(25, 14), (20, 17), (18, 18)][j]) * r.uniform(.92, 1.08); side, a = r.uniform(4, 9), r.uniform(0, 6.28); o += [(R, ph + i / n, size[i % 2] if n == 4 else 17, side, a) for i in range(n)]
    return o
def field(c, place, i, B):
    k = (i - SHOW) / LOOP; E = min(1, i / (SHOW - 1)); E = .72 + .28 * E * E * (3 - 2 * E); F = np.zeros((CH, CW), 'float32') # at waking the wax hangs a little lower
    for (S, D, L), ph, rad, side, a in B:
        p = ph + k / 2; s = climb(p) * E; v = abs(climb(p + .004) - climb(p - .004)) / .016 * E; x, y = S(s); t = D(s); t = t / (np.hypot(*t) + 1e-6); q = side * np.sin(4 * np.pi * p + a) * min(1, s * 5); x, y = x - t[1] * q, y + t[0] * q
        st = 1 + .16 * min(v, 2.4); dx, dy = gx - x, gy - y; al = (dx * t[0] + dy * t[1]) / st; ac = (-dx * t[1] + dy * t[0]) * st ** .6; F += np.exp(-(al * al + ac * ac) / (rad * rad) * 1.1)
    for S, D, L in {tuple(b[0][0](0)): b[0] for b in B}.values(): x, y = S(0); F += .75 * np.exp(-((gx - x) ** 2 / 34 ** 2 + (gy - y - 8) ** 2 / 17 ** 2)) # what always lies at the bottom
    return F
def wax(c, place, i, B):
    F = G(field(c, place, i, B), 1.2); f = np.clip((F - .40) / .11, 0, 1); body = 1 - np.exp(-np.clip(F - .40, 0, None) / .55); g = np.gradient(G(body, 2), axis=0) * 20 # lit from below
    return f * np.clip(.36 + .62 * body + .20 * np.clip(-g, -1, 1), .2, 1)
def dark(i): return np.clip((CH * (1.12 - 1.3 * (i - 2) / 15) - yy) / 46, 0, 1) # the light comes up from below
# colours: wall, liquid below and above, rim, wax from thin to thick
LOOKS = {'pink': dict(wall=(.20, .03, .30), low=(1, .70, .06), high=(1, .36, .04), rim=(1, .80, .22), wax=[(1, .36, .10), (.93, .05, .30), (1, .10, .46), (1, .42, .66)]),
 'sun': dict(wall=(.02, .06, .20), low=(1, .25, .62), high=(.80, .10, .72), rim=(1, .58, .84), wax=[(1, .35, .45), (1, .56, .06), (1, .78, .10), (1, .95, .50)]),
 'sea': dict(wall=(.10, .02, .18), low=(.20, .95, .90), high=(.06, .60, .92), rim=(.65, 1, .96), wax=[(.16, .55, .85), (.36, .16, .82), (.52, .22, .95), (.78, .55, 1)]),
 'lime': dict(wall=(.01, .11, .13), low=(1, .93, .20), high=(.72, .88, .10), rim=(1, 1, .62), wax=[(.60, .74, .10), (.02, .56, .34), (.05, .72, .42), (.45, .95, .62)])}
def ramp(v, L): v = np.asarray(v, float); q = np.array(L['wax']); return np.stack([np.interp(v, [.14, .47, .70, 1], q[:, j]) for j in range(3)], -1)
def liquid(L): a = np.clip((gy / DH), 0, 1)[..., None]; return np.array(L['high']) * (1 - a) + np.array(L['low']) * a
def wall(time, L):
    yy, xx = np.mgrid[:514, :432]; m = np.zeros((514, 432))
    for p, c in enumerate(time): m[PY[p]:PY[p] + CH, PX[p]:PX[p] + CW] = np.maximum(m[PY[p]:PY[p] + CH, PX[p]:PX[p] + CW], shape(c)[:514 - PY[p], :432 - PX[p]])
    glow = .55 * G(m, 7) + .38 * G(m, 30); base = np.array(L['wall']) * (1.15 - .55 * yy / 514)[..., None]; return base + (1 - base) * np.array(L['high']) * (glow * .62)[..., None], glow
def cover(c): # the glass: how much rim, how much shade, where the wall covers the canvas
    a = shape(c); d = edt(a > .5) - edt(a <= .5); line = np.exp(-((d - 2.2) / 1.7) ** 2); soft = .55 * np.exp(-np.clip(d - 2, 0, None) / 5.5) * (d > 0); return a, np.clip(line + soft, 0, 1)
