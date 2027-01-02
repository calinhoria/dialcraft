"""movie.py <effect>: the same pictures through the real encoder of Dialcraft, to see what a movie (.loop) would cost instead of drawing from code; prints only"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); B = os.path.abspath('build/movie-' + sys.argv[1]); os.makedirs(B, exist_ok=True); os.environ['BUILD'] = B
import numpy as np, louver as L, cells, shutil
F = [L.flat(f, s) / 255. for f, s in getattr(L, sys.argv[1])(112)]; cut = lambda p, i: p[240 * (i // 2):240 * (i // 2) + 240, 216 * (i % 2):216 * (i % 2) + 216]
cells.encode(B + '/t.loop', {str(i): dict(plate=np.zeros((240, 216, 3)), arrive=[cut(p, i) for p in F[:12]], branches=[[cut(p, i) for p in F[12:]]]) for i in range(4)}, (216, 240), 70, fps=16, ahead=4, ming=500); shutil.rmtree(B)
