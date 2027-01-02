"""The timber digits cut from the sheet, one cell each -> plates (11, 214, 180, 3), 0..1. Outside the shape: black."""
import numpy as np
from PIL import Image
MOVE = [(-2, -1), (-1, 0), (-1, 0), (-1, 2), (-1, 0), (2, 1), (1, 0), (3, 2), (1, 3), (0, 1)] # y, x: the drawn digits back on the shapes of the guide (build/fit.py)
def plates():
    s = Image.open('art/timber.png').convert('RGB').resize((900 * 4, 428 * 4), Image.LANCZOS).resize((900, 428), Image.BOX); a = np.asarray(s).astype(float) / 255; out = [a[i // 5 * 214:i // 5 * 214 + 214, i % 5 * 180:i % 5 * 180 + 180] for i in range(10)]
    out = np.array([np.roll(p, m, (0, 1)) for p, m in zip(out, MOVE)]); return np.where(out.max(-1, keepdims=True) < .05, 0, out)
