"""Water over the digits. water.py digits [rectangles] -> build/water/<digit>.pkl (movie as rectangles) for every digit; tells what it costs.
A picture = list of (x1, y1, x2, y2, tone), ends counted in, on a canvas of 176 x 256 that keeps its picture; tone 0 clears (the still stone shows again)."""
import sys, os, time, pickle, struct, subprocess; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import numpy as np; from concurrent.futures import ProcessPoolExecutor; import film; from film import *
B = os.path.abspath('build/water'); BIN = B + '/rects'; WIDE_ = [1, 2, 3, 4, 5, 6, 8, 10, 13, 17, 23, 32, 48, 80, 160, 176]; HIGH_ = [1, 2, 3, 4, 5, 6, 8, 10, 13, 17, 23, 32, 48, 80, 144, 256]
def tool(): # the encoder of the app with another size of canvas
    c = open('../../core/loops/encoder/rects.c').read().replace('W = 432, H = 240', 'W = 176, H = 256').replace('128, 240, W}', '128, H, W}'); open(B + '/rects.c', 'w').write(c); subprocess.run(['cc', '-O3', B + '/rects.c', '-lm', '-o', BIN], check=True, stderr=subprocess.DEVNULL)
def encode(c, M, st, calls, ming=int(os.environ.get('MING', 700)), ahead=int(os.environ.get('K', 2))):
    """M: pictures of tones. Returns rectangles for the first round (from the bare stone) cut away: the round that runs for ever."""
    under = np.where(st[..., None], np.array([228, 210, 182]), np.array([6, 12, 16])).astype('uint8'); col = film.TONES.astype('uint8').copy(); p = f'{B}/{c}'; pics = [np.where(T[..., None] > 0, col[T], under).astype('uint8') for T in M]; n = len(M); pre = 10
    open(p + '.pal', 'wb').write(col[1:].tobytes()); open(p + '.under', 'wb').write(under.tobytes()); open(p + '.rgb', 'wb').write(b''.join(q.tobytes() for q in pics[-pre:] + pics + pics[:pre]))
    env = dict(os.environ, IMG=p + '.under', UNDER=p + '.under', PAL=p + '.pal', CLEAR='1', K=str(ahead), MING=str(ming), SNAP='1', CUT='0'); subprocess.run([BIN, p + '.rgb', str(calls), p + '.bin'], env=env, check=True); b = open(p + '.bin', 'rb').read(); q = 0; out = []
    while q < len(b):
        k = struct.unpack_from('<H', b, q)[0]; w = struct.unpack_from(f'<{2 * k}H', b, q + 2); q += 2 + 4 * k; y = 0; L = []
        for i in range(0, 2 * k, 2):
            d, x = divmod(w[i], 432); y = (y + d) % CH; v = w[i + 1]
            if v == 0xff00 and d == 100: continue
            a, e, t = min(CW, x + WIDE_[v >> 12]) - 1, min(CH, y + HIGH_[v >> 8 & 15]) - 1, 0 if v & 255 == 255 else (v & 255) + 1; on = st[y:e + 1, x:a + 1].mean()
            if t: t = (t if t < 5 else 3) if on > .5 else {1: 5, 2: 5, 3: 6, 4: 6}.get(t, t) # no wet stone in the air, no blue on the stone
            L.append((x, y, a, e, t))
        out.append(L)
    for e in ('.rgb', '.bin', '.pal', '.under'): os.remove(p + e)
    def put(T, L):
        for x, y, a, b_, t in L: T[y:b_ + 1, x:a + 1] = t
    T = np.zeros((CH, CW), int); [put(T, L) for L in out[:pre]]; start = T.copy(); [put(T, L) for L in out[pre:pre + n]]
    # the join: a round leaves every point it touches the same, whatever was there before. So the movie starts on its own end and repeats exactly from then on
    return [list(l) for l in out[pre:pre + n]], T
def play(R, start):
    T = start.copy(); out = []
    for L in R:
        for x, y, a, b_, t in L: T[y:b_ + 1, x:a + 1] = t
        out.append(T.copy())
    return out
def moves(P): # points that change from picture to picture: mean, most, at the join; and whether the end is the start
    d = [(P[i] != P[i - 1]).sum() for i in range(LOOP)]; return int(np.mean(d)), int(max(d[1:])), int(d[0])
def make(a):
    c, calls = a; h, sp, S, st, d = film.loop(c); M, was = [], None
    for k in range(-6, LOOP): T, was = film.tones(h, sp, S, st, d, k % LOOP, was); M.append(T)
    M = np.array(M[6:], 'uint8'); R, start = encode(c, M, st, calls)
    wet = np.clip(G((np.array(M) > 0).mean(0), 1.2) * 2.2, 0, 1) * st; r = dict(R=R, start=start, M=M, h_=None, wet=wet, sites=[{q: s[q] for q in ('x', 'y', 'land', 'main', 'w') if q in s} for s in S]); pickle.dump(r, open(f'{B}/{c}.pkl', 'wb')); n = [len(l) for l in R]; shown = play(R, start)
    return c, dict(mean=round(np.mean(n), 1), most=max(n), cover=round(float((np.array(shown)[:, st] > 0).mean()), 2), wrong=round(float((np.array(shown) != M).mean() / (M > 0).mean()), 2), white=round(float((np.array(shown)[:, st] >= 3).sum() / (np.array(shown)[:, st] > 0).sum()), 2), moves=moves(shown), KB=round((sum(n) * 5 + 2 * LOOP) / 1024, 1), sites=[(s['x'], s['y'], s['land'], 'main' if s['main'] else int((s['w'] > 0).sum())) for s in S])
if __name__ == '__main__':
    os.makedirs(B, exist_ok=True); tool(); t = time.time(); calls = int(sys.argv[2]) if len(sys.argv) > 2 else 70
    with ProcessPoolExecutor(2) as ex: [print(c, r) for c, r in ex.map(make, [(c, calls) for c in sys.argv[1]])]
    print(round(time.time() - t), 's')
