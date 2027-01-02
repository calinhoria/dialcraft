"""seams.py 1009 2147 ...: puts cells together -> build/seams.png, and measures the jump across the seams against the usual step from one point to the next"""
import sys, os, numpy as np; from PIL import Image; B = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/build/'; AT = [(0, 0), (216, 0), (0, 240), (216, 240)]; rows = []; f = np.load(B + 'cells/first.npy')
for t in sys.argv[1:]:
    C = [np.load(f'{B}cells/{p}{c}.npy', mmap_mode='r') for p, c in enumerate(t)]; R = []; J = []
    for i in range(len(C[0])):
        s = f.copy()
        for (x, y), c in zip(AT, C): s[y:y + 240, x:x + 216] = c[i]
        a = s.astype(float).mean(-1); d = np.abs(np.diff(a[:480], axis=1)); v = np.abs(np.diff(a[:480], axis=0)); J.append((d[:, 215].mean() / (d[:, 200:232].mean() + .1), v[239].mean() / (v[225:255].mean() + .1)))
        if i in (0, 5, 10, 14, 18, 22, 27, 33, 70): R.append(s)
    J = np.array(J); print(t, 'jump across the seam / usual step: upright', J[:, 0].mean().round(2), 'most', J[:, 0].max().round(2), '| level', J[:, 1].mean().round(2), 'most', J[:, 1].max().round(2)); rows.append(np.concatenate(R, 1))
im = Image.fromarray(np.concatenate(rows)); im.resize((im.width // 2, im.height // 2), 1).save(B + 'seams.png')
