"""Plays a ready .loop as the watch does: rectangle by rectangle on a canvas that keeps its picture. play(file, key, branches) -> (pictures rgb, hole mask)"""
import numpy as np, struct, json, functools
@functools.lru_cache(4)
def load(f):
    b = open(f, 'rb').read(); n = struct.unpack_from('<I', b, 4)[0]; s = json.loads(b[8:8 + n]); at = 8 + n; c = np.frombuffer(b, '<u4', 256, at); col = np.stack([c >> 16 & 255, c >> 8 & 255, c & 255], 1).astype('uint8'); at += 1024; k = sum(s['n']) + 1
    o = struct.unpack_from(f'<{k + 1}I', b, at); at += 4 * (k + 1); return s, col, [np.frombuffer(b, 'uint8', o[i + 1] - o[i] - 2, at + o[i] + 2).reshape(-1, 5) for i in range(k)]
def play(f, key, branches, arrive=False):
    """branches: 0.. = films of that key one after the other; the arrival is played before, and returned too if wanted"""
    s, col, P = load(f); d = s['digits'][key]; cw, ch = s['cell']; at = {}; q = d['first']
    for i in range(d['arrive'], d['next'][-1] + 1): at[i] = q; q += s['n'][i]
    c = np.zeros((ch, cw, 3), 'uint8'); h = np.ones((ch, cw), bool); O, M, n = [], [], []
    for j, i in enumerate([d['arrive']] + [d['next'][b] for b in branches]):
        for p in P[at[i]:at[i] + s['n'][i]]:
            for x, y, x2, y2, k in p.tolist(): h[y:y2 + 1, x:x2 + 1] = k == 255; c[y:y2 + 1, x:x2 + 1] = col[k]
            if j or arrive: O.append(c.copy()); M.append(h.copy()); n.append(len(p))
    return np.array(O), np.array(M), n
