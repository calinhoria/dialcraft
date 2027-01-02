"""pack.py [place+digit ...] -> build/balloons.bin, build/enc.npz (the rectangles, for look.py)
A movie for every digit at every place (29), cut into tiles; the encoder works in colours that lie far apart (balloon, print, string, wall), then every colour number gets its place in a table for each foil colour, plain and printed.
balloons.bin: 'GLOW', length of the settings, settings (JSON), colour tables (256 x 32 bit each), places of the pieces (32 bit), pieces: number of rectangles (16 bit), then x1 y1 x2 y2 colour (bytes, ends counted in; 255: hole). Order: digit, tile, picture."""
import sys; ASK = sys.argv[1:]; sys.argv = ['balloons-pack.py']
import json, struct, time, zlib, os, numpy as np; from multiprocessing import get_context; import balloon; from balloon import *; import rects
TOTAL, MOST, FLOAT = 372, 180, 78; rects.CH, rects.CW = CH, CW; rects.B = HERE + '/build/enc-pack'; OUT = HERE + '/build/cells/'; NT = len(TILES); TABLES = [(h, d) for h in HUES for d in (False, True)]
def job(j):
    for k, a in tiles(*j).items(): np.save(OUT + f'{k}_{j[1]}', (a.clip(0, 1) * 255).round().astype('uint8'))
def limits(): # most rectangles of every tile in every picture: they go where balloons move
    w = np.zeros((NT, N + 8)); body = np.zeros((4, N + 8))
    for p in range(4):
        for i in range(N + 8):
            q = pose(p, i, PY + DH, PX + 80); t = i / 16 - START[p]; top, low = q['y'] - q['sc'] * DH, q['y'] + 12
            if t <= 0 or top > 514: continue
            body[p, i] = (.55 + .45 * q['sc']) if t < RISE[p] + .1 else .45 + .5 * max(0, 1 - (t - RISE[p]) / .6)
            for k, (pp, off) in enumerate(TILES):
                if pp == p: a = Y[p] + off; w[k, i] = max(0, min(low, a + CH, 514) - max(top, a)) / (low - top)
    share = np.minimum(MOST, TOTAL * body / np.maximum(1e-6, body.sum(0))); L = np.zeros((NT, N + 8), int)
    for k, (p, off) in enumerate(TILES):
        back = np.max([np.r_[np.zeros(j), w[k][:N + 8 - j]] for j in range(1, 7)], 0) * .22 # a balloon that has just left: what it leaves behind is wiped
        v = np.maximum(w[k], back); al = sum(np.maximum(w[m], np.max([np.r_[np.zeros(j), w[m][:N + 8 - j]] for j in range(1, 7)], 0) * .22) for m in range(NT) if TILES[m][0] == p); L[k] = np.ceil(share[p] * v / np.maximum(al, 1e-6)).astype(int) + 2
    for p in range(4): L[HOME[p], SHOW:] = FLOAT
    return L
def weak(near, n): return near >= n # mostly wall: a hole
def table(used): # the nearest mixture in the colours of the encoder, then the same mixture in the real ones
    I = np.linspace(0, 1, 90); al = np.linspace(.14, .86, 6)
    def mixes(L): r, d = ramp(I, L.k), dotted(I, L.dot); b = np.stack([L.cord]); return np.concatenate([r, d, b] + [a * d[::6] + (1 - a) * r[::6] for a in al] + [a * r[::4] + (1 - a) * L.u for a in al[3:]] + [a * d[::6] + (1 - a) * L.u for a in al[3:]] + [a * b + (1 - a) * L.u for a in al[2:]] + [L.u[None]] + [a * r[::4] + (1 - a) * L.u for a in al[:3]] + [a * d[::6] + (1 - a) * L.u for a in al[:3]] + [a * b + (1 - a) * L.u for a in al[:2]])
    def real(h, pr): L = look(h, pr); L.dot_plain = not pr; return L
    ref = mixes(REF); w = np.array([3, 5, 2]) ** .5; near = np.array([int((((ref - np.array(q) / 255.) * w) ** 2).sum(1).argmin()) for q in used]); out = []
    for h, pr in TABLES:
        L = look(h, pr); n = near
        if not pr: m = mixes(L); nd = len(ramp(I, L.k)); m[nd:2 * nd] = ramp(I, L.k); q = 2 * nd + 1; nd6 = len(I[::6]); m[q:q + 6 * nd6] = np.tile(ramp(I[::6], L.k), (6, 1))
        else: m = mixes(L)
        out.append(np.rint(m[n] * 15).astype(int) * 17)
    first = len(mixes(REF)) - (1 + 3 * len(I[::4]) + 3 * len(I[::6]) + 2); return out, {i for i, q in enumerate(near) if q >= first}
def sweep(fr, want, most=10): # paints along and wipes what is left standing outside the balloon
    a = np.full((CH, CW), 255); out = []; u = np.rint(REF.u * 255)
    for i, R in enumerate(fr):
        R = list(R)
        for x, y, x2, y2, k in R: a[y:y2, x:x2] = k
        w = want[i if i < len(want) else len(want) - 1]; on = cv2.dilate((np.abs(w - u).max(-1) > 24).astype('uint8'), np.ones((3, 3))) > 0; bad = (a != 255) & ~on; n, lab, st, _ = cv2.connectedComponentsWithStats(bad.astype('uint8'), connectivity=4); room = most
        for c in sorted(range(1, n), key=lambda c: -st[c][4]):
            if room <= 0 or st[c][4] < 3: break
            left = lab == c
            while room > 0 and left.sum() > 2:
                ys, xs = np.nonzero(left); b = [xs.min(), ys.min(), xs.max() + 1, ys.max() + 1]
                while on[b[1]:b[3], b[0]:b[2]].any(): o = on[b[1]:b[3], b[0]:b[2]]; f = [o[:, 0].mean(), o[0].mean(), o[:, -1].mean(), o[-1].mean()]; j = int(np.argmax(f)); b[j] += 1 if j < 2 else -1
                if b[2] <= b[0] or b[3] <= b[1] or not left[b[1]:b[3], b[0]:b[2]].any(): break
                R.append((*map(int, b), 255)); a[b[1]:b[3], b[0]:b[2]] = 255; left[b[1]:b[3], b[0]:b[2]] = False; room -= 1
        out.append(R)
    return out
def play(fr, h=CH, rounds=2): # paints the rectangles as the player does; 255 or -1 where the wall shows
    a = np.full((h, CW), -1); out = []
    for i in list(range(N)) + list(range(SHOW, N)) * (rounds - 1):
        for x, y, x2, y2, k in fr[i]: a[y:y2, x:x2] = k
        out.append(a.copy())
    return out
if __name__ == '__main__':
    t0 = time.time(); os.makedirs(OUT, exist_ok=True); J = [(int(a[0]), a[1]) for a in ASK] or JOBS
    with get_context('spawn').Pool(7) as q: q.map(job, J if os.environ.get('DRAW', '1') == '1' else [], 1)
    print('drawn', round(time.time() - t0), 's', flush=True); L = limits(); plate = np.broadcast_to(REF.u.astype('float32'), (CH, CW, 3)); KEYS = [(k, c) for p, c in J for k in range(NT) if TILES[k][0] == p]
    def pics(k, c): a = np.load(OUT + f'{k}_{c}.npy'); return (q.astype('float32') / 255 for q in (a if k in HOME else a[:SHOW]))
    enc = rects.encode({f'{k}_{c}': dict(plate=plate, pics=pics(k, c), calls=MOST, ming=40, k=3, plan=L[k]) for k, c in KEYS}); used = sorted({r[4] for f in enc.values() for p in f for r in p if r[4]}); ix = {q: i for i, q in enumerate(used)}; assert len(used) <= 255; T, thin = table(used); cut = {}; print(len(thin), 'colours are mostly wall')
    for n, f in enc.items():
        k = int(n.split('_')[0]); h = min(CH, H[TILES[k][0]] - TILES[k][1]); cut[n] = [[(x, y, x2, min(h, y2), 255 if c is None or ix[c] in thin else ix[c]) for x, y, x2, y2, c in r if y < h] for r in f] + [[]] * (N - len(f))
    enc = {n: sweep(f, np.load(OUT + n + '.npy').astype(int)) for n, f in cut.items()}; cnt = {n: np.array([len(r) for r in f]) for n, f in enc.items()}; np.savez_compressed(HERE + '/build/enc.npz', T=np.array(T), **{k: np.array([(i, *r) for i, f in enumerate(v) for r in f] or np.zeros((0, 6), int)) for k, v in enc.items()}); ref = np.r_[np.array(used), np.zeros((256 - len(used), 3), int)]; ref[255] = np.rint(REF.u * 255)
    for p, c in J:
        n = f'{HOME[p]}_{c}'; want = np.load(OUT + n + '.npy'); pl = play(enc[n]); err = [np.abs(ref[a] - want[i if i < N else i - LOOP].astype(int)).mean() for i, a in enumerate(pl)]; print(p, c, 'mean error of 255: coming', round(np.mean(err[1:SHOW]), 1), 'floating', round(np.mean(err[SHOW:N]), 1), 'second round', round(np.mean(err[N:]), 1))
    place = lambda p, c: sum(cnt[f'{k}_{c}'] for k in range(NT) if TILES[k][0] == p); S = {j: place(*j) for j in J}; print('rectangles of one digit at most', max(v[:SHOW].max() for v in S.values()), 'floating', max(v[SHOW:].max() for v in S.values()))
    if ASK: sys.exit()
    pieces = [struct.pack('<H', len(r)) + b''.join(bytes((x, y, x2 - 1, y2 - 1, k)) for x, y, x2, y2, k in r) for c in '0123456789' for k in range(NT) for r in enc.get(f'{k}_{c}', [[]] * N)]; tab = b''.join(np.r_[[int(r) << 16 | int(g) << 8 | int(b) for r, g, b in t], np.zeros(256 - len(used), int)].astype('<u4').tobytes() for t in T)
    j = json.dumps(dict(v=1, fps=16, show=SHOW, loop=LOOP, tiles=TILES, tables=len(T), digits='0123456789', lead=[int(16 * v) for v in START])).encode(); j += b' ' * (-len(j) % 4); o = np.cumsum([0] + [len(p) for p in pieces]).astype('<u4').tobytes(); b = b'GLOW' + struct.pack('<I', len(j)) + j + tab + o + b''.join(pieces); open(HERE + '/build/balloons.bin', 'wb').write(b)
    top = sum(np.max([S[p, c] for c in CAN[p]], 0) for p in range(4)); alone = max(v[:SHOW].max() for v in S.values()) + 3 * max(v[SHOW:].max() for v in S.values()); ms = lambda n: f'{n} = {round(28 + .076 * n)} of 62 ms'
    print(len(b) // 1024, 'KB, zipped', len(zlib.compress(b)) // 1024, 'KB; heaviest picture any time can have', ms(top.max()), '; one new digit while three float', ms(alone), ';', round(time.time() - t0), 's')
