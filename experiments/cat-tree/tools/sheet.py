"""cut(name, cols, rows) -> [n, h, w, 4] premultiplied frames from a magenta sheet; between(a, b, t) -> picture in between, by optical flow"""
import numpy as np, cv2, os; from PIL import Image; HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def cut(name, cols, rows):
    p = np.asarray(Image.open(f'{HERE}/sheets/{name}.png').convert('RGB')) / 255.; m = np.minimum(p[..., 0], p[..., 2]) - p[..., 1]; a = 1 - np.clip((m - .12) / .6, 0, 1); K = np.array([.994, .01, .992])
    from scipy.ndimage import distance_transform_edt as far # the rim takes the colour of the fur just inside it, so no magenta stays
    ix = far(cv2.erode((a > .97).astype('uint8'), np.ones((3, 3))) == 0, return_distances=False, return_indices=True); c = p[ix[0], ix[1]]; pink = np.clip(np.minimum(c[..., 0] * .8, c[..., 2]) - c[..., 1] * 1.05, 0, 1); c[..., 2] -= pink
    a = np.clip((a - .3) / .6, 0, 1); q = np.dstack([c * a[..., None], a]).astype('float32')
    H, W = a.shape; n, lab, st, ce = cv2.connectedComponentsWithStats((a > .3).astype('uint8')); out = [None] * (cols * rows); h, w = round(H / rows), round(W / cols); own = {}
    for i in range(1, n): # every piece belongs to the cell its centre lies in
        if st[i][4] > 12: own.setdefault(min(rows - 1, int(ce[i][1] * rows / H)) * cols + min(cols - 1, int(ce[i][0] * cols / W)), []).append(i)
    for k in range(cols * rows):
        m = cv2.dilate(np.isin(lab, own[k]).astype('uint8'), np.ones((5, 5))) > 0; y0, x0 = round(k // cols * H / rows) - 20, round(k % cols * W / cols) - 20; f = np.pad(q * m[..., None], ((40, 40), (40, 40), (0, 0))); out[k] = f[y0 + 40:y0 + 40 + h + 40, x0 + 40:x0 + 40 + w + 40]
    return np.stack(out)
def between(a, b, t):
    if t < .02: return a
    g = lambda f: (cv2.cvtColor(f[..., :3], cv2.COLOR_RGB2GRAY) * 255 + (1 - f[..., 3]) * 90).clip(0, 255).astype('uint8'); D = lambda u, v: cv2.calcOpticalFlowFarneback(g(u), g(v), None, .5, 4, 21, 4, 7, 1.5, 0); h, w = a.shape[:2]; y, x = np.mgrid[:h, :w].astype('float32')
    f, r = D(a, b), D(b, a); W = lambda p, f, t: cv2.remap(p, (x - f[..., 0] * t).astype("float32"), (y - f[..., 1] * t).astype("float32"), cv2.INTER_LINEAR); return W(a, f, t) * (1 - t) + W(b, r, 1 - t) * t
