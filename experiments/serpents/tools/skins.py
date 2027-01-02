"""skins.py: eight snakes out of four: the second four are the first in other colours (a mixing of the channels; the eyes stay as they are)"""
from serpents import *
SKINS = [('emerald', None), ('coral', None), ('python', None), ('blue', None), ('emerald', [(0, .62, 0), (1, 0, 0), (.1, .9, .1)]), ('coral', [(.12, .80, 0), (.78, .10, 0), (.86, .10, 0)]), ('python', [(1, 0, 0), (0, .55, .42), (0, .75, .38)]), ('blue', [(0, 0, 1), (0, 1, 0), (1, 0, 0)])]
def skin(h, rgb): m = SKINS[h][1]; return rgb if m is None else np.clip(rgb @ np.array(m, 'float32').T, 0, 1)
def faces():
    H = heads(); out = []
    for h, (k, m) in enumerate(SKINS):
        a = H[k]; n, w = a.shape[:2]; yy, xx = np.mgrid[:n, :w]; eye = sum(np.clip(1.35 - np.hypot((xx / w - x) / .052, (yy / n - .44) / .088), 0, .3) / .3 for x in (.232, .795)).clip(0, 1)[..., None]; out.append(np.dstack([a[..., :3] * eye + skin(h, a[..., :3]) * (1 - eye), a[..., 3]]))
    return out
