"""Replays a 'ready' .loop like the watch: replay(file, key, number of pictures) -> list of RGBA cells (holes are clear)"""
import json, struct, numpy as np
def replay(path, key, keep):
    b = open(path, 'rb').read(); n = struct.unpack_from('<I', b, 4)[0]; s = json.loads(b[8:8 + n]); at = 8 + n; col = struct.unpack_from('<256I', b, at); at += 1024; k = sum(s['n']) + 1; offs = struct.unpack_from(f'<{k + 1}I', b, at); at += (k + 1) * 4
    d = s['digits'][key]; c = np.zeros((s['cell'][1], s['cell'][0], 4), 'uint8'); out = []
    for i in range(s['n'][d['arrive']] + s['n'][d['next'][0]]):
        p = b[at + offs[d['first'] + i]:at + offs[d['first'] + i + 1]]
        for q in range(2, 2 + 5 * struct.unpack_from('<H', p)[0], 5):
            x1, y1, x2, y2, v = p[q:q + 5]; c[y1:y2 + 1, x1:x2 + 1] = 0 if v == 255 else (col[v] >> 16, col[v] >> 8 & 255, col[v] & 255, 255)
        if keep(i): out.append(c.copy())
    return out
