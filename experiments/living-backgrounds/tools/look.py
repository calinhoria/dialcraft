import sys, numpy as np
from PIL import Image
sys.path.insert(0, __file__.rsplit('/', 1)[0]); from scenes import *
o = Image.new('RGB', (5 * 216, 3 * 257))
for j, (n, C) in enumerate(SCENES.items()):
    c = C()
    for i, (t, b) in enumerate([(0, 0), (.3, 0), (.5, 1), (.5, 2), (.8, 3)]): o.paste(Image.fromarray(c.frame(t, b).astype('uint8')).resize((216, 257)), (i * 216, j * 257))
o.save('build/look.png')
