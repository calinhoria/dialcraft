"""pack.py energy|beer|cells -> build/<name>.glow: ready rectangles of all digits, three shows each, with a colour table for every hue.
'GLOW', length of the settings, settings (JSON), colour tables (hues x 256 x 32 bit), places of the pieces (32 bit), pieces: number of rectangles (16 bit), then x1 y1 x2 y2 colour (bytes, ends counted in; 255: hole)."""
import os, sys, json, struct, time; os.environ['FACE'] = '1'; os.environ.update({'WIDE': '1'} if sys.argv[1] == 'sun' else {}); sys.argv[0] = 'pack-' + sys.argv[1] + '.py'
import numpy as np, multiprocessing as mp; from digits import *; import rects, importlib; from film import N, LOOP
name = sys.argv[1]; M = importlib.import_module(name); V = int(os.environ.get('V', 4 if name == 'sun' else 3)); U = np.array([3, 4, 8]) / 255.; ref = 0; NH = len(M.COL) if name == 'energy' else len(M.COLS) if name == 'cells' else len(M.PAIRS) if name == 'smoke' else 1; U = M.U if name in ('smoke', 'sun') else U
def one(a):
    c, v = a; pics, plate = M.render(c, np.random.default_rng(700 + int(c) * 10 + v), 0, ref, **({'side': v % 3} if name == 'smoke' else {'v': v} if name == 'sun' else {}))
    if name == 'energy': plate = np.dstack([M.COL[ref](base(c)), shape(c)])
    if name == 'cells': plate = np.dstack([M.COLS[ref][3](np.full((CH, CW), .2)), shape(c)])
    if name == 'sun': plate = M.still(c)
    F = 'float16' if name == 'sun' else 'float32' # four shows in big cells: saves memory
    mix = lambda q: U * (1 - q[..., 3:]) + q[..., :3] * q[..., 3:]; return dict(plate=mix(plate).astype('float32'), pics=[np.where(q[..., 3:] < .02, U, mix(q)).astype(F) for q in pics], calls=96 if name == 'sun' and v in (1, 2) else 82, ming=60, k=3)
def base(c): f = flow(c); return sum(w * (.16 + .17 * (1 - v.clip(-1, 1) ** 2)) for s, v, w in f)
def tables(used): # the same brightness and shade in every hue
    I = np.linspace(0, 1.1 if name == 'energy' else 1, 96); al = np.linspace(.1, .9, 9)[:, None] # dimmed only below the darkest step: the soft edge of a digit
    if name in ('beer', 'sun'): return [used]
    if name == 'smoke': sets = M.sets()
    fam = [] if name == 'smoke' else [[M.COL[h]] if name == 'energy' else M.COLS[h] for h in range(NH)]; sets = sets if name == 'smoke' else [np.concatenate([np.concatenate([f(I), f(I[:1]) * al + U * (1 - al)]) for f in F]) for F in fam]; w = np.array([3, 5, 2]) ** .5
    near = [int((((sets[0] - q / 255.) * w) ** 2).sum(1).argmin()) for q in used]; return [np.rint(s[near].clip(0, 1) * 15).astype(int) * 17 for s in sets]
if __name__ == '__main__':
    t0 = time.time(); jobs = [(c, v) for c in os.environ.get('DIGITS', '0123456789') for v in range(V)]
    with mp.get_context('fork').Pool(4) as pool: clips = {f'{c}{v}': q for (c, v), q in zip(jobs, pool.map(one, jobs, 1))}
    print('drawn', round(time.time() - t0), 's', flush=True); enc = rects.encode(clips); used = sorted({r[4] for f in enc.values() for p in f for r in p if r[4]}); ix = {q: i for i, q in enumerate(used)}; assert len(used) <= 255; used = np.array(used)
    pieces = [struct.pack('<H', len(p)) + b''.join(bytes((x, y, x2 - 1, y2 - 1, 255 if q is None else ix[q])) for x, y, x2, y2, q in p) for (c, v) in jobs for p in enc[f'{c}{v}']]; n = N + LOOP; assert len(pieces) == len(jobs) * n
    T = [np.r_[[int(r) << 16 | int(g) << 8 | int(b) for r, g, b in t], np.zeros(256 - len(used), int)].astype('<u4').tobytes() for t in tables(used)]
    s = dict(v=1, fps=16, show=N, loop=LOOP, shows=V, hues=len(T), cell=[CW, CH], digits=''.join(c for c in dict.fromkeys(c for c, _ in jobs))); j = json.dumps(s).encode(); j += b' ' * (-len(j) % 4); o = np.cumsum([0] + [len(p) for p in pieces]).astype('<u4').tobytes()
    b = b'GLOW' + struct.pack('<I', len(j)) + j + b''.join(T) + o + b''.join(pieces); open(f'build/{name}.glow', 'wb').write(b); import zlib
    err = np.mean([len(p) for p in pieces]); print(name, len(b) // 1024, 'KB, zipped', len(zlib.compress(b)) // 1024, 'KB; rectangles most', max(len(enc[k][0]) for k in enc), 'in the first,', max(len(p) for k in enc for p in enc[k][1:]), 'later;', round(time.time() - t0), 's')
