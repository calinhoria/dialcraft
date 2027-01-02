import time; from serpents import *; t0 = time.time(); g = ground(); H = heads(); rows = []
for T, K, hd in (('1009', 'emerald,coral,python,blue', 2), ('2345', 'blue,python,coral,emerald', 1), ('6782', 'python,emerald,blue,coral', 0)):
    D = [Snake(c, k) for c, k in zip(T, K.split(','))]; r = []
    for s in (.35, .8, 1.3, 4.):
        o = g.copy()
        for p, d in enumerate(D): f = d.frame(s); place(o, p, np.dstack([np.nan_to_num(f), np.isfinite(f[..., 0])])); place(o, p, np.dstack([np.zeros((BH, BW, 3)), d.scales[d.phase(s)]]))
        if s == 4: d = D[hd]; stick(o, head(H[d.kind], 84, 3), AX[hd] + d.end[0], AY[hd] + d.end[1] + 12)
        r.append(o)
    rows.append(np.concatenate(r, 1)); print(T, [round(d.total) for d in D], [d.end for d in D])
cv2.imwrite(HERE + '/build/look.png', (np.concatenate(rows)[..., ::-1] * 255).clip(0, 255).astype('uint8')); print(round(time.time() - t0, 1), 's')
