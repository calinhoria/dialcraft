"""pack.py -> build/puddles.glow, build/puddles.npz. A movie per digit and place ('show' 0..3 is the place): rings of drops in a puddle with the shape of the digit, drawn only where they bend the reflection. The encoder works in one mood; then every rectangle gets the mean colour of its area in every colour pair, and a colour number stands for all of them together.
The round has LOOP pictures and begins and ends with calm water: there is no beginning apart, a round closes exactly because the last picture sweeps the canvas clean."""
import sys; sys.argv = ['puddles-pack.py']
import json, struct, time, zlib, numpy as np, cv2; from multiprocessing import get_context; from scipy.ndimage import distance_transform_edt; from puddle import HERE, PAIRS, water, mask, blur; import kit; from kit import CW, CH, CELL, shape; WX, WY = 40, 150 # the piece of water that every digit shows
import screen; rects = screen.rects
cv2.setNumThreads(1); LOOP, CALLS = 96, 82; CAN = ['012', '0123456789', '012345', '0123456789']; JOBS = [(p, c) for p in range(4) for c in CAN[p]]; yy, xx = np.mgrid[:CH, :CW].astype('float32'); CITY = [water(np.random.default_rng(70), a).astype('float32') for a, _ in PAIRS]; NH = len(PAIRS); step = lambda a: np.rint(a.clip(0, 1) * 15) / 15
def waves(p, c): # the slopes of the water, picture by picture
    r = np.random.default_rng(700 + p * 10 + int(c)); m = shape(c)[CELL]; w = cv2.resize(m.astype('float32'), (CW // 2, CH // 2), interpolation=cv2.INTER_AREA) > .5; near = distance_transform_edt(~w, return_distances=False, return_indices=True); deep = np.argwhere(distance_transform_edt(w) > 5); h = np.zeros(w.shape, 'float32'); v = h.copy(); YY, XX = np.mgrid[:w.shape[0], :w.shape[1]]; at = [1 + p % 2 * 2 + p // 2, 7 + int(r.integers(0, 4)), 15 + int(r.integers(0, 5)), 27 + int(r.integers(0, 6)), 40 + int(r.integers(0, 7)), 54 + int(r.integers(0, 7)), 67 + int(r.integers(0, 6))]; D = []; old = []
    for f in at: q = [deep[r.integers(len(deep))] for _ in range(12)]; y, x = max(q, key=lambda z: min([99] + [np.hypot(*(z - o)) for o in old[-2:]])); old.append(np.array((y, x))); D.append((f, y, x, r.uniform(.85, 1.25)))
    W = np.pad(w, 1)
    for i in range(LOOP):
        for f, y, x, z in D:
            if f == i: h -= 5 * z * np.exp(-((YY - y) ** 2 + (XX - x) ** 2) / 15) * w
        for _ in range(5): q = np.pad(h, 1); lap = sum((q[s] - h) * W[s] for s in (np.s_[:-2, 1:-1], np.s_[2:, 1:-1], np.s_[1:-1, :-2], np.s_[1:-1, 2:])); v = (v + .30 * lap) * .966; h = (h + v) * w
        H = cv2.resize(blur(h[near[0], near[1]], .7), (CW, CH), interpolation=cv2.INTER_CUBIC); gy, gx = np.gradient(H); k = 1 if i < LOOP - 12 else max(0, (LOOP - 3 - i) / 9); yield gx * k, gy * k # under the asphalt the water goes on: no edge to draw there
def bend(city, x, y, gx, gy): # what the reflection looks like on that water
    lit = np.clip(-(gx * .6 + gy) * 3.4, -.55, 1)[..., None]; a = cv2.remap(city, xx + x + gx * 110, yy + y + gy * 150, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT); return np.where((np.hypot(gx, gy) < .036)[..., None], city[y:y + CH, x:x + CW], a * (1 + np.minimum(lit, 0) + 1.3 * np.maximum(lit, 0)) + np.maximum(lit, 0) ** 1.5 * .5).clip(0, 1)
def room(c): m = np.clip(shape(c)[CELL], 0, 1) > .5; return distance_transform_edt(~m) <= 3 # the digit and half of the tube around it: a rectangle may not stick out further
def trim(R, ok): # rectangles that stick out are made smaller, side by side, until they do not
    out = []
    for x, y, x2, y2, k in R:
        while k is not None and x2 - x > 0 and y2 - y > 0 and not ok[y:y2, x:x2].all(): s = [(~ok[y:y2, x]).mean(), (~ok[y:y2, x2 - 1]).mean(), (~ok[y, x:x2]).mean(), (~ok[y2 - 1, x:x2]).mean()]; i = int(np.argmax(s)); x += i == 0; x2 -= i == 1; y += i == 2; y2 -= i == 3
        if x2 > x and y2 > y: out.append((x, y, x2, y2, k))
    return out
def first(j): p, c = j; ok = room(c)[..., None]; still = CITY[0][WY:WY + CH, WX:WX + CW]; return np.array([np.where(ok, bend(CITY[0], WX, WY, *g), still) for g in waves(p, c)], 'float32')
def tint(a): # mean colour of every rectangle in every pair
    (p, c), enc = a; out = []
    for g, R in zip(waves(p, c), enc):
        F = [cv2.integral(bend(q, WX, WY, *g)) for q in CITY]; out.append([None if k is None else np.concatenate([(f[y2, x2] - f[y, x2] - f[y2, x] + f[y, x]) / ((x2 - x) * (y2 - y)) for f in F]) for x, y, x2, y2, k in R])
    return out
if __name__ == '__main__':
    t0 = time.time(); rects.CH, rects.CW = CH, CW; rects.B = HERE + '/build/enc-pack'
    with get_context('spawn').Pool(6) as pool:
        pics = pool.map(first, JOBS); print('water', round(time.time() - t0), 's', flush=True); clips = {f'{p}{c}': dict(plate=CITY[0][WY:WY + CH, WX:WX + CW], pics=list(q), calls=CALLS, ming=40, k=3, plan=[CALLS] * LOOP) for (p, c), q in zip(JOBS, pics)}; enc = rects.encode(clips); ok = {c: room(c) for c in '0123456789'}; enc = {k: [trim(R, ok[k[1]]) for R in v] for k, v in enc.items()}; print('rectangles', round(time.time() - t0), 's', flush=True); C = pool.map(tint, [(j, enc[f'{j[0]}{j[1]}']) for j in JOBS])
    S = np.array([k for c in C for f in c for k in f if k is not None], 'float32'); cv2.setRNGSeed(1); _, _, Z = cv2.kmeans(S[np.random.default_rng(1).permutation(len(S))[:60000]], 254, None, (3, 25, 1e-4), 1, cv2.KMEANS_PP_CENTERS); Q = np.rint(Z.reshape(-1, NH, 3).clip(0, 1) * 15).astype(int) * 17; z = (Z ** 2).sum(1); near = lambda a: int(np.argmin(z - 2 * Z @ a)); pieces = []; N = {}
    for c in '0123456789':
        for p in range(4):
            if (p, c) not in JOBS: pieces += [b'\0\0'] * LOOP; continue
            R, T = enc[f'{p}{c}'], C[JOBS.index((p, c))]; E = np.array([k for f in T for k in f if k is not None]).reshape(-1, NH * 3); I = iter(np.argmin(z[None] - 2 * E @ Z.T, 1)) if len(E) else iter(()); N[p, c] = []
            for i, (f, t) in enumerate(zip(R, T)): b = [bytes((x, y, x2 - 1, y2 - 1, 255 if k is None else int(next(I)))) for (x, y, x2, y2, _), k in zip(f, t)]; b = [bytes((0, 0, CW - 1, CH - 1, 255))] if i == LOOP - 1 else b; N[p, c].append(len(b)); pieces.append(struct.pack('<H', len(b)) + b''.join(b))
    top = sum(np.max([N[p, c] for c in CAN[p]], 0) for p in range(4)); left = [len(enc[f'{p}{c}'][LOOP - 1]) for p, c in JOBS]; tab = b''.join(np.r_[[int(r) << 16 | int(g) << 8 | int(b) for r, g, b in Q[:, h]], np.zeros(256 - len(Q), int)].astype('<u4').tobytes() for h in range(NH)); j = json.dumps(dict(v=1, fps=16, show=0, loop=LOOP, shows=4, hues=NH, cell=[CW, CH], digits='0123456789')).encode(); j += b' ' * (-len(j) % 4); o = np.cumsum([0] + [len(p) for p in pieces]).astype('<u4').tobytes(); b = b'GLOW' + struct.pack('<I', len(j)) + j + tab + o + b''.join(pieces); open(HERE + '/build/puddles.glow', 'wb').write(b); print(len(b) // 1024, 'KB, zipped', len(zlib.compress(b)) // 1024, 'KB; heaviest picture any time can have', top.max(), '=', round(28 + .076 * top.max()), 'of 62 ms, mean', round(np.mean([np.mean(v) for v in N.values()]) * 4), '; left over in the last picture at most', max(left), ';', round(time.time() - t0), 's')
