"see.py first last step [x y x2 y2 zoom]: pictures of the film side by side -> build/see.png"
import sys, numpy as np; from PIL import Image
a = list(map(int, sys.argv[1:])); f = np.load('build/film.npy'); b = a[3:7] or [0, 0, 432, 514]; z = a[7] if len(a) > 7 else 1; c = [f[i][b[1]:b[3], b[0]:b[2]] for i in range(*a[:3])]; n = 6 if len(c) > 4 else len(c); c += [c[0] * 0] * (-len(c) % n)
im = Image.fromarray(np.concatenate([np.concatenate(c[i:i + n], 1) for i in range(0, len(c), n)])); im.resize((im.width * z, im.height * z), 0).save('build/see.png')
