"""seams.py 1009 2147 ...: puts cells together, every time in another colour -> build/seams.png, and measures the jump across the seams against the usual step from one point to the next"""
import sys; TS = sys.argv[1:]; sys.argv = ['seams.py']
import numpy as np, cells; from cells import *; rows = []
for g, t in enumerate(TS):
    C = [np.load(OUT + f'{p}{c}.npy') for p, c in enumerate(t)]; J = []; R = []; col = ramp(list(CLOTH.values())[g % 5])
    for i in range(SHOW):
        I = np.full((514, 432), FLAT); [I.__setitem__(np.s_[y:y + 240, x:x + 216], c[i] / 255 * 1.05) for (x, y), c in zip(AT, C)]; d = np.abs(np.diff(I[:480], axis=1)); v = np.abs(np.diff(I[:480], axis=0)); J.append((d[:, 215].mean() / (d[:, 200:232].mean() + 1e-3), v[239].mean() / (v[225:255].mean() + 1e-3)))
        if i in (0, 5, 10, 15, 20, 27, 50): R.append(woven(col(I)) * GLASS[..., None])
    J = np.array(J); print(t, 'jump across the seam / usual step: upright', J[:, 0].mean().round(2), 'most', J[:, 0].max().round(2), '| level', J[:, 1].mean().round(2), 'most', J[:, 1].max().round(2)); rows.append(np.concatenate(R, 1))
im = Image.fromarray((np.concatenate(rows) * 255).clip(0, 255).astype('uint8')); Image.fromarray((np.concatenate([r[:, 432 * 6:] for r in rows], 1) * 255).clip(0, 255).astype('uint8')).save(HERE + '/build/last.png'); im.resize((im.width // 2, im.height // 2), 1).save(HERE + '/build/seams.png')
