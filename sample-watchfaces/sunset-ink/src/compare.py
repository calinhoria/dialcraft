"""Render vs reference: ink boxes (dark ink, device px) of the isolated text items, the share of differing pixels, and a 2x red/cyan overlay.
python3 src/compare.py [preview.png]"""
from PIL import Image
import numpy as np, sys, os
FACE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ref = np.array(Image.open(FACE + '/sheets/reference.png').convert('RGB')).astype(int)
pv = np.array(Image.open(sys.argv[1] if len(sys.argv) > 1 else FACE + '/preview.png').convert('RGB')).astype(int)
dark = lambda a: a.mean(2) < 62
REG = {'date': (125, 83, 290, 117), 'temp': (20, 333, 100, 359), 'batt%': (300, 330, 372, 357), 'steps': (92, 406, 156, 433), 'hr': (232, 404, 272, 431)}


def runs(cols, gap):
    out = []; s = None; last = None
    for i, v in enumerate(cols):
        if v:
            if s is None: s = i
            last = i
        elif s is not None and i - last > gap: out.append((s, last + 1)); s = None
    if s is not None: out.append((s, last + 1))
    return out


def bb(m, r):
    x0, y0, x1, y1 = r; sub = m[y0:y1, x0:x1]; ys, xs = np.where(sub)
    if len(xs) == 0: return None
    return xs.min() + x0, xs.max() + x0 + 1, ys.min() + y0, ys.max() + y0 + 1


f = lambda q: '-' if q is None else 'x %3d-%3d y %3d-%3d (%3dx%2d)' % (q[0], q[1], q[2], q[3], q[1] - q[0], q[3] - q[2])
mr, mp = dark(ref), dark(pv)
print('%-7s %-34s %s' % ('', 'reference', 'render'))
for k, r in REG.items(): print('%-7s %-34s %s' % (k, f(bb(mr, r)), f(bb(mp, r))))
x0, y0, x1, y1 = REG['date']
print('date words ref   ', runs(mr[y0:y1, x0:x1].any(0), 5), [(a + x0, b + x0) for a, b in runs(mr[y0:y1, x0:x1].any(0), 5)])
print('date words render', [(a + x0, b + x0) for a, b in runs(mp[y0:y1, x0:x1].any(0), 5)])
d = np.abs(ref - pv).sum(2); print('pixels differing by more than 60: %.2f %%   (mean abs diff %.1f)' % (100.0 * (d > 60).mean(), np.abs(ref - pv).mean()))
o = np.zeros(ref.shape, np.uint8); o[:, :, 0] = ref.mean(2); o[:, :, 1] = pv.mean(2); o[:, :, 2] = pv.mean(2)
Image.fromarray(o).resize((780, 900), Image.LANCZOS).save(FACE + '/overlay.png')
