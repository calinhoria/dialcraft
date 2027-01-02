import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from jelly import *; D = cut(); o = np.zeros((2 * CH, 5 * CW, 3))
for i, d in enumerate(D): b = Body(d); print(i, b.f.round(1)); o[i // 5 * CH:][:CH, i % 5 * CW:][:, :CW] = (lambda a, t, g: colour([0, 1, 2, 3][i % 4], a, with_bubbles(d, t), g))(*b.picture())
Image.fromarray(o.clip(0, 255).astype('uint8')).save(HERE + '/build/ten-digits.png')
