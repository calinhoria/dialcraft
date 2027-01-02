import sys; from popup import *; import time; t0 = time.time(); P = page(); cl = cloud(66); rows = []
for kind, t, h in zip(KINDS, ('1009', '1247', '2358', '1836'), ('coral,sun,mint,white', 'orange,lilac,lime,pink', 'white,coral,sun,mint', 'lime,pink,white,orange')):
    D = [Paper(c, k) for c, k in zip(t, h.split(','))]; r = []
    for s in (.06, .25, .45, .75, 1.1, 9):
        o = P.copy()
        for x, y in ((-8, 92), (352, 214)): q = cl[:, max(0, -x):432 - x]; z = np.s_[y:y + len(q), max(0, x):max(0, x) + q.shape[1]]; o[z] = o[z] * (1 - q[..., 3:]) + q[..., :3] * q[..., 3:]
        for p, d in enumerate(D):
            if s == 9: place(o, p, d.full)
            else: f = d.frame(kind, s - .06 * p); place(o, p, np.dstack([np.nan_to_num(f), np.isfinite(f[..., 0])]))
        r.append(o)
    rows.append(np.concatenate(r, 1))
a = (np.concatenate(rows)[..., ::-1] * 255).clip(0, 255).astype('uint8'); cv2.imwrite(HERE + '/build/look.png', cv2.resize(a, None, fx=.7, fy=.7, interpolation=cv2.INTER_AREA)); print(round(time.time() - t0, 1), 's')
