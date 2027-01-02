"""Small movies as rectangles with the real encoder (core/loops/encoder/rects.c). encode(clips): {name: dict(plate, pics, calls, ming)} -> {name: [[(x, y, x2, y2, colour or None = hole)], ...]}"""
import numpy as np, os, struct, subprocess; from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); import sys; B = HERE + '/build/enc-' + os.path.basename(sys.argv[0])[:-3]; W, H = 432, 240; CH, CW = (240, 240) if os.environ.get('WIDE') else (222, 184)
WIDE = [1, 2, 3, 4, 5, 6, 8, 10, 13, 17, 23, 32, 48, 80, 160, 432]; HIGH = [1, 2, 3, 4, 5, 6, 8, 10, 13, 17, 23, 32, 48, 80, 144, 240]
step = lambda c: np.rint(np.clip(c, 0, 1) * 15).astype(int) * 17
def encode(clips, ahead=3):
    os.makedirs(B, exist_ok=True); src = open(HERE + '/../../core/loops/encoder/rects.c').read(); old = 'int lim = calls -'; assert old in src # our own copy: PLAN=90,84,... is the limit of every single picture
    src = src.replace(old, 'static int plan[4096], np_ = -1; if (np_ < 0) { np_ = 0; char *q = getenv("PLAN"); while (q && *q && np_ < 4096) { plan[np_++] = (int)strtol(q, &q, 10); if (*q == 44) q++; } } int lim = (fr < np_ ? plan[fr] : calls) -'); open(B + '/rects.c', 'w').write(src); subprocess.run(['cc', '-O3', B + '/rects.c', '-o', B + '/rects'], check=True, stderr=subprocess.DEVNULL); S = {}
    for n, c in clips.items(): u = np.rint(c['plate'] * 255); S[n] = (u, [np.where((np.abs(p * 255 - u).max(-1) < 5)[..., None], u, step(p)).astype('uint8') for p in c['pics']])
    few = np.concatenate([p[(p != u).any(-1)] for u, v in S.values() for p in v]); q, n = np.unique(few.astype(int), axis=0, return_counts=True); print('colours', len(q)); pal = [q[n.argmax()]]; d = np.full(len(q), 1e9)
    while len(pal) < min(255, len(q)): e = q - pal[-1]; d = np.minimum(d, (e ** 2 @ np.array([3, 5, 2]))); pal.append(q[(d * n ** .5).argmax()])
    pal = np.array(pal, 'uint8'); open(B + '/pal', 'wb').write(pal.tobytes())
    def one(n):
        u, v = S[n]; b = B + '/' + n; full = lambda p: np.pad(p.clip(0, 255).astype('uint8'), ((0, H - CH), (0, W - CW), (0, 0)), constant_values=255).tobytes(); open(b + '.under', 'wb').write(full(u)); open(b + '.rgb', 'wb').write(b''.join(map(full, v + [v[-1]] * ahead)))
        subprocess.run([B + '/rects', b + '.rgb', str(clips[n].get('calls', 70)), b + '.bin', b + '.out'], env=dict(os.environ, IMG=b + '.under', UNDER=b + '.under', PAL=B + '/pal', CLEAR='1', LESS=os.environ.get('FIRST', '0:-58'), K=str(min(ahead, clips[n].get('k', ahead))), MING=str(clips[n].get('ming', 60)), SNAP='1', CUT='0', PLAN=','.join(str(int(v)) for v in clips[n].get('plan', []))), check=True)
        raw = open(b + '.bin', 'rb').read(); q = 0; o = []
        while q < len(raw) and len(o) < len(v):
            k = struct.unpack_from('<H', raw, q)[0]; w = struct.unpack_from(f'<{k * 2}H', raw, q + 2); q += 2 + 4 * k; y = 0; r = []
            for j in range(0, 2 * k, 2):
                d, x = divmod(w[j], 432); y = (y + d) % 240; c = w[j + 1]
                if c >= 0xff00 or x >= CW or y >= CH: continue
                r.append((x, y, min(CW, x + WIDE[c >> 12]), min(CH, y + HIGH[c >> 8 & 15]), None if c & 255 == 255 else tuple(int(t) for t in pal[c & 255])))
            o.append(r)
        os.remove(b + '.rgb'); return o
    with ThreadPoolExecutor(6) as ex: return dict(zip(S, ex.map(one, S)))
