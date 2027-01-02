"""pack.py -> build/mirrors.glow (format of square-digits/tools/pack.py), build/lay.npz (joints and bevels for face.py), build/proof.png
One rectangle is one mirror. 'show' 0..3 is the place on the screen: there the same lights come from elsewhere. One colour table for every light mood: a colour number stands for 'so much silver, so much of lamp 1..4, so much flash'.
Two rings of lamps circle against each other and look the same after half a turn: LOOP pictures. The last pictures of the loop lead back to its first state, mirror by mirror."""
import sys; sys.argv = ['mirrors-pack.py']
import json, struct, time, zlib, numpy as np, cv2; from mirrors import SETS, PITCH, HERE, PLACE, e, blur, shape; from digits import X0, Y0, DW, DH; from PIL import Image
t0 = time.time(); PAD = 4; CW, CH = DW + 2 * PAD, DH + 2 * PAD; SHOW, LOOP, TOTAL = 40, 64, 338; N = SHOW + LOOP; CAN = ['012', '0123456789', '012345', '0123456789']; JOBS = [(p, c) for p in range(4) for c in CAN[p]]; yy, xx = np.mgrid[:CH, :CW].astype('float32'); CO = np.array(SETS)
AT = [(x + X0 - PAD, y + Y0 - PAD) for x, y in PLACE]
def lay(c): # the mirrors of a digit: rectangle, direction, place; what lies on top of them
    m = shape(c)[Y0 - PAD:Y0 - PAD + CH, X0 - PAD:X0 - PAD + CW].astype('float32'); u = np.zeros_like(m); i = (m > .5)[1:-1, 1:-1]
    for _ in range(900): u[1:-1, 1:-1] = ((u[:-2, 1:-1] + u[2:, 1:-1] + u[1:-1, :-2] + u[1:-1, 2:]) * .25 + .25) * i
    h = blur(np.sqrt(u * 2.2), 2); gy, gx = np.gradient(h); nz = 1 / np.sqrt(gx ** 2 + gy ** 2 + 1); nx, ny = -gx * nz, -gy * nz; U, V = (xx + 6 * nx) / PITCH + .1, (yy + 6 * ny) / PITCH + .1; iu, iv = np.floor(U).astype(int), np.floor(V).astype(int); wide = cv2.dilate(m, np.ones((3, 3))) > .5; fu, fv = U - iu, V - iv
    joint = np.clip(1.35 - np.minimum(np.minimum(fu, 1 - fu), np.minimum(fv, 1 - fv)) * PITCH, 0, 1); light = np.clip(.30 - np.minimum(fu, fv), 0, .2) - np.clip(.30 - np.minimum(1 - fu, 1 - fv), 0, .2); K = iv * 1000 + iu; T = []; spill = np.zeros_like(m)
    for k in np.unique(K[wide]):
        q = (K == k) & wide; y, x = np.nonzero(q)
        if len(x) < 6: continue
        b = [int(np.percentile(x, 3)), int(np.percentile(y, 3)), int(np.percentile(x, 97)), int(np.percentile(y, 97))]; T.append(b + [nx[q].mean(), ny[q].mean(), x.mean(), y.mean()]); spill[b[1]:b[3] + 1, b[0]:b[2] + 1] = 1
    return np.array(T), m, joint, light, spill, h
LAY = {c: lay(c) for c in '0123456789'}; np.savez_compressed(HERE + '/build/lay.npz', **{f'{n}{c}': v for c, l in LAY.items() for n, v in zip(('t', 'm', 'j', 'l', 's', 'h'), l)})
RING = [(k * np.pi / 2 + .3, [-.45, .30][k % 2], k % 2, 1) for k in range(4)] + [(k * np.pi / 2 + .9, [.05, -.15][k % 2], 2 + k % 2, -1) for k in range(4)] # angle, height, lamp colour, way round
def movie(p, c): # colours in every mood: (N, mirrors, moods, 3); the wave begins at picture
    T = LAY[c][0]; n = len(T); r = np.random.default_rng(100 + int(c)); own = r.uniform(-.13, .13, n); x, y = T[:, 6] + AT[p][0], T[:, 7] + AT[p][1]; nx, ny = T[:, 4] * .62 + (x - 216) / 216 * .42 + r.normal(0, .13, n), T[:, 5] * .62 + (y - 250) / 257 * .42 + r.normal(0, .13, n); l = np.maximum(1, np.hypot(nx, ny) / .97); nx, ny = nx / l, ny / l; nz = np.sqrt(1 - nx ** 2 - ny ** 2); R = np.stack([2 * nz * nx, 2 * nz * ny, 2 * nz ** 2 - 1], 1)
    silver = np.clip(.68 - .20 * R[:, 1] + .10 * R[:, 0] + own * 1.2, .42, .95)[:, None, None] * np.array([.92, .96, 1.06]); dim = (.25 + .35 * own)[:, None, None] * np.array([.9, .95, 1.15]); delay = .05 + .95 * (x * .55 + y * .85) / 640; out = []
    for i in range(N):
        t = i / 16; s = min(t, SHOW / 16); th = np.pi * t / (LOOP / 16) + 1.9 * (1 - np.exp(-1.6 * s) * (1 - e(s / (SHOW / 16)))); a = np.broadcast_to(silver, (n, len(CO), 3)).copy(); flash = np.zeros(n)
        for ph, h, k, w in RING: q = np.sqrt(1 - h * h); d = R @ np.array([np.sin(ph + w * th) * q, h, np.cos(ph + w * th) * q]); g = np.exp(7 * (d - 1))[:, None, None]; a = a * (1 - .78 * g) + CO[None, :, k] * g * 1.08; flash += np.exp(90 * (d - 1))
        a = a + np.clip(flash, 0, 1)[:, None, None] * 1.1; on = e((t - delay) / .22)[:, None, None]; front = (np.exp(-((t - delay - .16) / .09) ** 2) * (.55 + 2 * np.abs(own)) * (t > delay))[:, None, None]; out.append(np.clip(dim * (1 - on) + a * on + front * (.35 + .65 * CO[None, :, (p + 1) % 4]) * 1.3, 0, 1))
    return np.array(out, 'float32'), int(np.floor(delay.min() * 16))
RAW = {k: movie(*k) for k in JOBS}; S = np.concatenate([v[0][::5].reshape(-1, len(CO) * 3) for v in RAW.values()]); S = S[np.random.default_rng(1).permutation(len(S))[:60000]]; cv2.setRNGSeed(1)
_, _, Z = cv2.kmeans(S, 250, None, (3, 25, 1e-4), 1, cv2.KMEANS_PP_CENTERS); Q = np.rint(Z.reshape(-1, len(CO), 3).clip(0, 1) * 15).astype(int); bright = Q.min((1, 2)) + Q.mean((1, 2)) / 99; o = np.argsort(bright); Q = Q[o]; Z = Z[o]; WHITE = int((Q.min((1, 2)) < 13).sum()); FAR = np.abs(Q[:, None] - Q[None]).sum(3).max(2)
def near(a): a = a.reshape(-1, Z.shape[1]); z = (Z ** 2).sum(1); return np.concatenate([np.argmin(z - 2 * b @ Z.T, 1) for b in np.array_split(a, 1 + len(a) // 50000)])
IX = {k: near(v[0]).reshape(N, -1) for k, v in RAW.items()}; LEAD = [min(RAW[p, c][1] for c in CAN[p]) for p in range(4)]; print('movies', len(IX), 'colours', len(Q), 'white from', WHITE, 'waves begin at', LEAD, round(time.time() - t0), 's', flush=True)
def paint(ix, lim): # picture by picture the mirrors that are most wrong
    r = np.random.default_rng(3); last = np.full(ix.shape[1], -1); out = []; home = None; lag = []
    for i in range(N):
        if i == SHOW: home = last.copy()
        left = N - i; want = home if home is not None and left <= 9 else ix[i]; d = np.where(last < 0, 999, FAR[want, np.maximum(last, 0)]) + r.random(len(want)) * .5; must = (want != last) & ((d >= 2) | (left <= 9 and home is not None)); q = np.nonzero(must)[0]; q = q[np.argsort(-d[q])]; cap = len(q) if i == 0 or left == 1 else lim[i] if left > 9 else max(lim[i] // 2, int(np.ceil(len(q) / left))); q = q[:cap]; q = q[r.permutation(len(q))]; out.append([(j, want[j]) for j in q]); last[q] = want[q]; lag.append(FAR[ix[i], last].mean())
    assert (last == home).all(); return out, lag
free = {k: np.array([len(f) for f in paint(v, [999] * N)[0]]) for k, v in IX.items()}; need = np.array([np.mean([free[p, c] for c in CAN[p]], 0) for p in range(4)]) + 6; L = np.floor(TOTAL * need / need.sum(0)).astype(int); P = {k: paint(v, L[k[0]]) for k, v in IX.items()}; cnt = {k: np.array([len(f) for f in v[0]]) for k, v in P.items()}; top = sum(np.max([cnt[p, c] for c in CAN[p]], 0) for p in range(4))
print('mean error of a mirror, of 45: while the wave runs', round(np.mean([np.mean(v[1][4:24]) for v in P.values()]), 1), 'later', round(np.mean([np.mean(v[1][30:]) for v in P.values()]), 1)); print('heaviest picture any time can have: first', top[0], 'later', top[1:].max(), '=', round(28 + .076 * top[1:].max()), 'of 62 ms, in the loop at most', top[SHOW:].max())
pieces = []
for c in '0123456789':
    B = LAY[c][0][:, :4].astype(int)
    for p in range(4): f = P.get((p, c)); pieces += [struct.pack('<H', len(q)) + b''.join(bytes((*B[j], k)) for j, k in q) for q in f[0]] if f else [b'\0\0'] * N
tab = b''.join(np.r_[[int(r) * 17 << 16 | int(g) * 17 << 8 | int(b) * 17 for r, g, b in Q[:, h]], np.zeros(256 - len(Q), int)].astype('<u4').tobytes() for h in range(len(CO))); size = [max(sum(map(len, pieces[(int(c) * 4 + p) * N:(int(c) * 4 + p + 1) * N])) for c in CAN[p]) for p in range(4)]
j = json.dumps(dict(v=1, fps=16, show=SHOW, loop=LOOP, shows=4, hues=len(CO), cell=[CW, CH], digits='0123456789', white=WHITE)).encode(); j += b' ' * (-len(j) % 4); o = np.cumsum([0] + [len(p) for p in pieces]).astype('<u4').tobytes(); b = b'GLOW' + struct.pack('<I', len(j)) + j + tab + o + b''.join(pieces); open(HERE + '/build/mirrors.glow', 'wb').write(b); json.dump(dict(at=AT, cell=[CW, CH], lead=LEAD, pad=PAD), open(HERE + '/build/pack.json', 'w')); print(len(b) // 1024, 'KB, zipped', len(zlib.compress(b)) // 1024, 'KB; in memory at most', sum(size) // 1024, 'KB;', round(time.time() - t0), 's')
