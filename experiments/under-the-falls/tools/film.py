"""Water that runs over the front of a fat stone digit. One digit = one movie of LOOP pictures on a canvas of 176 x 256 points (digit from row 26 on).
Above and below every digit the water falls in the column X0: all ten shapes have stone there at their top and at their bottom, so the movie of any digit
fits over that of any other. The strand that leaves at the bottom is that of the top, LAG pictures later: the lower digit runs LAG pictures behind.
Film = particles on the front (gravity, drag that is smaller where the water is thick, cohesion, pressure, edges that hold the water), free fall = strand(): every row shows what left the edge some time ago."""
import sys, os; sys.path.insert(1, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../ink-windows/tools'))
import numpy as np; from scipy.ndimage import gaussian_filter as G, distance_transform_edt as edt, label, map_coordinates, maximum_filter; from paper import mask
CW, CH, TOP, LOOP, LAG, X0, SUB = 176, 256, 26, 128, 40, 98, 3; GR = 1.24 # free fall: rows a picture faster every picture
def smooth(n, s, seed): a = G(np.random.default_rng(seed).standard_normal(n), s, mode='wrap'); return a / a.std()
# ---- how much water comes, picture by picture: a surge of 2 s, a calm with drops only ----
K = np.arange(LOOP)
def bump(a, b, e=5): d = np.minimum((K - a) % LOOP, 999); return np.clip(d / e, 0, 1) * np.clip((b - a - d) / e, 0, 1) * (d < b - a)
FLOW = np.clip(1 + .12 * smooth(LOOP, 5, 1) + .8 * bump(18, 52) - 1.0 * bump(84, 110, 4), 0, 2)
def wide(flow, seed=2): # width of the falling strand when it leaves, 0 = nothing
    w = flow ** .6 * (5.2 + 1. * smooth(LOOP, 1.3, seed)) ; w[flow < .3] = 0
    for k in (91, 97, 104): w[k] = 4; w[k + 1] = 0 # the calm: single drops
    return np.clip(w, 0, 9)
WIDE = wide(FLOW)
def leaves(w, y): # rows fallen -> pictures since it left
    return np.sqrt(np.maximum(0, y) * 2 / GR)
def strand(T, x, y0, y1, w, k, seed=4, thin=.55):
    """T: picture of tones; the water that leaves at (x, y0) with the widths w (one for every picture of the loop), seen at picture k between the rows y0 and y1.
    It gets thinner on its way, sways and breaks into drops the further it has fallen: all that belongs to the moment when the water left, so it falls with it"""
    y = np.arange(max(0, int(y0)), min(CH, int(y1))); far = np.maximum(0, y + .5 - y0); t = k - leaves(w, far); i = np.floor(t).astype(int) % LOOP; f = t - np.floor(t); a, b = w[i], w[(i + 1) % LOOP]; ww = np.where((a > 0) & (b > 0), a * (1 - f) + b * f, np.where(f < .5, a, b) * 1.)
    mix = lambda n: n[i] * (1 - f) + n[(i + 1) % LOOP] * f
    ww = ww / (1 + thin * np.sqrt(far / 30)) * (1 + .28 * mix(smooth(LOOP, .8, seed + 2))); gap = mix(smooth(LOOP, .75, seed + 3)) < -1.9 + 1.5 * np.minimum(1, far / 55); ww = np.where(gap, 0, ww); sway = mix(smooth(LOOP, 3.5, seed)) * np.minimum(1.5, .3 + far / 30); lit = mix(smooth(LOOP, .9, seed + 1))
    for r, v, s, l in zip(y, ww, sway, lit):
        if v < .7: continue
        n = max(1, int(round(v))); c = int(round(x + s - n / 2)); T[r, c:c + n] = 5
        if l > .1: m = 2 if n >= 4 else 1; T[r, c + (n - m) // 2:c + (n - m) // 2 + m] = 6
# ---- the shape ----
def shape(ch):
    m = np.zeros((CH, CW)); m[TOP:TOP + 206] = mask(ch); return m
def sites(st, ch=''):
    """the lowest points of edges that look down: (x, y, landing row or None, main, crown)"""
    runs, out = [], []; cols = {x: [y for y in range(CH - 1) if st[y, x] and not st[y + 1, x]] for x in range(CW)}
    for x in range(CW):
        for y in cols[x]:
            for r in runs:
                if r[-1][0] == x - 1 and abs(r[-1][1] - y) <= 4: r.append((x, y)); break
            else: runs.append([(x, y)])
    for r in runs:
        if len(r) < 6: continue
        xs, ys = np.array(r).T; outer = ys.max() >= TOP + 190; pts = []
        ok = [(y, x) for x, y in r if not any(0 <= x + d < CW and st[y + 2, x + d] for d in (-4, 4)) and min(x - xs[0], xs[-1] - x) >= 3 and y >= ys[np.abs(xs - x) <= 12].max() - 1]
        if outer: pts = [X0]
        for y, x in sorted(ok, key=lambda a: (-a[0], abs(a[1] - (xs[0] + 14)))):
            if all(abs(x - p) >= 32 for p in pts): pts.append(x)
        for x in pts: y = int(ys[list(xs).index(x)]); below = np.flatnonzero(st[y + 4:, x]); out.append(dict(x=x, y=y, land=int(below[0]) + y + 4 if len(below) else None, main=outer and x == X0, crown=False))
        if not ok and len(r) > 24 and not outer: # the top of a hole
            j = int(np.argmin(ys)); x, y = int(xs[np.flatnonzero(ys == ys.min())].mean()), int(ys.min()); below = np.flatnonzero(st[y + 4:, x])
            if len(below): out.append(dict(x=x, y=y, land=int(below[0]) + y + 4, main=False, crown=True))
    for c, x, y in MORE: # a place where a part of the water lets go although the edge goes on
        if c == ch: y = next(q for q in range(y, CH) if not st[q, x]) - 1; out.append(dict(x=x, y=y, land=int(np.flatnonzero(st[y + 4:, x])[0]) + y + 4, main=False, crown=True, lets=.25 if c == '2' else .5))
    return out
MORE = [('2', 138, 90), ('4', 121, 34), ('4', 106, 40)]
# where the water goes from the landing point: (sideways speed, part of it). One or two rivulets with most of the water, some thin ones
FANS = {'0': [(-10.5, .52), (4.5, .3), (12, .12), (-3, .06)], '1': [(-.5, .58), (-8, .27), (6.5, .15)], '2': [(6.5, .55), (-10.5, .33), (-2.5, .12)], '3': [(4.5, .55), (-9.5, .33), (11, .12)], '4': [(-4.5, .5), (2.2, .32), (6.5, .18)],
    '5': [(-13, .45), (6, .43), (-3, .12)], '6': [(-11.5, .58), (8.5, .3), (-2, .12)], '7': [(-1.5, .5), (10, .33), (-14, .17)], '8': [(9.5, .55), (-6.5, .33), (-13.5, .12)], '9': [(5.5, .56), (-13, .32), (12.5, .12)]}
# ---- the film ----
def simulate(ch, rate=46, seed=3, loops=2, extra=24):
    """-> thickness h (pictures, rows, columns), bright specks [(x, y, dx, dy)], sites with the water that leaves them"""
    st = shape(ch) > .5; d = np.where(st, edt(st), -edt(~st) + 1); d = G(d, .8); gy, gx = np.gradient(d); S = sites(st, ch); r = np.random.default_rng(seed + ord(ch)); n = (loops * LOOP) + extra
    for s in S: s.update(v=0., rate=0., w=np.zeros(n + 60), rest=0)
    near = np.full(CW, np.nan); rough = G(r.standard_normal((CH, CW)), (13, 7)); rough /= rough.std(); ry, rx = np.gradient(rough); w1, w2 = smooth(LOOP, 11, 8), smooth(LOOP, 11, 9); other = G(r.standard_normal((CH, CW)), (20, 8)); other /= other.std(); ox = np.gradient(other)[1]
    bowl = [(s, s['y']) for s in S if not s['crown']]; tl = np.sqrt((TOP + 5 + 29) * 2 / GR); land0 = int(np.flatnonzero(st[:, X0])[0]); delay = np.sqrt((land0 + 29) * 2 / GR)
    fans, share = np.array(FANS[ch]).T; turn = np.array([smooth(LOOP, 8, 50 + i + 7 * ord(ch)) for i in range(9)]); P = np.zeros((0, 6)); due = []; out, specks = [], [] # x y vx vy mark age
    def born(x, y, m, k, spread, big):
        m = r.poisson(m) if m < 8 else int(m)
        if m <= 0: return np.zeros((0, 6))
        if spread == 1: j = r.choice(len(fans), m, p=share / share.sum()); vx = fans[j] * (1 + .16 * turn[j, k % LOOP]) + 1.1 * turn[j + 4, k % LOOP]
        else: q = np.sin(x * 1.7) > 0; j = (r.random(m) < .2) * 1; vx = np.array([1.1, -3.1])[j] * (1 if q else -1) + .9 * turn[j, k % LOOP]
        return np.stack([x + 2.2 * r.standard_normal(m), y + r.random(m) * 3, vx + .6 * r.standard_normal(m), .5 + 1.5 * r.random(m), (r.random(m) < big) * r.random(m), np.zeros(m)], 1)
    def at(F, x, y): return map_coordinates(F, [y, x], order=1, mode='nearest')
    old = []
    for k in range(n):
        acc = np.zeros((CH, CW)); f = np.interp((k - delay) % LOOP, np.arange(LOOP + 1), np.append(FLOW, FLOW[0])); w = WIDE[int(k - delay) % LOOP]; amount = rate * (f if f > .3 else (.45 if w > 0 else 0)); P = np.concatenate([P, born(X0, land0 + 1, amount, k, 1, .02)])
        for q in [q for q in due if q[0] <= k]: P = np.concatenate([P, born(q[1], q[2] + 1, q[3], k, .3, .03)])
        due = [q for q in due if q[0] > k]
        for _ in range(SUB):
            x, y, vx, vy = P[:, 0], P[:, 1], P[:, 2], P[:, 3]; c = np.zeros((CH, CW)); np.add.at(c, (y.round().astype(int).clip(0, CH - 1), x.round().astype(int).clip(0, CW - 1)), 1.)
            acc += c
            a, b = G(c, 1.7), G(c, 5.); h = at(a, x, y); pr = np.maximum(0, a - .35); p = at(np.gradient(pr)[1], x, y); py = at(np.gradient(pr)[0], x, y); co = at(np.gradient(b)[1], x, y); D = at(d, x, y); nx, ny = at(gx, x, y), at(gy, x, y)
            hh = np.minimum(1, h / .45); end = 2.3 + 4.2 * hh; drag = .30; wob = .13 * (at(rx, x, y) * (1 + .5 * w1[k % LOOP]) + at(ox, x, y) * w2[k % LOOP]) * 6
            ax = 2.6 * co / (b.max() * .12 + .02) * .12 - 1.1 * p + wob; ay = drag * end - .5 * py
            rim = (D < 7) & (ny > .35) # above an edge that looks down: the water is led to the nearest place where it lets go
            if rim.any():
                for i in np.flatnonzero(rim):
                    best = min((abs(s['x'] - x[i]) * (.8 if s['main'] else 1) for s, sy in bowl if -4 < sy - y[i] < 14), default=None)
                    if best is not None: s = min((s for s, sy in bowl if -4 < sy - y[i] < 14), key=lambda s: abs(s['x'] - x[i]) * (.8 if s['main'] else 1)); ax[i] += .9 * np.clip((s['x'] - x[i]) / 6, -1, 1)
            vx = vx + (ax - .22 * vx) / SUB; vy = vy + (ay - drag * vy) / SUB; x = x + vx / SUB; y = y + vy / SUB
            D = at(d, x, y); g = np.hypot(at(gx, x, y), at(gy, x, y)) + 1e-6; nx, ny = at(gx, x, y) / g, at(gy, x, y) / g; out_ = D < 2.2; push = np.where(out_, 2.2 - D, 0); x = x + nx * push; y = y + ny * push; vn = np.minimum(0, vx * nx + vy * ny) * out_; vx = vx - nx * vn; vy = vy - ny * vn
            P[:, 0], P[:, 1], P[:, 2], P[:, 3] = x, y, vx, vy; gone = np.zeros(len(P), bool)
            for s in S:
                hit = (np.abs(x - s['x']) < (1.5 if s['main'] else 3)) & (y > s['y'] - 5) & (y < s['y'] + 3) & ~gone
                if s['crown']: hit &= r.random(len(P)) < s.get('lets', .06)
                s['v'] += hit.sum(); s['rate'] = s['rate'] * .97 + hit.sum() * .03 * SUB; gone |= hit
            P = P[~gone]
        P[:, 5] += 1; P = P[(P[:, 5] < 200) & (P[:, 1] < CH - 2)]; old = (old + [acc])[-4:]; out.append(G(sum(o * v for o, v in zip(old[::-1], (1, 1, .8, .5))) / 9, 1.35)); q = P[P[:, 4] > 0]; specks.append(q[:, :5].copy())
        for s in S:
            if s['main']: s['v'] = 0; continue
            s['rest'] -= 1; go = 0
            if s['land'] and s['rate'] > 1.6 and (not s['crown'] or 'lets' in s): go = min(s['v'], s['rate'] * 1.3); s['w'][k] = np.clip(1.4 + go * .5, 1.5, 4.2)
            elif s['v'] >= 16 and s['rest'] <= 0: go = s['v']; s['w'][k] = 2.6; s['rest'] = 9 + int(r.integers(0, 8))
            s['v'] -= go; s['full'] = s['v']; s.setdefault('hang', np.zeros(n + 60))[k] = min(1, s['v'] / 16)
            if go and s['land']: due.append((k + np.sqrt((s['land'] - s['y']) * 2 / GR), s['x'], s['land'], min(go, 26)))
    return np.array(out, 'float32'), specks, S, st, d
def loop(ch, **a):
    h, sp, S, st, d = simulate(ch, **a); o = h[LOOP:2 * LOOP].copy(); E = len(h) - 2 * LOOP
    for i in range(E): u = (i + 1) / (E + 1); u = u * u * (3 - 2 * u); o[i] = h[2 * LOOP + i] * (1 - u) + h[LOOP + i] * u
    half = E // 2; cut = lambda v: np.concatenate([v[2 * LOOP:2 * LOOP + half], v[LOOP + half:2 * LOOP]])
    for s in S:
        if not s['main']: s['w'] = cut(s['w']); s['hang'] = cut(s['hang'])
    return o, sp[2 * LOOP:2 * LOOP + half] + sp[LOOP + half:2 * LOOP], S, st, d
# ---- tones: 0 nothing; on the stone 1 dark line, 2 wet stone seen through the water, 3 pale shine, 4 near white; in the air 5 pale blue, 6 light ----
LOOKS = dict(A=[[0, 0, 0], [119, 102, 102], [187, 170, 153], [221, 238, 255], [255, 255, 255], [136, 170, 187], [221, 238, 255]], B=[[0, 0, 0], [119, 119, 119], [187, 187, 187], [221, 238, 255], [255, 255, 255], [136, 170, 187], [221, 238, 255]])
TONES = np.array(LOOKS[os.environ.get('LOOK', 'B')])
LOW, HIGH = .135, .32
def rims(st, d, seed):
    """(rim, beads): the strip along edges that look down, and the places in it where the water hangs; between them the stone shows"""
    gy, gx = np.gradient(G(d, 1)); rim = st & (d < 5) & (gy < -.35) | (st & (d < 5) & (gy > 9)); gone = np.zeros_like(st); r = np.random.default_rng(seed); yy, xx = np.mgrid[:CH, :CW]; low = [(x, y) for x in range(CW) for y in range(CH - 1) if st[y, x] and not st[y + 1, x]]; last = {}
    for x, y in low:
        row = next((q for q in last if abs(last[q][1] - y) <= 6 and x - last[q][0] <= 2), None)
        if row is None: row = len(last); last[row] = [x, y, x + r.integers(5, 14)]
        last[row][:2] = x, y
        if x >= last[row][2]: a = r.choice([3, 4, 5, 7.5], p=[.3, .3, .25, .15]); gone |= ((xx - x) / a) ** 2 + ((yy - y) / (5. if a < 5 else 3.6)) ** 2 < 1; last[row][2] = x + a + r.integers(9, 24)
    return rim, gone & st
def tones(h, sp, S, st, d, k, was=None, _c={}):
    """the picture of tones at k; was: where there was water in the picture before (the edge of the water holds on)"""
    key = st.tobytes()
    if key not in _c: _c[key] = rims(st, d, int(st.sum()))
    rim, beads = _c[key]; T = np.zeros((CH, CW), int); a = h[k]; lim = LOW if was is None else np.where(was, LOW * .68, LOW * 1.2); body = (a > lim) & st & (~rim | beads); body = G(body * 1., (3.5, 1.1)) > .48; body &= st & (~rim | beads); L, n = label(body)
    if n: size = np.bincount(L.ravel()); body &= (size[L] >= 30) | (beads & body)
    left = body & ~np.roll(body, 1, 1); right = body & ~np.roll(body, -1, 1); T[body] = 2; T[right & ~beads] = 1
    wide3 = body & np.roll(body, 1, 1) & np.roll(body, -2, 1) & np.roll(body, -3, 1); ridge = np.roll(left, 1, 1) & wide3; big = G(a, (5, 2)) > HIGH * .55; ridge |= np.roll(ridge, 1, 1) & np.roll(body, -2, 1); T[ridge & big & ~rim] = 3; hang = beads & body; T[hang] = 3; T[hang & ~np.roll(hang, -1, 0)] = 1; T[hang & ~np.roll(hang, 1, 0)] = 2; T[np.roll(hang & ~np.roll(hang, 1, 0), 1, 0) & hang & np.roll(hang, 1, 1) & np.roll(hang, -1, 1)] = 4
    for x, y, vx, vy, tail in sp[k]:
        v = np.hypot(vx, vy); m = max(4, v * (2.4 + 2.4 * tail)); i0, j0 = int(y) % CH, int(x) % CW; c = 4
        if rim[i0, j0]: continue
        for q in np.arange(0, m, .7):
            i, j = int(round(y - vy / (v + .01) * q)), int(round(x - vx / (v + .01) * q))
            if 0 <= i < CH and 1 <= j < CW - 1 and body[i, j]: T[i, j] = c
    for s in S:
        y0 = s['y'] + 1; end = s['land'] + 1 if s['land'] else CH
        if s['main']: w = np.roll(WIDE, LAG); ho = 1. if w[k] > 0 else .6
        else: w, ho = s['w'], s['hang'][k]
        strand(T, s['x'], y0, end, *((WIDE, k - LAG, 4) if s['main'] else (w, k, 4 + s['x'])))
        if ho > .35 and not w[k]: n = 2 + (ho > .7); T[y0 - 1:y0 - 1 + int(1 + 3 * ho), s['x'] - 1:s['x'] - 1 + n] = 5; T[y0, s['x'] - 1] = 6 # a drop that swells
    strand(T, X0, -29, int(np.flatnonzero(st[:, X0])[0]) + 2, WIDE, k); return T, body
