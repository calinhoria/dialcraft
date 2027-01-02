"""show.py digits pictures.. -> build/water/show.png: three times the size, above the wish, below what the rectangles show"""
import sys, os, pickle; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from stone import *; import film; from water import play, B
rows = []
for c in sys.argv[1]:
    r = pickle.load(open(f'{B}/{c}.pkl', 'rb')); P = play(r['R'], r['start']); z, al = stone(c, r['wet']); o = gorge()[:CH, 128:128 + CW] * .6 * (1 - al[..., None]) + z * al[..., None]
    for X in ((r['M'], P) if os.environ.get('BOTH') else (P,)): rows.append(np.concatenate([np.where(X[int(k)][..., None] > 0, film.TONES[X[int(k)]] / 255, o) for k in sys.argv[2:]], 1))
a = (np.concatenate(rows).clip(0, 1) * 255).astype('uint8'); m = int(os.environ.get('ZOOM', 3)); Image.fromarray(a).resize((a.shape[1] * m, a.shape[0] * m), Image.NEAREST).save('build/water/show.png')
