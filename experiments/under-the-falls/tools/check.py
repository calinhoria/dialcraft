import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from scene import *
for c in '0123456789':
    r = load(c); P = np.array(r['P']); M = r['M']; st = film.shape_ok(c); near = maximum = film.maximum_filter(M > 0, (3, 3, 3)); bad = (P > 0) & ~near & ~st; hole = (M > 0) & ~(P > 0) & ~st; N = len(r['R']); again = r['P'][-1]
    print(c, 'left behind outside the stone', round(bad.sum() / N, 1), 'missing strand', round(hole.sum() / N, 1), 'on stone too much', round(((P > 0) & ~near & st).sum() / N), 'round closes', (play(r['R'], again)[-1] == again).all())
print('strand from the upper to the lower canvas: pictures where last row and first row do not agree'); D = {c: load(c) for c in '0123456789'}; bad = []; off = []
for a in D:
    for b in D:
        for k in range(LOOP):
            u, l = np.array(D[a]['P'][k][255, 90:108]) > 0, np.array(D[b]['P'][(k - LAG) % LOOP][0, 90:108]) > 0; bad.append((u.sum() > 1) != (l.sum() > 1) and u.any() != l.any()); off += [abs(np.flatnonzero(u).mean() - np.flatnonzero(l).mean())] if u.any() and l.any() else []
print(round(100 * np.mean(bad), 1), '% of', len(bad), '| sideways step: mean', round(np.mean(off), 2), 'most', max(off))
for c in D: P = np.array(D[c]['P']) > 0; st = film.shape_ok(c); q = P[:, st].mean(1); print(c, 'water on the face: mean %.2f least %.2f most %.2f' % (q.mean(), q.min(), q.max()), end=' | ')
print(); print('all ten digits KB', round(sum((sum(map(len, D[c]['R'])) * 5 + 2 * LOOP) for c in D) / 1024))
