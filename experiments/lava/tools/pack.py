"""pack.py -> build/lava.glow: the wax of every digit as rectangles, three movies of 0 1 2 and two of 3-9 (so the same digit twice on the screen does not move in step), for lib/glow.js of square-digits.
The encoder works in plain colours: red and green = how thick the wax is, blue = how dark the lamp still is; the tables turn that into the colours of each look."""
import sys, os; sys.argv = ['lava-pack.py']; os.environ['FIRST'] = '0:0'; import json, struct, zlib, time; from multiprocessing import get_context; from lava import *; import rects
CALLS, LEVELS, SHOWS = int(os.environ.get('CALLS', 84)), 6, 3; rects.B = HERE + '/build/enc-pack'; WAYS3 = {c: list(range(3 if c in '012' else 2)) for c in '0123456789'}; JOBS = [(c, s) for c in WAYS3 for s in WAYS3[c]]
PAD = 4; CUT = (X0 - PAD, Y0 - PAD, X0 + DW + PAD, Y0 + DH + PAD) # the canvas: the box of the digit and a little; the glass picture covers all of it outside the digit
def draw(j):
    c, s = j; B = balls(c, s); far = edt(shape(c) < .5) > 4; o = np.zeros((N, CH, CW, 3), 'uint8')
    for i in range(N): v, k = wax(c, s, i, B), np.rint(dark(i) * 6) / 6; v = np.where(far, 0, np.where(v < .17, 0, .3 + .7 * np.rint(np.clip((v - .3) / .7, 0, 1) * (LEVELS - 1)) / (LEVELS - 1))); o[i] = np.stack([v, v, k], -1) * 255
    return o
def real(v, d, L): # one colour of the encoder in a look
    k = min(1, v / .2); q = liquid(L)[Y0:Y0 + DH, 0].mean(0) * (1 - k) + ramp(v, L) * k; return q * (1 - .8 * d)
if __name__ == '__main__':
    t0 = time.time()
    with get_context('spawn').Pool(6) as q: P = dict(zip(JOBS, q.map(draw, JOBS, 1)))
    step = {j: np.abs(a[SHOW].astype(int) - a[N - 1]).mean() for j, a in P.items()}; near = {j: np.abs(a[SHOW + 1].astype(int) - a[SHOW]).mean() for j, a in P.items()}; print('drawn', round(time.time() - t0), 's; the seam of the loop against an ordinary step:', round(np.mean(list(step.values())), 2), round(np.mean(list(near.values())), 2), flush=True)
    enc = rects.encode({f'{c}_{s}': dict(plate=np.zeros((CH, CW, 3), 'float32'), pics=(a.astype('float32') / 255 for a in P[c, s]), calls=CALLS, plan=[CALLS] * (N + 8), ming=20, k=3) for c, s in JOBS}); used = sorted({r[4] for f in enc.values() for p in f for r in p if r[4]}); VD = [((3 * a + 5 * b) / 2040, d / 255) for a, b, d in used]; hole = {q for q, (v, d) in zip(used, VD) if v < .1 and d < .08}; used = [q for q in used if q not in hole]; VD = [((3 * a + 5 * b) / 2040, d / 255) for a, b, d in used]; ix = {q: i for i, q in enumerate(used)}; assert len(used) < 255; err, out, most = [], {}, 0; edt_in = {c: shape(c) > .02 for c in WAYS3}
    for c, s in JOBS:
        a = np.zeros((CH, CW, 3), 'uint8'); m = shape(c) > .5; fr = []
        for f in enc[f'{c}_{s}']:
            r = []
            for x, y, x2, y2, k in f:
                x, y, x2, y2 = max(x, CUT[0]), max(y, CUT[1]), min(x2, CUT[2]), min(y2, CUT[3])
                if x >= x2 or y >= y2 or not edt_in[c][y:y2, x:x2].any(): continue # nothing of it would be seen
                r.append((x - CUT[0], y - CUT[1], x2 - 1 - CUT[0], y2 - 1 - CUT[1], 255 if k is None or k in hole else ix[k]))
            fr.append(r)
        for i in list(range(N)) + list(range(SHOW, N)) * 2:
            for x, y, x2, y2, k in fr[i]: a[y + CUT[1]:y2 + 1 + CUT[1], x + CUT[0]:x2 + 1 + CUT[0]] = 0 if k == 255 else used[k]
            err.append((len(out), i, np.abs(a[m].astype(int) - P[c, s][i][m]).mean()))
        out[c, s] = fr; most = max(most, max(map(len, fr)))
    e = np.array(err)[:, 2].reshape(len(JOBS), -1); print('colours', len(used), '; mean error of 255: waking', e[:, :SHOW].mean().round(1), 'loop', e[:, SHOW:N].mean().round(1), 'third round', e[:, N + LOOP:].mean().round(1))
    pieces = [struct.pack('<H', len(r)) + b''.join(bytes(q) for q in r) for c in WAYS3 for s in range(SHOWS) for r in out.get((c, s), [[]] * N)]; tab = b''.join(np.r_[[int(r) * 17 << 16 | int(g) * 17 << 8 | int(b) * 17 for r, g, b in np.rint(np.array([real(v, d, L) for v, d in VD]).clip(0, 1) * 15).astype(int)], np.zeros(256 - len(used), int)].astype('<u4').tobytes() for L in LOOKS.values())
    j = json.dumps(dict(v=1, fps=16, show=SHOW, loop=LOOP, shows=SHOWS, hues=len(LOOKS), cell=[DW + 2 * PAD, DH + 2 * PAD], digits='0123456789')).encode(); j += b' ' * (-len(j) % 4); o = np.cumsum([0] + [len(p) for p in pieces]).astype('<u4').tobytes(); b = b'GLOW' + struct.pack('<I', len(j)) + j + tab + o + b''.join(pieces); open(HERE + '/build/lava.glow', 'wb').write(b); print('at most', 4 * most, 'rectangles a picture =', round(28 + .076 * 4 * most), 'of 62 ms;', len(b) // 1024, 'KB, zipped', len(zlib.compress(b)) // 1024, 'KB;', round(time.time() - t0), 's')
