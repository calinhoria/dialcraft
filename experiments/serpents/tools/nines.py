from serpents import *; o = []
for c, k in (('9', 'blue'), ('6', 'coral'), ('9', 'python'), ('4', 'emerald')):
    d = Snake(c, k); print(c, d.n, [d.phase((i + 1) / 16) for i in (33, 34, 35, 36, 129)], 'loops', float(np.abs(np.nan_to_num(d.frame(34 / 16)) - np.nan_to_num(d.frame(130 / 16))).max())); r = []
    for s in (.7, 1.0, 1.3, 3.): q = np.zeros((BH, BW, 3)) + .05; f = d.frame(s); q = np.where(np.isfinite(f), np.nan_to_num(f), q); r.append(q * (1 - d.scales[d.phase(s)][..., None]))
    o.append(np.concatenate(r, 1))
a = np.concatenate([np.concatenate(o[:2], 1), np.concatenate(o[2:], 1)]); cv2.imwrite(HERE + '/build/nines.png', (a[..., ::-1] * 255).clip(0, 255).astype('uint8'))
