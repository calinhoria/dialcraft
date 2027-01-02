import sys, time; from bloom import *; t0 = time.time(); D = [Digit(c, p, h) for p, (c, h) in enumerate(zip(sys.argv[1], sys.argv[2].split(',')))]; out = []; print([d.n for d in D], 'blossoms', max((d.start + d.len).max() for d in D))
for f in sys.argv[3:]:
    o = garden().copy(); [place(o, p, d.opening(int(f)) if f[0] != 'w' else d.breeze(int(f[1:]))) for p, d in enumerate(D)]; out.append(o)
cv2.imwrite(HERE + '/build/look.png', (np.concatenate(out, 1)[..., ::-1] * 255).clip(0, 255)); print(round(time.time() - t0, 1), 's')
