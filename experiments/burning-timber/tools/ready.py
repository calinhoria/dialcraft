"""A digits .loop -> the same with ready rectangles (settings: ready 1): every piece is a 16 bit number of rectangles, then 5 bytes each: x1 y1 x2 y2 colour,
in points of the cell, ends counted in. 25 % larger, but the watch has nothing to work out. Every place needs a canvas of its own. ready.py in.loop out.loop"""
import sys, json, struct, numpy as np
WIDE = [1, 2, 3, 4, 5, 6, 8, 10, 13, 17, 23, 32, 48, 80, 160, 432]; HIGH = [1, 2, 3, 4, 5, 6, 8, 10, 13, 17, 23, 32, 48, 80, 144, 240]
b = open(sys.argv[1], 'rb').read(); n = struct.unpack_from('<I', b, 4)[0]; s = json.loads(b[8:8 + n]); at = 8 + n; col = b[at:at + 1024]; at += 1024; k = sum(s['n']) + 1; offs = struct.unpack_from(f'<{k + 1}I', b, at); at += (k + 1) * 4
cw, ch = s['cell']; rows = s['rows']; Y = [int(i * ch / rows + .5) for i in range(rows + 1)]; out = []
for i in range(k):
    w = struct.unpack_from(f'<{(offs[i + 1] - offs[i]) // 2}H', b, at + offs[i]); y = 0; r = []
    for q in range(1, 1 + 2 * w[0], 2):
        d, x = divmod(w[q], 432); y = (y + d) % 240; c = w[q + 1]
        if c >= 0xff00 or x >= cw or y >= rows: continue
        x2, y2 = min(cw, x + WIDE[c >> 12]), min(rows, y + HIGH[c >> 8 & 15]); r.append(bytes((x, Y[y], x2 - 1, Y[y2] - 1, c & 255)))
    p = struct.pack('<H', len(r)) + b''.join(r); out.append(p)
s['ready'] = 1; j = json.dumps(s, separators=(',', ':')).encode(); j += b' ' * (-len(j) % 4); o = np.cumsum([0] + [len(p) for p in out])
open(sys.argv[2], 'wb').write(b'LOOP' + struct.pack('<I', len(j)) + j + col + struct.pack(f'<{k + 1}I', *o) + b''.join(out)); print(sys.argv[2], (len(b), sum(map(len, out))), 'rectangles', round(np.mean([(len(p) - 2) / 5 for p in out[1:]]), 1))
