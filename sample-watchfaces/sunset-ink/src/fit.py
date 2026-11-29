"""Find, for every ornament / icon, the offset (within +-R px) at which its ink best covers the reference's ink; prints new centres for config.json.
Digit areas are excluded (they would pull the roses). python3 src/fit.py"""
from PIL import Image
import numpy as np, json, os
FACE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
cfg = json.load(open(FACE + '/src/config.json'))['consts']
ref = np.array(Image.open(FACE + '/sheets/reference.png').convert('RGB')).astype(float)
R, G, B = ref[..., 0], ref[..., 1], ref[..., 2]
lum = ref.mean(2)
inkref = ((lum < 95) | ((R > 175) & (G < 90) & (B < 100)) | ((G > R + 8) & (G > 100))).astype(float)
# the time digits and the date text are not ornaments: leave them out of the score
ex = [(51, 134, 195, 224), (212, 138, 344, 232), (125, 83, 289, 116)]
valid = np.ones_like(inkref)
for x0, y0, x1, y1 in ex: valid[y0:y1, x0:x1] = 0
ORN = {'o_hibiscus': 'HIB', 'o_roseL': 'ROSEL', 'o_roseR': 'ROSER', 'o_thermo': 'THERMO', 'o_battery': 'BATI', 'o_feet': 'FEET', 'o_heart': 'HEART',
       'o_swashA': 'SW_T', 'o_swashB': 'SW_B', 'o_swashS': 'SW_S', 'o_swashH': 'SW_H'}
RAD = int(os.environ.get('RAD', 10))
new = {}
for f, key in ORN.items():
    im = np.array(Image.open(FACE + '/art/%s.png' % f).convert('RGBA')).astype(float) / 255
    a = im[..., 3] > 0.5; h, w = a.shape; cx, cy = cfg[key]
    best = None
    for dy in range(-RAD, RAD + 1):
        for dx in range(-RAD, RAD + 1):
            x0 = int(round(cx - w / 2)) + dx; y0 = int(round(cy - h / 2)) + dy
            if x0 < 0 or y0 < 0 or x0 + w > 390 or y0 + h > 450: continue
            win = inkref[y0:y0 + h, x0:x0 + w]; v = valid[y0:y0 + h, x0:x0 + w]
            sc = (win * a * v).sum() - 0.6 * ((1 - win) * a * v).sum()
            if best is None or sc > best[0]: best = (sc, dx, dy)
    new[key] = [cx + best[1], cy + best[2]]
    print('%-6s %-10s shift %+d,%+d   centre %s -> %s' % (key, f, best[1], best[2], cfg[key], new[key]))
json.dump(new, open(FACE + '/src/fit.json', 'w'))
