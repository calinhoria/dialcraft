"""pack.py -> build/pics.npz (finished donuts in every glaze, sprinkles, lines for always-on), build/fall.json (where and when the sprinkles land) and build/donuts.glow (the running glaze, for lib/glow.js of square-digits).
The movie knows dough, holes and 13 brightnesses of a glaze without a colour; every glaze has a table that gives those brightnesses its own colours. Four ways for the glaze to run down every digit."""
import sys, os; sys.argv = ['donuts-pack.py']; os.environ['FIRST'] = '0:-240'; import json, struct, zlib, time; from multiprocessing import get_context; from donuts import *; import rects
rects.CH, rects.CW = BH, BW; rects.B = HERE + '/build/enc-pack'; CALLS, LOOP, SHOWS, FALL = 84, 16, 4, 5; HU = list(HUES); HUES['grey'] = (.62, .62, .62); HOLE = np.array([1, 0, 1], 'float32')
lev = lambda v: np.rint(3 + 12 * np.clip((v[..., 0] - .12) / .80, 0, 1)) # 3 .. 15
def sym(v): l = lev(v); return np.dstack([np.zeros_like(l), l / 15, np.ones_like(l)]).astype('float32')
def digit(c):
    D = {h: Donut(c, 0, h) for h in HU}; d = Donut(c, 0, 'grey'); SUM, N = np.zeros((len(HU), 16, 3)), np.zeros(16)
    for f in (lambda v: v, lambda v: v * .74, lambda v: v * .90 + .14):
        l = lev(f(d.sugar))[d.g].astype(int); N += np.bincount(l, minlength=16)
        for i, h in enumerate(HU): q = f(D[h].sugar)[d.g].clip(0, 1); SUM[i] += np.stack([np.bincount(l, q[:, k], 16) for k in range(3)], 1)
    assert all([s[:2] + s[3:4] for s in D[h].spr] and sorted((s[0], s[1], s[3]) for s in D[h].spr) == sorted((s[0], s[1], s[3]) for s in d.spr) for h in HU)
    spots = [(int(s[0]), int(s[1]), int(s[3])) for s in d.spr]; col = [''.join(str({(s[0], s[1]): s[2] for s in D[h].spr}[q[:2]]) for q in spots) for h in HU]; d.pure = d.sugar; d.tone = sym; frames, land = [], []
    for s in range(SHOWS):
        d.when = d.flow(np.random.default_rng(ord(c) * 7 + s), d.sweet, d.drips); d.__dict__.pop('w2', None); at, L = 13 + s, [0] * len(spots)
        for w, n in sorted((d.when[y, x], n) for n, (x, y, _) in enumerate(spots)): at = max(at + FALL, int(np.ceil((w + .4) * FPS))); L[n] = at # one after the other, one in the air for every digit
        for q in d.spr: q[4] = L[spots.index((q[0], q[1], q[3]))] / FPS
        land.append(L); frames.append(np.array([np.where(np.isnan(v), HOLE, np.nan_to_num(v)) for v in (d.frame(i) for i in range(SHOW))], 'float32'))
    b = d.m > .5; line = np.clip(1.5 - np.abs(edt(b) - edt(~b) - 1.5), 0, 1); print(c, len(spots), 'sprinkles, last lands at', max(map(max, land)), 'glaze ends', round(float(np.nanmax(d.when)) * FPS), flush=True); assert max(map(max, land)) < SHOW
    return c, {h: D[h].full for h in HU}, frames, spots, col, land, line, SUM, N
if __name__ == '__main__':
    t0 = time.time()
    with get_context('spawn').Pool(6) as q: R = q.map(digit, '0123456789', 1)
    print('drawn', round(time.time() - t0), 's', flush=True); u8 = lambda a: (a.clip(0, 1) * 255).round().astype('uint8'); Z = {}
    for c, out, *_, line, _, _ in R: Z.update({f'{h}_{c}': u8(out[h]) for h in HU}, **{f'line_{c}': line})
    for c in range(len(CANDY)):
        for k in range(8): Z[f'candy_{c}_{k}'] = u8(candy(c, k)[0])
    np.savez_compressed(HERE + '/build/pics.npz', **Z); json.dump(dict(spots=[r[3] for r in R], col=[[r[4][h] for r in R] for h in range(len(HU))], land=[r[5] for r in R], fall=FALL), open(HERE + '/build/fall.json', 'w'), separators=(',', ':')); plate = np.broadcast_to(HOLE, (BH, BW, 3)).copy(); SUM, N = sum(r[7] for r in R), sum(r[8] for r in R); real = [i for i in range(16) if N[i] > 20]; TAB = np.stack([np.stack([np.interp(range(16), real, SUM[h][real, k] / N[real]) for k in range(3)], 1) for h in range(len(HU))])
    enc = rects.encode({f'{r[0]}{s}': dict(plate=plate, pics=r[2][s], calls=CALLS, plan=[CALLS] * (SHOW + 9), ming=20, k=3) for r in R for s in range(SHOWS)}); used = sorted({r[4] for f in enc.values() for p in f for r in p if r[4]}); assert len(used) < 255; isg = lambda q: q[0] == 0 and q[2] == 255; odd = [q for q in used if not isg(q) and q[2] > q[0]]; assert not odd, odd; ix = {q: i for i, q in enumerate(used)}; cnt = np.array([[len(p) for p in enc[f'{r[0]}{s}']] for r in R for s in range(SHOWS)]); left = 0; err = []; wrong = []
    for r in R:
        for s in range(SHOWS):
            a = plate.copy()
            for i, p in enumerate(enc[f'{r[0]}{s}']):
                for x, y, x2, y2, k in p: a[y:y2, x:x2] = HOLE if k is None else np.array(k) / 255
                h1, h2 = (a == HOLE).all(-1), (r[2][s][i] == HOLE).all(-1); err.append((h1 != h2).mean()); g1, g2 = [(v[..., 0] == 0) & (v[..., 2] == 1) for v in (a, r[2][s][i])]; wrong.append((g1 != g2).mean())
            left = max(left, int((~h1).sum()))
    print('colours', len(used), 'of them glaze', sum(map(isg, used)), '; open too early or late, mean', round(100 * np.mean(err), 2), '%; glaze for dough or the other way', round(100 * np.mean(wrong), 2), '%; points left at the end', left); print('first picture at most', 4 * cnt[:, 0].max(), 'later', 4 * cnt[:, 1:].max(), '=', round(28 + .076 * 4 * cnt[:, 1:].max()), 'of 62 ms')
    pieces = [struct.pack('<H', len(q)) + b''.join(bytes((x, y, x2 - 1, y2 - 1, 255 if k is None else ix[k])) for x, y, x2, y2, k in q) for r in R for s in range(SHOWS) for q in enc[f'{r[0]}{s}'] + [[]] * LOOP]
    def table(h): v = [tuple(int(t) for t in np.rint(TAB[h][q[1] // 17] * 255)) if isg(q) else q for q in used]; return np.r_[[r << 16 | g << 8 | b for r, g, b in v], np.zeros(256 - len(v), int)].astype('<u4').tobytes()
    j = json.dumps(dict(v=1, fps=16, show=SHOW, loop=LOOP, shows=SHOWS, hues=len(HU), cell=[BW, BH], digits='0123456789')).encode(); j += b' ' * (-len(j) % 4); o = np.cumsum([0] + [len(p) for p in pieces]).astype('<u4').tobytes(); b = b'GLOW' + struct.pack('<I', len(j)) + j + b''.join(map(table, range(len(HU)))) + o + b''.join(pieces); open(HERE + '/build/donuts.glow', 'wb').write(b); print(len(b) // 1024, 'KB, zipped', len(zlib.compress(b)) // 1024, 'KB;', round(time.time() - t0), 's')
