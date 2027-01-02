"""pics.py: the pictures of the face -> build/face/*.png and geo.json: back, digit_0..9 (cell 176 x 220), aod_0..9, rim_0 6 8 9 (what lies in front of the peeking cat), sleeper, cat (the sleeper without its shadow)"""
import numpy as np, cv2, os, json; from PIL import Image; HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); O = HERE + '/build/face'; os.makedirs(O, exist_ok=True); L = lambda n: np.asarray(Image.open(f'{HERE}/sheets/{n}.png').convert('RGB')).astype('float32') / 255
CW, CH = 176, 220; X, Y = (36, 212), (28, 248); geo = dict(x=X, y=Y, w=CW, h=CH, holes={})
def save(n, a): Image.fromarray(np.rint(np.clip(a, 0, 1) * 255).astype('uint8')).save(f'{O}/{n}.png', optimize=True)
old = L('room'); D = L('digits'); SX, SY = .598, .505
def nook(x0, y0, x1, y1, at): # the glowing inside of an old hole, carried on a little under its rim
    c = old[y0 - 30:y1 + 30, x0 - 30:x1 + 30]; g = (cv2.GaussianBlur(c, (0, 0), 3).max(-1) < .6).astype('uint8'); _, lab = cv2.connectedComponents(g); m = (lab == lab[at[1] - y0 + 30, at[0] - x0 + 30]).astype('uint8'); cy = int((y1 - y0) * (.76 if y1 - y0 > 200 else .72)) + 30
    cushion = np.zeros_like(m); cv2.ellipse(cushion, ((x1 - x0) // 2 + 30, y1 - y0 + 30 - (y1 - y0) // (8 if y1 - y0 > 200 else 7)), (int((x1 - x0) * .44), (y1 - y0) // (8 if y1 - y0 > 200 else 7)), 0, 0, 360, 1, -1); m = cv2.erode(m, np.ones((9, 9))) | cushion
    f = cv2.inpaint(np.rint(c * 255).astype('uint8'), (1 - m).astype('uint8'), 7, cv2.INPAINT_TELEA).astype('float32') / 255; return f[18:-18, 18:-18], cushion[18:-18, 18:-18].astype('float32')
deep, small = nook(710, 230, 858, 512, (785, 330)), nook(724, 795, 862, 910, (793, 830))
for i in range(10):
    c = D[512 * (i // 5):512 * (i // 5 + 1), round(307.2 * (i % 5)):round(307.2 * (i % 5 + 1))]; key = np.clip((np.minimum(c[..., 0], c[..., 2]) - c[..., 1] - .22) / .35, 0, 1); a = 1 - key; n, lab, st, _ = cv2.connectedComponentsWithStats((a > .5).astype('uint8')); big = 1 + st[1:, 4].argmax(); a *= cv2.dilate((lab == big).astype('uint8'), np.ones((3, 3)))
    x, y, w, h, _ = st[big]; x, y, w, h = x - 3, y - 3, w + 6, h + 6; x, y = max(x, 0), max(y, 0); c, a = c[y:y + h, x:x + w].copy(), a[y:y + h, x:x + w]; low = np.minimum(c[..., 0], c[..., 2]); tint = c[..., 1] * 1.14; edge = cv2.erode((a > .97).astype('uint8'), np.ones((5, 5))) == 0; c[..., 2] = np.where(edge, np.minimum(c[..., 2], c[..., 1] * .9), c[..., 2]); c[..., 0] = np.where(edge, np.minimum(c[..., 0], tint), c[..., 0])
    W, H = round(w * SX), round(h * SY); q = cv2.resize(np.dstack([c * a[..., None], a]), (W, H), interpolation=cv2.INTER_AREA); cell = np.zeros((CH, CW, 4), 'float32'); ox, oy = (CW - W) // 2, (CH - H) // 2; cell[oy:oy + H, ox:ox + W] = q
    n, lab, st, _ = cv2.connectedComponentsWithStats((cell[..., 3] < .5).astype('uint8')); holes = [st[j] for j in range(1, n) if st[j][4] > 600 and lab[0, 0] != j]; holes.sort(key=lambda s: s[1]); full = cell.copy()
    for k, (hx, hy, hw, hh, _) in enumerate(holes):
        if i == 4: continue
        pic, cu = deep if i == 0 else small; m = 5; z = cv2.resize(pic, (hw + 2 * m, hh + 2 * m), interpolation=cv2.INTER_AREA); cu = cv2.resize(cu, (hw + 2 * m, hh + 2 * m), interpolation=cv2.INTER_AREA); s = np.s_[hy - m:hy + hh + m, hx - m:hx + hw + m]; al = cell[s][..., 3:]; full[s] = np.dstack([cell[s][..., :3] + z * (1 - al), np.ones(al.shape[:2])])
        if k == len(holes) - 1: # the lowest hole is the one the cat uses; in the small ones the cushion lies in front of it
            M = 14; B = 36 if i else M; s = np.s_[hy - M:hy + hh + B, hx - M:hx + hw + M]; r = cell[s].copy()
            if i: t = np.zeros(r.shape[:2] + (4,), 'float32'); t[M - m:M + hh + m, M - m:M + hw + m] = np.dstack([z * cu[..., None], cu]); r = np.dstack([r[..., :3] + t[..., :3] * (1 - r[..., 3:]), r[..., 3] + t[..., 3] * (1 - r[..., 3])])
            save(f'rim_{i}', np.dstack([r[..., :3] / np.maximum(r[..., 3:], .004), r[..., 3]])); ys, _ = np.nonzero(cu > .5); geo['holes'][str(i)] = dict(x=int(hx), y=int(hy), w=int(hw), h=int(hh), top=int(hy - m + ys.min()), m=M)
    save(f'digit_{i}', np.dstack([full[..., :3] / np.maximum(full[..., 3:], .004), full[..., 3]])); solid = full[..., 3]; e = solid * (1 - cv2.GaussianBlur(cv2.erode((cell[..., 3] > .5).astype('float32'), np.ones((9, 9))), (0, 0), .7)) * np.clip(cell[..., 3], 0, 1); save(f'aod_{i}', np.dstack([np.ones((CH, CW, 3)) * np.array([.50, .37, .24]), e])); geo.setdefault('size', {})[str(i)] = [W, H]
yy, xx = np.mgrid[:514, :432].astype('float32'); room = cv2.resize(L('empty-room'), (432, 514), interpolation=cv2.INTER_AREA) * .84
for x in X: room *= 1 - .55 * np.exp(-((xx - x - CW / 2) / 62) ** 2 - ((yy - 466) / 9) ** 2)[..., None]
save('back', room); z = np.load(HERE + '/build/sleeper.npy'); A = np.load(HERE + '/build/cut-sleep.npy', mmap_mode='r') if os.path.exists(HERE + '/build/cut-sleep.npy') else None
un = lambda q: np.dstack([q[..., :3] / np.maximum(q[..., 3:], .004), q[..., 3]]); yy_, xx_ = np.nonzero(z[..., 3] > .02); b = [int(xx_.min()), int(yy_.min()), int(xx_.max() + 1), int(yy_.max() + 1)]; save('sleeper', un(z[b[1]:b[3], b[0]:b[2]])); geo['sleeper'] = b
json.dump(geo, open(O + '/geo.json', 'w')); print(geo)
