"""clouds.py [rectangles] -> assets/clouds.loop: real clouds (Pixabay 116039, NickyPe) in grey steps, a round without a join, ready rectangles; places '0'..'3' are cells of the screen.
Every place has its first picture whole ('arrive', painted in one go) and one round. build/stars.json: paths for a shooting star over open sky. Needs footage/day.mp4."""
import sys, os, json, subprocess; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(1, HERE + '/../../ink-windows/tools'); os.chdir(HERE + '/..'); B = os.path.abspath('build/enc'); os.makedirs(B, exist_ok=True); os.environ['BUILD'] = B
import numpy as np; from scipy.ndimage import gaussian_filter as G, distance_transform_edt as far
from concurrent.futures import ThreadPoolExecutor; import cells; from paper import CW, CH, XS, YS
HH, WW, LOOP, FADE, SPEED, WHOLE, START = 462, 352, 232, 48, .7, 5, 138; TONES = [.36, .50, .64, .78, .92, 1.] # START: on waking there are clouds in all four places
cut = lambda p, i: p[YS[i // 2] - 26:YS[i // 2] - 26 + CH, XS[i % 2] - 40:XS[i % 2] - 40 + CW]
def film():
    """(LOOP, HH, WW): 0 open sky, above it cloud from shadow to light. Between the pictures of the clip, and where the end melts into the beginning, the distance to the edge of the clouds is mixed: they change their shape and never fade."""
    at = 3 + np.arange(LOOP + FADE) * SPEED * 25 / 16; n = int(at[-1]) + 2; b = subprocess.run(['ffmpeg', '-v', 'error', '-i', 'footage/day.mp4', '-vf', f'crop=823:1080:700:0,scale={WW}:{HH}:flags=area,format=rgb24', '-frames:v', str(n), '-f', 'rawvideo', '-'], capture_output=True, check=True).stdout
    f = np.frombuffer(b, 'uint8').reshape(-1, HH, WW, 3); assert len(f) == n, len(f)
    def one(p):
        p = p.astype('float32') / 255; s = G(np.clip((p[..., 0] / (p[..., 2] + .02) - .36) / .34, 0, 1), 2.4) > .46
        return (np.clip(far(s), 0, 40) - np.clip(far(~s), 0, 40)).astype('float32'), G(np.clip((p @ np.array([.3, .59, .11], 'float32') - .42) / .5, 0, 1), 3.2)
    with ThreadPoolExecutor(8) as ex: c, l = (np.stack(q) for q in zip(*ex.map(one, f)))
    i = at.astype(int); w = (at - i)[:, None, None].astype('float32'); c, l = (v[i] * (1 - w) + v[i + 1] * w for v in (c, l)); u = ((np.arange(FADE) + 1) / (FADE + 1))[:, None, None].astype('float32')
    def ring(v): o = v[:LOOP].copy(); o[:FADE] = v[LOOP:] * (1 - u) + v[:FADE] * u; return G(o, (1.6, .6, .6), mode=('wrap', 'nearest', 'nearest'))
    c, l = (np.roll(ring(v), -START, 0) for v in (c, l)); t = np.array(TONES); v = t[np.abs(np.clip(.36 + .72 * l, 0, 1)[..., None] - t).argmin(-1)]; return np.where(c > 0, v, 0).astype('float32')
def paths(shown, want=14):
    """[first picture, place, x, y, dx, dy] of shooting stars that stay over open sky for 9 pictures, in the first and in later rounds"""
    r = np.random.default_rng(4); out = []
    for _ in range(40000):
        if len(out) >= want: break
        i, f = int(r.choice([0, 1, 1, 0, 2, 3])), int(r.integers(8, LOOP - 14)); dx, dy = int(r.integers(13, 17)) * int(r.choice([-1, 1])), int(r.integers(5, 9)); x, y = int(r.integers(8, 168)), int(r.integers(8, 90)); ok = True
        for k in range(-4, 9): # the tail is drawn at k-1 .. k-4 and wiped one picture later
            a, b = x + k * dx, y + k * dy
            if k < 0: continue
            if not (6 < a < CW - 8 and 6 < b < CH - 8) or any(S[f:f + 15, b - 3:b + 6, a - 3:a + 6].any() for S in shown[i]): ok = False; break
        if ok and all(abs(f - o[0]) > 6 for o in out): out.append([f, i, x, y, dx, dy])
    return sorted(out)
if __name__ == '__main__':
    calls = int(sys.argv[1]) if len(sys.argv) > 1 else 70; V = film(); np.save('build/film.npy', (V * 255).astype('uint8')); F = [np.repeat(p[..., None], 3, -1) for p in V]; print('clouds cover', [round(float((cut(V.transpose(1, 2, 0), i) > 0).mean()) * 100) for i in range(4)], '% of the places')
    d = [float(np.abs(V[k] - V[k - 1]).mean()) * 255 for k in range(LOOP)]; print('change a picture in the film: mean', round(np.mean(d), 2), 'most', round(max(d), 2), 'at the join', round(d[0], 2))
    cells.encode(B + '/t.loop', {str(i): dict(plate=np.zeros((CH, CW, 3)), arrive=[cut(F[-1], i)] * WHOLE, branches=[[cut(p, i) for p in F]]) for i in range(4)}, (CW, CH), calls, fps=16, ahead=4, ming=500, label='Clouds')
    subprocess.run([sys.executable, '../burning-timber/tools/ready.py', B + '/t.loop', 'assets/clouds.loop'], check=True); from play import rounds
    R = [rounds('assets/clouds.loop', str(i), 3) for i in range(4)]; T = [cut((V * 255).transpose(1, 2, 0), i).transpose(2, 0, 1) for i in range(4)]
    for q in range(3): print('round', q + 1, 'wrong: open or cloud', [round(float(((R[i][q] > 0) != (T[i] > 0)).mean()) * 100, 1) for i in range(4)], '%')
    P = paths([[(r > 0) for r in R[i]] for i in range(4)]); json.dump(P, open('build/stars.json', 'w')); print('shooting stars', len(P), [p[1] for p in P]); np.save('build/shown.npy', np.stack([R[i][1] for i in range(4)])); print('file', os.path.getsize('assets/clouds.loop') / 1024, 'KB')
