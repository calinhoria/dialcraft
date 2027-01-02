"""compare.py picture.. : 0 and 4, one row for each look, wish and rectangles -> build/compare.png (real size) and build/compare-big.png"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from scene import *; import scene as SC
ks = [int(v) for v in sys.argv[1:]] or [30, 66]; SC.SPRAY = spray(); D = {c: load(c) for c in '04'}; rows = []
g = Image.open('build/water-c2.gif'); old = []
for k in ks: g.seek(k); a = np.asarray(g.convert('RGB')); g.seek(128 + (k + LAG) % LOOP); b = np.asarray(g.convert('RGB')); old += [a[:256, 216:392], b[256:512, 40:216]]
rows.append(np.concatenate(old, 1))
for look in 'AB':
    for wish in (1, 0):
        film.TONES = np.array(film.LOOKS[look]); E = {c: dict(r, P=r['M'] if wish else r['P']) for c, r in D.items()}; L = []
        for k in ks: a = SC.scene('0040', E, [k])[0][0][:256, 40:216]; b = SC.scene('0040', E, [(k + LAG) % LOOP])[0][0][256:512, 40:216]; L += [a, b]
        rows.append(np.concatenate(L, 1))
a = np.concatenate(rows); Image.fromarray(a).save('build/compare.png'); b = np.concatenate([rows[0], rows[2], rows[4]]); Image.fromarray(b).resize((b.shape[1] * 3, b.shape[0] * 3), Image.NEAREST).save('build/compare-big.png')
