"""Living digits: pictures + movies of every digit -> one .loop file whose variable is the digit. Knows nothing about fire.
encode(out, clips, cell, calls, **settings); clips: { '0': dict(plate, arrive, branches) }, plate (h, w, 3), arrive and branches: pictures like it, 0..1.
'arrive' starts on the bare plate and ends on the hub, every branch starts after the hub and ends on it. Settings of the file besides those of docs/LOOPS.md:
digits: { '0': { first: number of its first piece, arrive: branch, next: [branches] } }, cell: [width, height] in points, rows: height in rows of the grid, at: bytes of the pieces of each digit."""
import numpy as np, os, json, struct, subprocess
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
W, H = 432, 240; HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); BIN = HERE + '/build/rects'; SRC = HERE + '/../../core/loops/encoder/rects.c'
def watch(c): return np.rint(np.clip(c, 0, 255) / 17).astype(int) * 17
def palette(pics, most=255):
    u, n = np.unique(watch(np.concatenate(pics)), axis=0, return_counts=True); u = u.astype(float); n = n ** .5; d = np.full(len(u), 1e6); out = []
    while len(out) < most:
        i = int((n * d).argmax())
        if d[i] <= 0: break
        out.append(u[i]); e = u - u[i]; l = e @ [.3, .59, .11]; d = np.minimum(d, 2 * l * l + (e[:, 0] - l) ** 2 + (e[:, 2] - l) ** 2)
    return np.array(out, 'uint8')
def grid(p, rows):
    """A cell in the top left of the grid. White around it: a rectangle that leaves the cell would be a mistake there."""
    h, w = p.shape[:2]; y = np.linspace(0, h, rows + 1); c = np.concatenate([np.zeros((1, w, 3)), np.cumsum(p, 0)]); f = np.floor(y).astype(int).clip(0, h - 1); s = c[f] + (y - f)[:, None, None] * p[f]
    o = np.full((H, W, 3), 255, 'uint8'); o[:rows, :w] = np.clip((s[1:] - s[:-1]) / (h / rows) * 255, 0, 255); return o
def rects(p, calls, start, ming, ahead, last):
    e = dict(os.environ, IMG=start, PAL=HERE + '/build/d.pal', UNDER=p + '.under', CLEAR='1', K=str(ahead), MING=str(ming), SNAP='1', CUT='0', LESS=f'{last}:{-round(calls * .3)}')
    subprocess.run([BIN, p + '.rgb', str(calls), p + '.bin', p + '.out'], env=e, check=True); b = open(p + '.bin', 'rb').read(); q = 0; f = []
    while q < len(b): k = struct.unpack_from('<H', b, q)[0]; f.append(b[q:q + 2 + k * 4]); q += 2 + k * 4
    return f
def encode(out, clips, cell, calls=65, ming=500, ahead=3, fps=20, **more):
    subprocess.run(['cc', '-O3', SRC, '-o', BIN], check=True, stderr=subprocess.DEVNULL); rows = round(cell[1] * H / 514); G = {}
    for k, c in clips.items():
        under = grid(c['plate'], rows); u = under.astype(float)
        def steady(p): p = grid(p, rows).astype(float); d = p - u; return (u + d * np.clip((np.abs(d).max(-1, keepdims=True) - 8) / 12, 0, 1)).astype('uint8')
        G[k] = dict(under=under, all=[[steady(p) for p in v] for v in [c['arrive']] + list(c['branches'])])
    few = []
    for g in G.values():
        for v in g['all']:
            for p in v[::6]: q = p.reshape(-1, 3); few.append(q[np.abs(q.astype(int) - g['under'].reshape(-1, 3)).max(1) >= 8])
    pal = palette(few); open(HERE + '/build/d.pal', 'wb').write(pal.tobytes()); err = []
    def one(k):
        g = G[k]; res = []; start = None
        for i, v in enumerate(g['all']):
            b = f'{HERE}/build/d{k if k != ":" else "colon"}-{i}'; open(b + '.under', 'wb').write(g['under'].tobytes()); n = len(v); hub = v[-1] if i == 0 else g['all'][0][-1]
            open(b + '.rgb', 'wb').write(b''.join(p.tobytes() for p in v) + g['all'][1][0].tobytes() * 0 + b''.join(p.tobytes() for p in g['all'][1][:ahead]))
            if start is None: open(b + '.start', 'wb').write(g['under'].tobytes()); s = b + '.start'
            else: s = start
            f = rects(b, round(calls * 1.7) if i == 0 and n < 6 else calls, s, ming, ahead, n - 1)[:n]; res.append(f); shown = np.fromfile(b + '.out', 'uint8').reshape(-1, H, W, 3)[:n]
            if start is None: start = b + '.hub'; open(start, 'wb').write(shown[-1].tobytes())
            err.append(float(((shown[:, :rows, :cell[0]].astype(float) - np.array(v)[:, :rows, :cell[0]]) ** 2).mean()))
        return res
    with ThreadPoolExecutor(6) as ex: R = dict(zip(G, ex.map(one, G)))
    pieces, n, digits = [struct.pack('<H', 0)], [], {}
    for k, br in R.items(): digits[k] = dict(first=len(pieces), arrive=len(n), next=list(range(len(n) + 1, len(n) + len(br)))); n += [len(f) for f in br]; pieces += [p for f in br for p in f]
    offs = np.cumsum([0] + [len(p) for p in pieces]); col = [int(r) << 16 | int(g) << 8 | int(b) for r, g, b in pal]
    s = dict(v=1, fps=fps, n=n, next=[1] * len(n), start=1, clear=1, base=0, colours=1, speed=[1, 1], mirror=0, recolour=0, digits=digits, cell=list(cell), rows=rows, **more); j = json.dumps(s, separators=(',', ':')).encode(); j += b' ' * (-len(j) % 4)
    os.makedirs(os.path.dirname(out), exist_ok=True); open(out, 'wb').write(b'LOOP' + struct.pack('<I', len(j)) + j + struct.pack('<256I', *(col + [0] * (256 - len(col)))) + struct.pack(f'<{len(offs)}I', *offs) + b''.join(pieces))
    c = [(len(p) - 2) // 4 for p in pieces[1:]]; print(os.path.basename(out), os.path.getsize(out) // 1024, 'KB, pictures', len(c), 'rectangles', round(np.mean(c)), 'most', max(c), 'error', round(np.mean(err), 1), 'KB a digit', [round((offs[d['first'] + sum(n[d['arrive']:d['next'][-1] + 1])] - offs[d['first']]) / 1024) for d in digits.values()])
