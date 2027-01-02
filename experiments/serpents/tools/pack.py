"""pack.py -> build/pics.npz (scales in eight steps, whole snakes for the plain clock, lines for always-on), build/ride.json (step of the scales, eyes, place of the head) and build/serpents.glow (for lib/glow.js of square-digits).
Show s of a digit is pattern s; the movie knows three parts of a pattern, a table for each of the eight skins gives them their colours."""
import sys, os; sys.argv = ['serpents-pack.py']; os.environ['FIRST'] = '0:0'; import json, struct, zlib, time; from multiprocessing import get_context; from skins import *; import rects
rects.CH, rects.CW = BH, BW; rects.B = HERE + '/build/enc-pack'; CALLS = 84; HOLE = np.array([1, 0, 1], 'float32'); KI = list(KINDS); PART = [c17(0, 15, 0), c17(15, 15, 0), c17(0, 4, 15)]; N = SHOW + LOOP
def digit(c):
    fr, ph, ey, whole = [], [], [], []
    for k in KI:
        d = Snake(c, k); real = list(KINDS[k]); T = [(i + 1) / FPS for i in range(N)]; ph.append(''.join(str(d.phase(t)) for t in T)); ey = ey or [[v for x, y in d.eyes(t) for v in (round(x), round(y))] for t in T[:SHOW]]; end = d.frame((SHOW + 5) / FPS)
        for h in (KI.index(k), KI.index(k) + 4): al = d.scales[0]; on = np.isfinite(end[..., 0]); a = np.dstack([skin(h, np.nan_to_num(end)), on]).astype('float32'); A = a[..., 3] + al * (1 - a[..., 3]); whole.append((h, np.dstack([a[..., :3] * ((1 - al) * a[..., 3] / np.maximum(A, 1e-3))[..., None], A])))
        KINDS[k] = tuple(PART[:len(real)]); fr.append(np.array([np.where(np.isnan(v), HOLE, np.nan_to_num(v)) for v in map(d.frame, T)], 'float32')); KINDS[k] = tuple(real); sc = d.scales if k == KI[0] else sc; same = max(np.abs(a - b).max() for a, b in zip(sc, d.scales)); assert same < .02, (c, k, same)
    line = np.clip(1.5 - np.abs(edt(d.m > .5) - edt(d.m <= .5) - 1.5), 0, 1); print(c, 'ready', flush=True); return c, sc, fr, ph, ey, d.end, whole, line
if __name__ == '__main__':
    t0 = time.time()
    with get_context('spawn').Pool(6) as q: R = q.map(digit, '0123456789', 1)
    print('drawn', round(time.time() - t0), 's', flush=True); u8 = lambda a: (np.clip(a, 0, 1) * 255).round().astype('uint8'); Z = {}
    for c, sc, _, _, _, _, whole, line in R: Z.update({f'scale_{c}_{k}': u8(a) for k, a in enumerate(sc)}, **{f'whole_{h}_{c}': u8(a) for h, a in whole}, **{f'line_{c}': line})
    np.savez_compressed(HERE + '/build/pics.npz', **Z); json.dump(dict(step=[r[3] for r in R], eyes=[r[4] for r in R], end=[r[5] for r in R]), open(HERE + '/build/ride.json', 'w'), separators=(',', ':')); plate = np.broadcast_to(HOLE, (BH, BW, 3)).copy()
    enc = rects.encode({f'{r[0]}{s}': dict(plate=plate, pics=r[2][s], calls=CALLS, plan=[CALLS] * (N + 9), ming=20, k=2) for r in R for s in range(4)}); print('encoded', round(time.time() - t0), 's', flush=True)
    parts = [tuple(int(v) for v in rects.step(q)) for q in PART]; used = sorted({r[4] for f in enc.values() for p in f for r in p if r[4]}); assert set(used) <= set(parts), used; cnt = np.array([[len(p) for p in enc[f'{r[0]}{s}']] for r in R for s in range(4)]); E = np.zeros((4, 4))
    for s in range(4): # three rounds of the loop: what is left over from the round before must not pile up
        for r in R:
            a = plate.copy(); f = enc[f'{r[0]}{s}']; e = []
            for i in list(range(N)) + list(range(SHOW, N)) * 2:
                for x, y, x2, y2, k in f[i]: a[y:y2, x:x2] = HOLE if k is None else np.array(k) / 255
                e.append((np.abs(a - r[2][s][i]).max(-1) > .05).mean() * 100)
            E[s] += np.array([np.mean(e[:SHOW])] + [np.mean(e[SHOW + q * LOOP:SHOW + q * LOOP + LOOP]) for q in range(3)]) / 10
        print(KI[s], 'wrong points % sliding in', E[s][0].round(2), 'gliding, round 1 2 3:', E[s][1:].round(2))
    print('most rectangles', 4 * cnt.max(), '=', round(28 + .076 * 4 * cnt.max()), 'of 62 ms; mean', round(4 * cnt.mean()))
    pieces = [struct.pack('<H', len(q)) + b''.join(bytes((x, y, x2 - 1, y2 - 1, 255 if k is None else s * 3 + parts.index(k))) for x, y, x2, y2, k in q) for r in R for s in range(4) for q in enc[f'{r[0]}{s}']]
    def table(h): v = [q for k in KI for q in (list(KINDS[k]) + [np.zeros(3)])[:3]]; return np.r_[[int(r) << 16 | int(g) << 8 | int(b) for r, g, b in np.rint(skin(h, np.array(v, 'float32')) * 255)], np.zeros(244, int)].astype('<u4').tobytes()
    j = json.dumps(dict(v=1, fps=16, show=SHOW, loop=LOOP, shows=4, hues=len(SKINS), cell=[BW, BH], digits='0123456789')).encode(); j += b' ' * (-len(j) % 4); o = np.cumsum([0] + [len(p) for p in pieces]).astype('<u4').tobytes(); b = b'GLOW' + struct.pack('<I', len(j)) + j + b''.join(map(table, range(len(SKINS)))) + o + b''.join(pieces); open(HERE + '/build/serpents.glow', 'wb').write(b); print(len(b) // 1024, 'KB, zipped', len(zlib.compress(b)) // 1024, 'KB;', round(time.time() - t0), 's')
