"""movie.py look rectangles [own] -> build/<look>.loop, four places of 216 x 240. own: one movie for each digit of 1009 and 2346, what the digit hides hardly counts"""
import sys, os, subprocess, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); look, calls, own = sys.argv[1], int(sys.argv[2]), 'own' in sys.argv; name = look + ('-own' if own else ''); B = os.path.abspath('build/enc/' + name); os.makedirs(B, exist_ok=True); os.environ['BUILD'] = B
import numpy as np, cells, aurora as A; from face import digits, screen, NIGHT
from concurrent.futures import ThreadPoolExecutor; IN, AHEAD, FW = int(os.environ.get("IN", 16)), 4, 8; t0 = time.time(); q = A.tones(A.film(look)); T = A.TONE.astype('float32') / 255; night = np.rint(NIGHT) / 255; T[0] = night; F = T[q]
def quarter(p, i): return p[240 * (i // 2):240 * (i // 2) + 240, 216 * (i % 2):216 * (i % 2) + 216]
def boxes(v): # what can be seen, as few boxes as rows allow
    o, open_ = [], {}
    for y in range(0, 240, 6):
        r = np.flatnonzero(np.diff(np.r_[0, v[y:y + 6].any(0).astype(int), 0])); now = {(a, b) for a, b in zip(r[::2], r[1::2])}
        for k in list(open_):
            if k not in now: o.append((k[0], open_.pop(k), k[1], y))
        for k in now: open_.setdefault(k, y)
    return o + [(a, y, b, 240) for (a, b), y in open_.items()]
times = ('1009', '2346') if own else ('',); clips, see = {}, {}
for t in times:
    v = ((digits(t) if t else np.zeros((514, 432))) < .97) & (screen[..., 0] > .02)
    for i in range(4): k = f'{i}{t[i]}' if t else str(i); f = [quarter(p, i) for p in F]; clips[k] = dict(plate=np.full((240, 216, 3), night), arrive=f[-IN:], branches=[f]); see[k] = boxes(quarter(v, i))
real = subprocess.run
def run(a, env=None, **k):
    if env and 'IMG' in env:
        env = {k: v for k, v in env.items() if k != 'LESS'} # every picture within the same limit
        if own: # the encoder's own list of places that count more: everything that is not behind the digit
            d = os.path.basename(a[1])[1:].split('-')[0]; fn = a[1] + '.see'; n = (IN if a[1].endswith('-0.rgb') else A.N) + AHEAD; b = see[d]; assert len(b) * n <= 20000, (d, len(b)); open(fn, 'w').write(''.join(f'{f} {x} {y} {x2} {y2}\n' for f in range(n) for x, y, x2, y2 in b)); env = dict(env, FACES=fn, FW=str(FW), MING=str(float(env['MING']) * FW))
    return real(a, env=env, **k)
cells.subprocess = type('S', (), dict(run=staticmethod(run), DEVNULL=subprocess.DEVNULL))
cells.ThreadPoolExecutor = lambda n: ThreadPoolExecutor(2) # the others need the Mac too
cells.encode(B + '/t.loop', clips, (216, 240), calls, fps=16, ahead=AHEAD, ming=400, label='Northern Lights'); subprocess.run([sys.executable, 'tools/ready.py', B + '/t.loop', f'build/{name}.loop'], check=True); np.save(f'build/{look}.npy', q); print(name, os.path.getsize(f'build/{name}.loop') // 1024, 'KB', round(time.time() - t0), 's')
