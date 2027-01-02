"""carried(tex, V, n, half): the picture itself flows: copies, each carried along by the streams V(t) for 2 * half pictures, fading into each other (as in Ink Windows)"""
import numpy as np, cv2; from scipy.ndimage import gaussian_filter as G
H, W = 514, 432; Y, X = np.mgrid[:H, :W].astype('float32')
R = lambda a, y, x: cv2.remap(a, x.astype('float32'), y.astype('float32'), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
def curl(r, size): p = G(r.normal(size=(H, W)), size, mode='wrap'); gy, gx = np.gradient(p); v = np.stack([-gx, gy]); return (v / np.sqrt((v ** 2).mean())).astype('float32')
def load(f, flip=0):
    from PIL import Image; im = Image.open(f).convert('RGB'); k = max((W + 60) / im.width, (H + 60) / im.height); im = im.resize((round(im.width * k), round(im.height * k)), 3); a = np.asarray(im, 'float32')[30:30 + H, 30:30 + W] / 255
    return a[:, ::-1].copy() if flip % 2 else a
def carried(tex, V, n, half=36):
    st = {}; out = []
    for t in range(n):
        o = 0
        for c in (t // half, t // half + 1):
            age = t - (c - 1) * half; w = np.sin(np.pi * (age + .5) / (2 * half)) ** 2
            if c not in st: st[c] = [np.stack([Y, X]), 0 if c else half - 0]; a = tex[c % len(tex)]; st[c].append(a)
            s = st[c]; v = V(t); s[0] = np.stack([R(s[0][i], Y - v[0], X - v[1]) for i in (0, 1)]); o = o + w * R(s[2], s[0][0], s[0][1])
        out.append(o)
    return np.stack(out)
