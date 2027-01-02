"""look.py digits pictures.. -> build/water/look.png: the wish (not yet rectangles) enlarged"""
import sys, os, time, pickle; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import numpy as np; from PIL import Image; from concurrent.futures import ProcessPoolExecutor; import film; from stone import *
def one(c): r = film.loop(c); T, was = [], None; 
if __name__ == '__main__':
    ds = sys.argv[1]; ks = [int(v) for v in sys.argv[2:]] or [30, 70]; t0 = time.time()
    with ProcessPoolExecutor(6) as ex: R = dict(zip(ds, ex.map(film.loop, ds)))
    print(round(time.time() - t0), 's'); tiles = []
    for c in ds:
        r = R[c]; wet = np.clip(G((r[0] > film.LOW).mean(0), 1.5) * 2.2, 0, 1) * r[3]; o = gorge()[:CH, 128:128 + CW] * .6; z, al = stone(c, wet); o = o * (1 - al[..., None]) + z * al[..., None]; L = []
        print(c, 'cover %.2f' % ((r[0] > film.LOW) & r[3]).mean(0).sum().__truediv__(r[3].sum()), 'sites', [(s['x'], s['y'], s['land'], s['main'], s['crown'], 0 if s['main'] else int((s['w'] > 0).sum())) for s in r[2]])
        for k in ks: T, _ = film.tones(*r, k); q = np.where(T[..., None] > 0, film.TONES[T] / 255, o); L.append(q)
        tiles.append(np.concatenate(L, 1))
    a = (np.concatenate(tiles, 0).clip(0, 1) * 255).astype('uint8'); Image.fromarray(a).resize((a.shape[1] * 3, a.shape[0] * 3), Image.NEAREST).save('build/water/look.png')
