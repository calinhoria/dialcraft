"""pack.py -> build/pics.npz (paper digits in every colour, their shadows, lines for always-on) and build/popup.glow (the four folds of every digit, for lib/glow.js of square-digits).
The movie knows only light: 11 brightnesses of the front of the paper, the pale back and the shadow; every paper has a table that gives them its own colours. The last picture sweeps the canvas clean: then the sharp paper shows."""
import sys, os; sys.argv = ['popup-pack.py']; os.environ['FIRST'] = '0:0'; import json, struct, zlib, time; from multiprocessing import get_context; from popup import *; import rects
rects.CH, rects.CW = BH, BW; rects.B = HERE + '/build/enc-pack'; CALLS, LOOP, END = 84, 16, round(DONE * FPS); HU = list(HUES); HOLE = np.array([1, 0, 1], 'float32')
def sym(li, back): n = np.round(li * 14); o = np.zeros(n.shape + (3,), 'float32'); o[..., 1] = np.where(back, 15 + n.clip(-4, 0), 10 + n) / 15; o[..., 0] = back; o[..., 2] = ~np.asarray(back, bool); return o # front (0, 4..14, 15), back (15, 11..15, 0)
def real(q, h): # a colour of the movie on paper h
    if q == tuple(int(v) for v in rects.step(SHADE)): return q
    b = q[0] == 255; d = Paper.__new__(Paper); d.col = HUES[h]; return tuple(int(v) for v in np.rint(d.tint(np.array((q[1] // 17 - (15 if b else 10)) / 14), np.array(b)).clip(0, 1) * 255))
def digit(c):
    P = {h: Paper(c, h) for h in HU}; d = P['white']; d.tint = sym; fr = [np.array([np.where(np.isnan(v), HOLE, np.nan_to_num(v)) for v in (d.frame(k, (i + 1) / FPS) for i in range(END))], 'float32') for k in KINDS]
    both = (d.m > .5) | d.tab; e1 = np.clip(1.5 - np.abs(edt(both) - edt(~both) - 1.5), 0, 1); yy, xx = np.mgrid[:BH, :BW]; crease = np.zeros((BH, BW))
    for j in range(1, 6): y = round(d.bot - j * DH / 6); crease[y] = ((xx[y] % 12) < 6) * (edt(d.m > .5)[y] > 4)
    return c, {h: P[h].full for h in HU}, d.soft, fr, e1, crease, int((d.m > .5).sum())
if __name__ == '__main__':
    t0 = time.time()
    with get_context('spawn').Pool(6) as q: R = q.map(digit, '0123456789', 1)
    print('drawn', round(time.time() - t0), 's', flush=True); u8 = lambda a: (a.clip(0, 1) * 255).round().astype('uint8'); Z = {}
    for c, out, soft, _, e1, cr, _ in R: Z.update({f'{h}_{c}': u8(out[h]) for h in HU}, **{f'line_{c}': e1, f'crease_{c}': cr}, **{f'shade_{c}_{k}': u8(np.dstack([np.broadcast_to(SHADE * .5, (BH, BW, 3)), soft * (k + 1) / 4])) for k in range(3)})
    np.savez_compressed(HERE + '/build/pics.npz', **Z); plate = np.broadcast_to(HOLE, (BH, BW, 3)).copy(); K = len(KINDS)
    enc = rects.encode({f'{r[0]}{s}': dict(plate=plate, pics=r[3][s], calls=CALLS, plan=[CALLS] * (END + 9), ming=20, k=2) for r in R for s in range(K)}); used = sorted({r[4] for f in enc.values() for p in f for r in p if r[4]}); dark = tuple(int(v) for v in rects.step(SHADE)); assert all(q == dark or (q[0], q[2]) in ((0, 255), (255, 0)) for q in used), used; ix = {q: i for i, q in enumerate(used)}; cnt = np.array([[len(p) for p in enc[f'{r[0]}{s}']] for r in R for s in range(K)]).reshape(10, K, -1)
    for s, k in enumerate(KINDS):
        E = []; L = []
        for r in R:
            a = plate.copy(); e = []
            for i, p in enumerate(enc[f'{r[0]}{s}']):
                for x, y, x2, y2, q in p: a[y:y2, x:x2] = HOLE if q is None else np.array(q) / 255
                e.append(((a == HOLE).all(-1) != (r[3][s][i] == HOLE).all(-1)).mean() * 100)
            E.append(e); L.append((np.abs(a - r[3][s][-1]).max(-1) > .01).mean() * 100)
        E = np.array(E); print(f'{k:7s} outline wrong: mean {E.mean():.2f} %, worst picture {E.max():.1f} % (digit {E.max(1).argmax()}); last picture wrong at most {max(L):.2f} %')
    print('colours', len(used), '; most rectangles', 4 * cnt.max(), '=', round(28 + .076 * 4 * cnt.max()), 'of 62 ms; mean', round(4 * cnt.mean()))
    wipe = struct.pack('<H', 1) + bytes((0, 0, BW - 1, BH - 1, 255)); pieces = []
    for r in R:
        for s in range(K): pieces += [struct.pack('<H', len(q)) + b''.join(bytes((x, y, x2 - 1, y2 - 1, 255 if k is None else ix[k])) for x, y, x2, y2, k in q) for q in enc[f'{r[0]}{s}']] + [wipe] + [b'\0\0'] * LOOP
    table = lambda h: np.r_[[r << 16 | g << 8 | b for r, g, b in (real(q, h) for q in used)], np.zeros(256 - len(used), int)].astype('<u4').tobytes()
    j = json.dumps(dict(v=1, fps=16, show=END + 1, loop=LOOP, shows=K, hues=len(HU), cell=[BW, BH], digits='0123456789')).encode(); j += b' ' * (-len(j) % 4); o = np.cumsum([0] + [len(p) for p in pieces]).astype('<u4').tobytes(); b = b'GLOW' + struct.pack('<I', len(j)) + j + b''.join(map(table, HU)) + o + b''.join(pieces); open(HERE + '/build/popup.glow', 'wb').write(b); print(len(b) // 1024, 'KB, zipped', len(zlib.compress(b)) // 1024, 'KB;', round(time.time() - t0), 's')
