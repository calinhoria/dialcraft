"""cat(path, seconds) -> (frames [n, h, w, 4] premultiplied, own colours, size 1/3, 24 a second; step back of the standing paws per frame in those px)"""
import numpy as np, cv2; 
def cat(path, seconds):
    v = cv2.VideoCapture(path); F = []; raw = []
    while len(F) < seconds * 24 + 2:
        ok, p = v.read()
        if not ok: break
        p = p[..., ::-1].astype('float32') / 255; k = (p[..., 1] - np.maximum(p[..., 0], p[..., 2])) / np.maximum(p[..., 1], .05); a = 1 - np.clip((k - .10) / .40, 0, 1); n, lab, st, _ = cv2.connectedComponentsWithStats((a > .5).astype('uint8')); m = cv2.dilate((lab == 1 + st[1:, 4].argmax()).astype('uint8'), np.ones((7, 7))); a = a * m
        c = p.copy(); c[..., 1] = np.minimum(c[..., 1], c[..., 0] * .55 + c[..., 2] * .45); a = np.clip((a - .25) / .6, 0, 1); q = np.dstack([c * a[..., None], a]).astype('float32'); F.append(cv2.resize(q, (427, 240), interpolation=cv2.INTER_AREA)); raw.append(cv2.cvtColor(cv2.resize(p * a[..., None], (854, 480), interpolation=cv2.INTER_AREA), cv2.COLOR_RGB2GRAY))
    step = []
    for i in range(len(F) - 1): # paws on the ground: the lowest part of every leg; the one that moves least up or down
        u, w = [(r * 255).astype('uint8') for r in raw[i:i + 2]]; f = cv2.calcOpticalFlowFarneback(u, w, None, .5, 4, 15, 4, 7, 1.5, 0); m = raw[i] > .25; y = np.nonzero(m.any(1))[0].max(); z = np.zeros_like(m); z[y - 16:y - 2] = 1; z &= m & (np.abs(f[..., 1]) < .6); x = f[..., 0][z]; step.append(np.median(x) / 2 if len(x) > 30 else np.nan)
    s = np.array(step); s = np.interp(np.arange(len(s)), np.nonzero(~np.isnan(s))[0], s[~np.isnan(s)]); return np.stack(F), s
