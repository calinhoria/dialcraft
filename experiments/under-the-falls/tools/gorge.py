"""Still: the stone digits in the gorge -> build/gorge-still.png"""
import numpy as np; from PIL import Image, ImageDraw, ImageFont; from scipy.ndimage import gaussian_filter as G, label
HH, WW = 514, 432
def digits(tall=202, wide=168):
    a = np.asarray(Image.open('art/ten.png').convert('RGB')) / 255.; mag = np.minimum(a[..., 0], a[..., 2]) - a[..., 1]; al = np.clip((.5 - mag) / .35, 0, 1); q = a.copy(); sp = np.clip(mag, 0, 1) * (al < 1); q[..., 0] -= sp; q[..., 2] -= sp; L, k = label(al > .5); n = np.bincount(L.ravel()); ids = sorted([i for i in range(1, k + 1) if n[i] > 9000], key=lambda i: (np.argwhere(L == i).mean(0)[0] > a.shape[0] / 2, np.argwhere(L == i).mean(0)[1])); assert len(ids) == 10; out = []
    for i in ids:
        y, x = np.nonzero(L == i); c = np.s_[y.min() - 2:y.max() + 3, x.min() - 2:x.max() + 3]; z = np.dstack([q[c] * al[c][..., None], al[c]]).clip(0, 1); h = tall; w = round(z.shape[1] * tall / z.shape[0] * .98); out.append(np.dstack([np.asarray(Image.fromarray(z[..., j].astype('float32')).resize((min(w, wide), h), Image.LANCZOS)) for j in range(4)]).clip(0, 1))
    return out
def gorge(): return np.asarray(Image.open('art/gorge.png').convert('RGB').resize((WW, HH), Image.LANCZOS)) / 255.
def lay(o, z, cx, y):
    h, w = z.shape[:2]; x = round(cx - w / 2); s = np.zeros((HH, WW)); s[y:y + h, x:x + w] = z[..., 3]; o *= 1 - .75 * G(np.roll(s, (7, 6), (0, 1)), 6)[..., None]; c = o[y:y + h, x:x + w]; c[:] = c * (1 - z[..., 3:]) + z[..., :3] * .92
if __name__ == '__main__':
    D = digits(); o = gorge() ** .8 * 1.15; [lay(o, D[d], cx, y) for d, cx, y in ((1, 126, 42), (0, 306, 42), (0, 126, 254), (9, 306, 254))]
    Y, X = np.mgrid[:HH, :WW]; d = np.hypot(np.maximum(0, 106 - np.minimum(X, 431 - X)), np.maximum(0, 106 - np.minimum(Y, 513 - Y))); o = o * np.clip(106.5 - d, 0, 1)[..., None]; Image.fromarray((o.clip(0, 1) * 255).astype('uint8')).save('build/gorge-still.png')
