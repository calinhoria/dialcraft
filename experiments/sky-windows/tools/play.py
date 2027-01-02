"""Plays clouds.loop like the watch: rounds(file, place, n) -> n arrays (pictures, h, w) of grey (0: open sky); the first round starts from the whole first picture"""
import json, struct, numpy as np
def rounds(path, key, n):
    b = open(path, 'rb').read(); z = struct.unpack_from('<I', b, 4)[0]; s = json.loads(b[8:8 + z]); at = 8 + z; col = struct.unpack_from('<256I', b, at); at += 1024; k = sum(s['n']) + 1; offs = struct.unpack_from(f'<{k + 1}I', b, at); at += (k + 1) * 4
    d = s['digits'][key]; a, m = s['n'][d['arrive']], s['n'][d['next'][0]]; c = np.zeros((s['cell'][1], s['cell'][0]), 'uint8')
    def piece(i):
        p = b[at + offs[d['first'] + i]:at + offs[d['first'] + i + 1]]
        for q in range(2, 2 + 5 * struct.unpack_from('<H', p)[0], 5): x1, y1, x2, y2, v = p[q:q + 5]; c[y1:y2 + 1, x1:x2 + 1] = 0 if v == 255 else col[v] & 255
    for i in range(a): piece(i)
    out = []
    for _ in range(n):
        r = []
        for i in range(m): piece(a + i); r.append(c.copy())
        out.append(np.stack(r))
    return out
