import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from tree import *; from concurrent.futures import ProcessPoolExecutor
def plant():
    n = Tree(); n.twig((452, 30), 2.72, 7, 42, .05, 60, 0); n.twig((-20, 150), .55, 6, 42, -.06, 58, .25); n.twig((450, 300), 2.5, 6, 44, .03, 60, .1); n.twig((-22, 420), .15, 4, 42, -.1, 56, .4, False)
    f = Tree(); [f.twig(r, a, 5, 50, c, 74, l) for r, a, c, l in (((150, -40), 1.2, .1, .3), ((470, 190), 2.9, -.05, 0), ((-40, 300), .4, .05, .5), ((330, 540), -1.9, .1, .2))]; return n, f
def one(q):
    n, f, a, la, b, lb, T, bird = q; x, p = draw(n, a, la); y, _ = draw(f, b, lb); x = G(x, 3.0); y = G(y, 9); v = 1 - (1 - .8 * x) * (1 - .36 * y)
    return np.clip(v, 0, 1)[40:-40, 40:-40]
LEVEL = (.17, .48)
def tones(v): return sum((v > l).astype('uint8') for l in LEVEL)
TONE = np.array([(255, 255, 221), (238, 221, 187), (187, 187, 136), (119, 119, 85)], 'uint8')
if __name__ == '__main__':
    t0 = time.time(); n, f = plant(); print('joints', len(n.par), len(f.par), 'leaves', len(n.leaf), len(f.leaf)); a, la = shake(n, 'gust'); b, lb = shake(f, 'gust'); print('sim', round(time.time() - t0, 1)); I = range(N) if len(sys.argv) < 2 else [0, 4, 8, 50, 54, 58, 62, 66]
    with ProcessPoolExecutor() as ex: V = np.array(list(ex.map(one, [(n, f, a[i], la[i], b[i], lb[i], i, None) for i in I], chunksize=4)))
    q = tones(V); print('share of the tones', [round(float((q == i).mean()), 2) for i in range(3)], round(time.time() - t0, 1)); np.save('build/gust.npy', q)
    sys.path.insert(1, '../ink-windows/tools'); from paper import mask, CW, CH, XS, YS
    h = np.zeros((H, W)); [h.__setitem__((slice(YS[i // 2], YS[i // 2] + CH), slice(XS[i % 2], XS[i % 2] + CW)), mask(c)) for i, c in enumerate('1009')]
    def pic(k): c = TONE[q[k]].astype(float); w = c * .14 + np.array([6, 50, 36]) * .86; return (w * (1 - h[..., None]) + c * h[..., None]).astype('uint8')
    Image.fromarray(np.concatenate([np.concatenate([pic(k) for k in range(r, r + 4)], 1) for r in (0, 4)])).save('build/look.png')
