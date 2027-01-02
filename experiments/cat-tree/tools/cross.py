"""load(path) -> frames [n, 240, 427, 4] premultiplied, own colours, 24 a second, from a video with a fixed camera; place(F) -> how far the body has gone (px of those frames)"""
import numpy as np, cv2
def load(path):
    v = cv2.VideoCapture(path); F = []
    while True:
        ok, p = v.read()
        if not ok: return np.stack(F)
        p = p[..., ::-1].astype('float32') / 255; k = (p[..., 1] - np.maximum(p[..., 0], p[..., 2])) / np.maximum(p[..., 1], .05); a = 1 - np.clip((k - .08) / .24, 0, 1); n, lab, st, _ = cv2.connectedComponentsWithStats((a > .6).astype('uint8')); a = a * cv2.dilate((np.isin(lab, [i for i in range(1, n) if st[i][4] > 1500])).astype('uint8'), np.ones((5, 5)))
        p[..., 1] = np.minimum(p[..., 1], p[..., 0] * .55 + p[..., 2] * .45); a = np.clip((a - .35) / .6, 0, 1); F.append(cv2.resize(np.dstack([p * a[..., None], a]).astype('float32'), (427, 240), interpolation=cv2.INTER_AREA))
def grey(f): return (cv2.cvtColor(f[..., :3], cv2.COLOR_RGB2GRAY) * 255).clip(0, 255).astype('uint8')
def place(F):
    s = [0.]
    for a, b in zip(F[:-1], F[1:]):
        m = (a[..., 3] > .9) & (b[..., 3] > .9); m[:95] = 0; m[165:] = 0; f = cv2.calcOpticalFlowFarneback(grey(a), grey(b), None, .5, 4, 21, 4, 7, 1.5, 0)[..., 0]; s.append(float(np.median(f[m])) if m.sum() > 400 else 0.)
    return np.cumsum(s)
