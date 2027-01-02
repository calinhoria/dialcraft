"""pack.py -> build/pics.npz (flower digits in every colour, petals, lines for always-on) and build/bloom.glow (the openings, for lib/glow.js of square-digits).
The movie knows only the hedge: everything that is not hedge is a hole through which the flowers show, whatever their colour. Four orders of opening for every digit."""
import sys, os; sys.argv = ['bloom-pack.py']; os.environ['FIRST'] = '0:-240'; import json, struct, zlib, time; from multiprocessing import get_context; from bloom import *; import rects
rects.CH, rects.CW = BH, BW; rects.B = HERE + '/build/enc-pack'; CALLS, SHOW, LOOP, SHOWS, LAST = 84, 60, 16, 4, 3.5; HU = list(HUES); HOLE = np.array([1, 0, 1], 'float32'); big = lambda a: cv2.resize(a.astype('float32'), (BW * S, BH * S), interpolation=cv2.INTER_CUBIC)
def digit(c): # one planting for every digit; seen on black and on white, so that flowers, hedge and shadow become one see-through picture
    d = Digit(c, 0, HU[0]); m8 = (d.m > .5).astype('uint8'); _, lab = cv2.connectedComponents(1 - m8, connectivity=4); slim = (m8 == 0) & ((lab != lab[0, 0]) | (cv2.morphologyEx(m8, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31, 31))) > 0)); gap = edt(~slim) if slim.any() else np.full(d.m.shape, 99.) # smaller blossoms around holes and narrow gaps, so that they stay open
    d.size = np.minimum(d.size, np.maximum(19, (gap[d.y.astype(int), d.x.astype(int)] + 1.5) / .55)); far = d.size * .56 + 2.5; d.x, d.y = np.clip(d.x, far, BW - far), np.clip(d.y, far, BH - far); dist = edt(d.m > .5); r = np.random.default_rng(ord(c)); hg = cv2.resize(rd('hedge'), (560, 560), interpolation=cv2.INTER_AREA); oy, ox = r.integers(0, 300, 2); hg = hg[oy:oy + BH, ox:ox + BW] * np.array([1.12, 1.18, .80]); M = big(d.m)[..., None].clip(0, 1); leaves = big(hg * np.clip(.45 + dist / 14, 0, 1)[..., None]); own = np.full((BH, BW), -1); Q = np.zeros((BH, BW)); yy, xx = np.mgrid[:BH, :BW] + .5
    for i in np.argsort(d.z): s = d.size[i] / 120; X, Y_ = xx - d.x[i], yy - d.y[i]; q = np.hypot(X, Y_) / s / outline()[np.round(np.degrees(np.arctan2(Y_, X)) + d.rot[i]).astype(int) % 360]; on = q < 1; own[on] = i; Q[on] = q[on]
    out = {}; one = np.ones(d.n)
    for h in HU:
        d.hue = h; a = []
        for bg in (0., 1.): d.base = (bg * (1 - M) + leaves * M).clip(0, 1); a.append(d.draw(one))
        al = 1 - (a[1] - a[0]).mean(-1).clip(0, 1); out[h] = np.dstack([a[0] / np.maximum(al, 1e-3)[..., None], al]).clip(0, 1)
    body = (out['white'][..., 3] > .55) | (out['white'][..., :3].max(-1) * out['white'][..., 3] > .08) | (d.m > .5); body = cv2.dilate(body.astype('uint8'), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))) > 0
    wide = np.clip(edt(body) / 12 + .42, 0, 1)[..., None]; hedge = calm(hg * wide); free = own < 0; idx = edt(free, return_distances=False, return_indices=True); near = own[idx[0], idx[1]]; frames = []
    for s in range(SHOWS): # scattered, in no direction
        r = np.random.default_rng(ord(c) * 5 + s); st = .1 + (LAST - 1) * (r.permutation(d.n) / d.n) ** .85 + r.uniform(0, .1, d.n); ln = r.uniform(.6, .9, d.n); T = np.where(free, (st + ln)[near], st[own] + ln[own] * np.clip((Q - .12) / .88, 0, 1) ** 1.25); T[~body] = 0; frames.append(np.array([np.where((T <= i / FPS)[..., None], HOLE, hedge) for i in range(SHOW)], 'float32'))
    e1 = np.clip(1.5 - np.abs(edt(body) - edt(~body) - 2.2), 0, 1); dots = np.max([np.clip(2.6 - np.hypot(xx - x, yy - y), 0, 1) for x, y in zip(d.x, d.y)], 0); EDGE = [int(v.sum()) for v in (body[0], body[-1], body[:, 0], body[:, -1])]; print(c, d.n, "blossoms, body at the edges of the box", EDGE, "size", np.ptp(np.where(body.any(1))[0]) + 1, np.ptp(np.where(body.any(0))[0]) + 1, flush=True)
    return c, out, frames, body, e1, dots
def petal(h): # a loose petal in eight turns
    a = tinted(h)[5].copy(); yy, xx = np.mgrid[:160, :160] - 80.; a[..., 3] *= np.clip((.62 - np.abs(np.arctan2(xx, -yy))) * 12, 0, 1) * np.clip((-yy - 12) / 4, 0, 1); a[..., :3] *= a[..., 3:]; o = []
    for k in range(8): A = cv2.getRotationMatrix2D((80, 42), k * 45, .9); A[:, 2] += (80 - 80, 80 - 42); q = cv2.resize(cv2.warpAffine(a, A, (160, 160))[40:120, 40:120], (22, 22), interpolation=cv2.INTER_AREA); o.append(np.dstack([q[..., :3] / np.maximum(q[..., 3:], 1e-3), q[..., 3]]))
    return o
if __name__ == '__main__':
    t0 = time.time()
    with get_context('spawn').Pool(6) as q: R = q.map(digit, '0123456789', 1)
    print('drawn', round(time.time() - t0), 's', flush=True); Z = {}
    for c, out, fr, body, e1, dots in R: Z.update({f'{h}_{c}': (out[h] * 255).round().astype('uint8') for h in HU}, **{f'line_{c}': e1, f'dots_{c}': dots, f'body_{c}': body})
    for h in HU:
        for k, a in enumerate(petal(h)): Z[f'petal_{h}_{k}'] = (a.clip(0, 1) * 255).round().astype('uint8')
    np.savez_compressed(HERE + '/build/pics.npz', **Z); plate = np.broadcast_to(HOLE, (BH, BW, 3)).copy()
    enc = rects.encode({f'{c}{s}': dict(plate=plate, pics=fr[s], calls=CALLS, plan=[CALLS] * (SHOW + 9), ming=20, k=3) for c, _, fr, *_ in R for s in range(SHOWS)}); used = sorted({r[4] for f in enc.values() for p in f for r in p if r[4]}); pinkish = [q for q in used if q[0] + q[2] > 2 * q[1] + 120]; assert not pinkish and len(used) < 255, pinkish; ix = {q: i for i, q in enumerate(used)}; cnt = np.array([[len(p) for p in enc[f'{c}{s}']] for c in '0123456789' for s in range(SHOWS)]); left = 0; err = []
    for c, _, fr, *_ in R:
        for s in range(SHOWS):
            a = plate.copy()
            for i, p in enumerate(enc[f'{c}{s}']):
                for x, y, x2, y2, k in p: a[y:y2, x:x2] = HOLE if k is None else np.array(k) / 255
                h1, h2 = (a == HOLE).all(-1), (fr[s][i] == HOLE).all(-1); err.append((h1 != h2).mean())
            left = max(left, int((~h1).sum()))
    print('colours', len(used), '; points open too early or too late, mean', round(100 * np.mean(err), 2), '%; hedge points left at the end', left); print('first picture at most', 4 * cnt[:, 0].max(), 'later', 4 * cnt[:, 1:].max(), '=', round(28 + .076 * 4 * cnt[:, 1:].max()), 'of 62 ms')
    pieces = [struct.pack('<H', len(r)) + b''.join(bytes((x, y, x2 - 1, y2 - 1, 255 if k is None else ix[k])) for x, y, x2, y2, k in r) for c in '0123456789' for s in range(SHOWS) for r in enc[f'{c}{s}'] + [[]] * LOOP]
    tab = np.r_[[r << 16 | g << 8 | b for r, g, b in used], np.zeros(256 - len(used), int)].astype('<u4').tobytes(); j = json.dumps(dict(v=1, fps=16, show=SHOW, loop=LOOP, shows=SHOWS, hues=1, cell=[BW, BH], digits='0123456789')).encode(); j += b' ' * (-len(j) % 4); o = np.cumsum([0] + [len(p) for p in pieces]).astype('<u4').tobytes(); b = b'GLOW' + struct.pack('<I', len(j)) + j + tab + o + b''.join(pieces); open(HERE + '/build/bloom.glow', 'wb').write(b); print(len(b) // 1024, 'KB, zipped', len(zlib.compress(b)) // 1024, 'KB;', round(time.time() - t0), 's')
