"""Lone wrong points a picture, first and second round."""
import sys; from face import *; from replay import play; import aurora as A; from scipy.ndimage import median_filter
q = np.load('build/soft.npy')
for i in range(4):
    p, h, _ = play('build/soft.loop', str(i), [0, 0]); g = np.where(h, 0, p.astype(int).sum(-1)); k = np.arange(0, 384, 12); print(i, [int((g[j] != median_filter(g[j], 3)).sum()) for j in k[::2]])
