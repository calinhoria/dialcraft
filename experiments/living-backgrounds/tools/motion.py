"""How much a scene moves in every tenth of each branch (mean change of a pixel from picture to picture). A dip at the ends is a visible pause."""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from scenes import *
for name in sys.argv[1:] or SCENES:
    c = SCENES[name](); n = c.frames; al = []
    for b in range(c.branches):
        p = [c.frame(i / n, b)[::3, ::3] for i in range(n + 1)]; d = np.array([np.abs(p[i + 1] - p[i]).mean() for i in range(n)]); al.append(d.reshape(10, -1).mean(1))
        print(name, b, ' '.join(f'{v:5.1f}' for v in al[-1]))
    m = np.mean(al, 0); print(name, 'all', ' '.join(f'{v:5.1f}' for v in m), ' ends / middle', round((m[0] + m[-1]) / 2 / m[3:7].mean(), 2))
