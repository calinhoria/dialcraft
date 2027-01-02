"check.py: nearest any moving digit comes to the round corner and to its cell's edge; files of the still pictures"
import sys, os, io; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from jelly import *; from movies import frames; D = cut(); PL = [(10, 4), (216, 4), (10, 270), (216, 270)]; use = ['012', '0123456789', '012345', '0123456789']; near = []; edge = []; kb = 0; n = 0
for d in range(10):
    b = Body(D[d]); m = np.zeros((CH, CW), bool)
    for k in ('wake', 'plop', 'poke'):
        for p in frames(b, k)[:8]: m |= p[1] > .3
    x = np.where(m.any(0))[0]; y = np.where(m.any(1))[0]; edge.append((d, int(x[0]), int(CW - 1 - x[-1]), int(y[0]))); ys, xs = np.where(m); a, t, g = b.picture(); t = with_bubbles(D[d], t)
    for k in range(4):
        if str(d) not in use[k]: continue
        X, Y = xs + PL[k][0] + .5, ys + PL[k][1] + .5; q = np.hypot(np.maximum(np.maximum(106 - X, X - 326), 0), np.maximum(np.maximum(106 - Y, Y - 408), 0)); near.append((round(float(106 - q.max()), 1), d, k))
        f = io.BytesIO(); Image.fromarray(colour(k, a, t, g).clip(0, 255).astype('uint8')).quantize(128, dither=0).save(f, 'PNG', optimize=True); kb += f.tell() / 1024; n += 1
print('to the corner', sorted(near)[:5], '\nfree left, right, top', edge, '\nstills', n, 'KB', round(kb), 'memory each KB', CW * CH * 4 // 1024)
