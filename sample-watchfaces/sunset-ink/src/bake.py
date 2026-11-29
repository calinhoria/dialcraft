"""Bake the static ink (roses, hibiscus, icons, swashes, dividers) into the scene as a multiply blend, so the skin texture shows through like a real tattoo.
python3 src/bake.py   (reads art/scene_base.png, art/o_*.png and the centres in config.json; writes art/scene.png)"""
from PIL import Image, ImageFilter
import numpy as np, json, os
FACE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
K = json.load(open(FACE + '/src/config.json'))['consts']
OP = float(os.environ.get('INK_OP', 0.9))        # ink opacity
PIECES = [('HIB', 'o_hibiscus'), ('ROSEL', 'o_roseL'), ('ROSER', 'o_roseR'), ('THERMO', 'o_thermo'), ('BATI', 'o_battery'), ('FEET', 'o_feet'), ('HEART', 'o_heart'),
          ('SW_T', 'o_swashA'), ('SW_B', 'o_swashB'), ('SW_S', 'o_swashS'), ('SW_H', 'o_swashH'), ('DIV1', 'o_divtall'), ('DIV2', 'o_divtall')]
base = np.array(Image.open(FACE + '/art/scene_base.png').convert('RGB')).astype(float)
for key, f in PIECES:
    im = Image.open(FACE + '/art/%s.png' % f).convert('RGBA'); w, h = im.size; cx, cy = K[key]
    x0, y0 = int(round(cx - w / 2)), int(round(cy - h / 2))
    op = {'o_hibiscus': 0.78, 'o_divtall': 0.7}.get(f, OP)   # the reference's hibiscus and dividers are faint
    a = np.array(im.getchannel('A').filter(ImageFilter.GaussianBlur(0.35))).astype(float) / 255 * op
    ink = np.array(im.convert('RGB')).astype(float) / 255
    if f == 'o_hibiscus':   # the reference's hibiscus is faint brown line art, not a coral flower
        g = ink.mean(2, keepdims=True); ink = np.clip(0.10 + g * 0.55, 0, 1) * np.array([1.0, 0.86, 0.8])
    X0, Y0, X1, Y1 = max(x0, 0), max(y0, 0), min(x0 + w, 390), min(y0 + h, 450)
    sub = base[Y0:Y1, X0:X1]; aa = a[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0, None]; ii = ink[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]
    base[Y0:Y1, X0:X1] = sub * (1 - aa) + sub * ii * aa          # multiply: the skin shows through the ink
Image.fromarray(np.clip(base, 0, 255).astype(np.uint8)).save(FACE + '/art/scene.png')
print('baked', len(PIECES), 'pieces, opacity', OP)
