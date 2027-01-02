import sys, time; from donuts import *; t0 = time.time(); D = [Donut(c, p, h) for p, (c, h) in enumerate(zip(sys.argv[1], sys.argv[2].split(',')))]; out = []; print('last', [round(float(np.nanmax(d.when)), 1) for d in D], 'sprinkles', [len(d.spr) for d in D], max(s[4] for d in D for s in d.spr))
for f in sys.argv[3:]:
    o = wall().copy(); [place(o, p, over(d, d.frame(int(f)))) for p, d in enumerate(D)]; out.append(o)
cv2.imwrite(HERE + '/build/look.png', (np.concatenate(out, 1)[..., ::-1] * 255).clip(0, 255).astype('uint8')); print(round(time.time() - t0, 1), 's')
