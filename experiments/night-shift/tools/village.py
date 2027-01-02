"""The ten houses of art/houses.png: cells of 176 x 232, where the snow lies, the rooms, who lives where. All places below are points of houses.png at a width of 1635."""
import numpy as np; from PIL import Image
from scipy.ndimage import label, binary_erosion, binary_dilation, gaussian_filter as G
CW, CH, XS, YS, SC = 176, 232, (40, 216), (4, 240), .5
FLOORS = {0: [(216, 238)], 1: [(236, 252)], 2: [(171, 189), (321, 338)], 3: [(171, 192), (319, 336)], 4: [(178, 195), (326, 343)], 5: [(662, 682)], 6: [(675, 692)], 7: [(644, 662)], 8: [(664, 690), (770, 786)], 9: [(668, 690)]}
FOLK = { # walk, cat: from, to, foot; climb: x, highest foot, lowest foot; dance, cello: x, foot
 0: [('climb', 314, 232, 412), ('walk', 105, 285, 436), ('cat', 75, 150, 217)], 1: [('climb', 563, 255, 440), ('cello', 508, 237), ('cat', 482, 560, 446)], 2: [('dance', 800, 171), ('walk', 695, 925, 447), ('cat', 765, 845, 321)],
 3: [('climb', 1211, 190, 316), ('walk', 1035, 1175, 172), ('cat', 1030, 1230, 446)], 4: [('climb', 1548, 200, 440), ('cello', 1470, 180), ('walk', 1355, 1510, 326)], 5: [('climb', 187, 684, 772), ('cat', 75, 270, 661), ('walk', 75, 285, 916)],
 6: [('climb', 394, 694, 788), ('cello', 478, 675), ('walk', 395, 620, 916)], 7: [('walk', 695, 845, 643), ('cat', 765, 835, 911), ('climb', 882, 668, 766)], 8: [('climb', 1056, 682, 745), ('walk', 1005, 1235, 914), ('cat', 1185, 1235, 769)], 9: [('climb', 1561, 694, 850), ('walk', 1345, 1540, 914), ('cat', 1330, 1392, 668)]}
SKY = np.array([0, 0, 34]) / 255
def cells():
    im = Image.open('art/houses.png').convert('RGB'); im = im.resize((1635, round(im.height * 1635 / im.width)), Image.LANCZOS); a = np.asarray(im) / 255.; med = np.median(a[:6].reshape(-1, 3), 0); d = np.abs(a - med).max(-1)
    L, k = label(d < .13); n = np.bincount(L.ravel()); big = [i for i in range(1, k + 1) if n[i] > 2600]; H = ~np.isin(L, big); M, k = label(H); n = np.bincount(M.ravel()); ids = sorted([i for i in range(1, k + 1) if n[i] > 20000], key=lambda i: (np.argwhere(M == i).mean(0)[0] > 480, np.argwhere(M == i).mean(0)[1])); assert len(ids) == 10, [n[i] for i in ids]; out = []
    for v, i in enumerate(ids):
        m = M == i; y, x = np.where(m); x0, x1, y1 = x.min(), x.max() + 1, y.max() + 1; ox = (x0 + x1) / 2 - CW / SC / 2; oy = y1 - CH / SC; soft = np.clip(G(m.astype(float), .9) * 1.7 - .5, 0, 1); w, h = round(CW / SC), round(CH / SC); X, Y = round(ox), round(oy)
        big_ = np.zeros((h, w, 4)); ys, xs = np.mgrid[Y:Y + h, X:X + w]; ok = (ys >= 0) & (ys < a.shape[0]) & (xs >= 0) & (xs < 1635); big_[ok] = np.dstack([a, soft])[ys[ok], xs[ok]]; big_[..., :3] *= big_[..., 3:]
        s = np.dstack([np.asarray(Image.fromarray(big_[..., c].astype('float32')).resize((CW, CH), Image.LANCZOS)) for c in range(4)]).clip(0, 1); s[..., :3] = np.where(s[..., 3:] > .01, s[..., :3] / np.maximum(s[..., 3:], .01), 0).clip(0, 1); tr = lambda x, y, X=X, Y=Y: ((x - X) * SC, (y - Y) * SC); out.append(dict(pic=s, tr=tr, top=round((y.min() - Y) * SC)))
    return out
def merge(m, tol=1): # rows of a mask -> few rectangles x y w h
    R = []; live = []
    for y in range(m.shape[0]):
        e = np.flatnonzero(np.diff(np.concatenate([[0], m[y].astype(int), [0]]))); new = []
        for a, b in zip(e[::2], e[1::2]):
            r = next((r for r in live if abs(r[0] - a) <= tol and abs(r[0] + r[2] - b) <= tol), None)
            if r: r[3] += 1
            else: r = [int(a), y, int(b - a), 1]; R.append(r)
            new.append(r)
        live = new
    return R
def caps(c, v): # the snow: layers of runs x y w shade, from the roof upwards, and the chimney
    s = c['pic'][..., 3] > .5; r = np.random.default_rng(v); air = ~s; ch = np.flatnonzero(s[c['top'] + 3]); cx = int(ch.mean()); E = {}
    for x in range(CW):
        for y in np.flatnonzero(s[1:, x] & ~s[:-1, x]) + 1:
            if air[max(0, y - 13):y - 1, x].all() and not (y < c['top'] + 6): E[(x, int(y))] = 1
    m = np.zeros((CH, CW), bool); [m.__setitem__((y, x), True) for x, y in E]; L, k = label(binary_dilation(m, np.ones((7, 3)))); cols = {}; [cols.setdefault(L[y, x], []).append((x, y)) for x, y in E]; b = G(r.normal(size=CW), 4) * 4; layers = [[] for _ in range(7)]
    for p in cols.values():
        xs = [x for x, _ in p]
        if len(xs) < 11: continue
        H = {x: 7 * min(1, (min(x - min(xs), max(xs) - x) + .6) / 7) ** .5 * (.9 + .2 * np.clip(b[x], -1, 1)) for x in xs}
        for z in range(7):
            pts = sorted((y - 1 - z, x) for x, y in p if H[x] > z + .4 and y - 1 - z >= 0); i = 0
            while i < len(pts):
                j = i
                while j + 1 < len(pts) and pts[j + 1] == (pts[j][0], pts[j][1] + 1): j += 1
                layers[z] += [pts[i][1], pts[i][0] + (1 if z == 0 else 0) * 0, j - i + 1, 1 if z < 2 else 0]; i = j + 1
    return [l for l in layers if l], cx
def rooms(c, v):
    s = binary_erosion(c['pic'][..., 3] > .5, iterations=8); out = []; cut = [0] + [q for a, b in FLOORS[v] for q in (round(c['tr'](0, a)[1]) + 1, round(c['tr'](0, b)[1]))] + [CH]
    for a, b in zip(cut[::2], cut[1::2]): m = s.copy(); m[:a] = 0; m[b:] = 0; out.append([int(q) for r in merge(m, 2) if r[2] > 2 for q in r])
    return out
def folk(c, v):
    o = []; room = binary_erosion(c['pic'][..., 3] > .5, iterations=8)
    def fits(x, y, w, h): z = room[y - h:y - 3, max(0, x - w):x + w]; return z.size and z.mean() > .97
    for f in FOLK[v]:
        t = c['tr']
        if f[0] in ('walk', 'cat'): # the way ends where the body would touch a wall
            a, b, y = round(t(f[1], 0)[0]), round(t(f[2], 0)[0]), round(t(0, f[3])[1]); w, h = (8, 40) if f[0] == 'walk' else (13, 18); ok = [x for x in range(a - 4, b + 5) if fits(x, y, w, h)]; a, b = (ok[0], ok[-1]) if ok else (a, b); o.append([f[0], a, b, y])
        elif f[0] == 'climb': o.append([f[0], round(t(f[1], 0)[0]), round(t(0, f[2])[1]), round(t(0, f[3])[1])])
        else: o.append([f[0], round(t(f[1], 0)[0]), round(t(0, f[2])[1])])
    return o
if __name__ == '__main__':
    import night; S = night.sprites([52, 50, 58, 25, 54]); R = dict(walk=0, climb=1, dance=2, cat=3, cello=4); C = cells(); o = np.broadcast_to(SKY, (CH * 2 + 8, CW * 5 * 2, 3)).copy(); tot = []
    for v, c in enumerate(C):
        for half in (0, 1):
            x0, y0 = v % 5 * CW + half * CW * 5, v // 5 * (CH + 8); q = o[y0:y0 + CH, x0:x0 + CW]; L, cx = caps(c, v)
            for l in L:
                for k in range(0, len(l), 4): q[l[k + 1], l[k]:l[k] + l[k + 2]] = [.93, .95, 1] if l[k + 3] == 0 else [.68, .76, .93]
            p = c['pic']; q[:] = q * (1 - p[..., 3:]) + p[..., :3] * p[..., 3:]; RM = rooms(c, v)
            if half == 0:
                for f in folk(c, v):
                    for x, y in ([(f[1], f[3]), (f[2], f[3])] if f[0] in ('walk', 'cat') else [(f[1], q) for q in f[2:]]):
                        s = S[R[f[0]]][1]; h, w = s.shape[:2]; a, b = y - h, round(x - w / 2); z = q[max(0, a):y, max(0, b):b + w]; s = s[max(0, -a):, max(0, -b):][:z.shape[0], :z.shape[1]]; z[:] = z * (1 - s[..., 3:]) + s[..., :3]
            else:
                for r in RM:
                    for k in range(0, len(r), 4): z = q[r[k + 1]:r[k + 1] + r[k + 3], r[k]:r[k] + r[k + 2]]; z[:] = z * .2 + np.array([0, .02, .1]) * .8
                tot.append((v, 'top', c['top'], 'chimney', cx, 'snow runs', [len(l) // 4 for l in L], 'room boxes', [len(r) // 4 for r in RM]))
    Image.fromarray((o * 255).astype('uint8')).save('build/houses.png'); [print(*t) for t in tot]
