"""All movies -> assets/dark.loop, the places where they fit for every digit at every place -> build/spots.json, sheets to look at -> build/check-<place>.png"""
import sys, os, json, struct, time; import numpy as np; from PIL import Image; import rects; from art import *
t0 = time.time(); C = {}; put = lambda n, plate, pics, calls, ming=60: C.__setitem__(n, dict(plate=plate, pics=pics, calls=calls, ming=ming))
for i in range(4): put(f'mist{i}', NIGHT[i], mist(i), 36); put(f'sway{i}', NIGHT[i], sway(i), 30); put(f'dim{i}', NIGHT[i], [fade(i, u) for u in (1, 2, 3, 2, 1, .5)], 78, 30)
for i in (2, 3): put(f'walk{i}', NIGHT[i], walk(i), 62)
for n in EYES: put(n, GREY, eye_movie(n), 75, 40)
for n in DIRS: put('claw_' + n, GREY, claw(n), 85, 30)
for c in '0123456789': put('run' + c, GREY, runs(c), 78)
BO = bolts(); [put(n, flat((119, 102, 187)), [over(flat((119, 102, 187)), (m > .45) * 1., (255, 255, 255))] * 4, 92, 100) for n, m in BO.items()]
FI = {n: figure(n) for n in FIG}; [put(n, a, b, 80, 60) for n, (a, b, q) in FI.items()]
R = rects.encode(C); print('movies', len(R), 'encoded in', round(time.time() - t0), 's')
for n in list(R):
    if n[:3] == 'dim': # the third picture is black: one rectangle, and the way back starts from there
        R[n + 'out'] = R[n][:2]; R[n + 'in'] = R[n][3:]; del R[n]
# ---- file: LOOP, settings, colours, offsets, pieces of ready rectangles (x1 y1 x2 y2 colour)
pal = {}; idx = lambda c: 255 if c is None else pal.setdefault(c, len(pal)); pieces = [struct.pack('<H', 0)]; ev = {}
for n, m in R.items(): ev[n] = [len(pieces), len(m)]; pieces += [struct.pack('<H', len(p)) + b''.join(bytes((x, y, x2 - 1, y2 - 1, idx(c))) for x, y, x2, y2, c in p) for p in m]
assert len(pal) <= 255, len(pal); offs = np.cumsum([0] + [len(p) for p in pieces]); s = dict(v=1, fps=16, n=[len(pieces) - 1], next=[1], start=1, clear=1, base=0, colours=1, speed=[1, 1], mirror=0, recolour=0, ready=1, cell=[CW, CH], rows=CH, ev=ev, label='Dark Forest'); j = json.dumps(s, separators=(',', ':')).encode(); j += b' ' * (-len(j) % 4)
os.makedirs('assets', exist_ok=True); col = [r << 16 | g << 8 | b for r, g, b in pal]; open('assets/dark.loop', 'wb').write(b'LOOP' + struct.pack('<I', len(j)) + j + struct.pack('<256I', *(col + [0] * (256 - len(col)))) + struct.pack(f'<{len(offs)}I', *offs) + b''.join(pieces))
fam = {}; [fam.setdefault(n.rstrip('0123456789') if n[0] not in 'yrb' else {'y': 'eyes', 'r': 'eyes', 'b': 'bolt'}[n[0]] if n[:3] != 'run' and n[:5] != 'beast' else n[:3], []).extend(len(p) for p in m) for n, m in R.items()]; print('file', round(os.path.getsize('assets/dark.loop') / 1024), 'KB, colours', len(pal), {k: (round(np.mean(v)), max(v), round(sum(v) * 5 / 1024, 1)) for k, v in fam.items()})
# ---- where everything fits
DIG = ['012', '0123456789', '012345', '0123456789']; at = lambda a, x, y: a[np.clip(np.rint(np.asarray(y) - .5).astype(int), 0, CH - 1), np.clip(np.rint(np.asarray(x) - .5).astype(int), 0, CW - 1)]; lum = lambda p: p @ np.array([.3, .59, .11])
def moved(m, dx, dy): o = np.zeros_like(m); y0, x0 = max(0, dy), max(0, dx); y1, x1 = min(CH, CH + dy), min(CW, CW + dx); o[y0:y1, x0:x1] = m[y0 - dy:y1 - dy, x0 - dx:x1 - dx]; return o
def sheet(size): # where the two eyes have points: a grid over the pair
    return np.array([(sx * size * .78 + u * size * .58, v * size * .42) for sx in (-1, 1) for u in np.linspace(-1, 1, 7) for v in (-1, -.4, .3, 1)])
SPOT = {}
for i in range(4):
    for c in DIG[i]:
        d, tree = dist(c), NEAR[i]; seen = (d > 2.6) & (tree < .45); e = {}; got = []
        for n, a in EYES.items(): # eyes: whole inside the digit, not behind a trunk
            if n == 'stare': continue
            g = sheet(a[0]); best = []
            for y in range(24, 190, 3):
                for x in range(20, 160, 3):
                    if at(d, x + g[:, 0], y + g[:, 1]).min() < 2.6: continue
                    v = at(seen, x + g[:, 0], y + g[:, 1]).mean()
                    if v < .93: continue
                    if len(a) > 3:
                        h = np.array(a[3]) * 22; w = at(d, x + h[0] + g[:, 0], y + h[1] + g[:, 1])
                        if w.max() > 2: continue
                    best.append((v + .15 * min(1, at(d, x, y) / 25) + .1 * (y > 70), x, y))
            for _ in range(2 if len(a) == 3 else 1):
                if not best: break
                z = max(best, key=lambda b: b[0] + .004 * min([40] + [abs(b[1] - p) + abs(b[2] - q) for p, q in got])); got.append(z[1:]); e.setdefault(n, []).append([int(z[1] - CX), int(z[2] - CY)]); best = [b for b in best if abs(b[1] - z[1]) + abs(b[2] - z[2]) > 26]
        claws = []; light = lum(NIGHT[i]) * (1 - tree)
        for n in DIRS:
            f, F = fingers(n); best = []; P = [np.array(q) for q in F]; A = np.arange(-16, 29)
            for y in range(12, 196, 2):
                for x in range(12, 166, 2):
                    if abs(at(d, x, y)) > 2.2: continue
                    sc = []
                    for q in P:
                        v = at(d, q[:, 0] - CX + x, q[:, 1] - CY + y); a = A[:len(q)]; 
                        if v[a < -12].max() > 0 or v[a > 7].min() < 2.6: sc = None; break
                        sc.append(at(light, q[a > 3][:, 0] - CX + x, q[a > 3][:, 1] - CY + y).mean())
                    if sc: best.append((np.mean(sc) + .5 * min(sc), x, y))
            if best: z = max(best); claws.append((float(z[0]), n, int(z[1] - CX), int(z[2] - CY)))
        claws.sort(reverse=True); claws = [k for k in claws if k[0] > .6 * claws[0][0]][:3]; fig = {}
        for kind in ('beast', 'tall'):
            far = None
            for w, (lo, hi) in (('far', ((146, 167), (150, 170), (122, 152), (112, 146))[i]), ('near', ((158, 192), (160, 194), (135, 186), (125, 186))[i])):
                q = FI[f'{kind}_{w}'][2] > 0; h = FIG[f'{kind}_{w}'][2]; top = np.argwhere(q).min(0)[0]; hd = q & (Y < top + h * (.30 if kind == 'beast' else .17)); best = []
                for foot in range(lo, hi, 3):
                    for x in range(16, 162, 3):
                        if far and abs(x - far[0]) > 24: continue
                        dx, dy = x - CX, foot - (30 + h); mq, mh = moved(q, dx, dy), moved(hd, dx, dy); best.append(((mh & (d > 1) & (tree < .5)).sum() / hd.sum() * 4 + (mq & (d > 1) & (tree < .5)).sum() / q.sum() - .002 * abs(foot - (134 if w == 'far' else 150)), x, foot, (mh & (d > 1) & (tree < .5)).sum() / hd.sum(), (mq & (d > 1) & (tree < .5)).sum() / q.sum()))
                z = max(best); far = far or z[1:3]; fig.setdefault(kind, []).extend([z[1] - CX, int(z[2] - 30 - h), round(float(z[3]), 2), round(float(z[4]), 2)])
        b = []
        for n, m in BO.items():
            for dx in range(-44, 45, 4): q = moved(m > .45, dx, 0); v = q & (d > 1) & (tree < .5); b.append((v.sum() / q.sum() + .6 * len(np.unique(np.argwhere(v)[:, 0])) / 170, n, dx))
        z = max(b); ok = {k: min(v[2], v[6]) for k, v in fig.items()}; fig['who'] = [k for k in ok if ok[k] >= .96] or [max(ok, key=ok.get)]; SPOT[f'{i}{c}'] = dict(eyes=e, claws=[k[1:] for k in claws], fig=fig, bolt=[z[1], z[2]], q=[round(k[0], 3) for k in claws], bq=round(float(z[0]), 2))
json.dump(SPOT, open('build/spots.json', 'w')); print('spots', round(time.time() - t0), 's'); print('seen of head / whole, lowest:', {k + w: sorted((s['fig'][k][j + 2], s['fig'][k][j + 3], n) for n, s in SPOT.items())[:3] for k in ('beast', 'tall') for w, j in (('_far', 0), ('_near', 4))}); [print(k, 'eyes', {n: len(v) for n, v in s['eyes'].items()}, 'claws', s['claws'], s['q'], 'bolt', s['bolt'], s['bq'], 'beast', s['fig']['beast'], 'tall', s['fig']['tall']) for k, s in SPOT.items()]; print('who can stand where', {k: ''.join(w[0] for w in s['fig']['who']) for k, s in SPOT.items()})
# ---- sheets: the canvases as the watch paints them
def play(n, k, cv=None, dx=0, dy=0):
    cv = cv if cv is not None else np.zeros((CH, CW, 4))
    for p in R[n][:k + 1]:
        for x, y, x2, y2, c in p: x, x2, y, y2 = max(0, x + dx), min(CW, x2 + dx), max(0, y + dy), min(CH, y2 + dy); cv[y:max(y, y2), x:max(x, x2)] = 0 if c is None else (*c, 255)
    return cv
def view(i, c, base, cv=None, top=True):
    o = still(STILLS[base](i), i); k = card(c); a = k[..., 3:] / 255; lay = lambda o: o * (1 - a) + k[..., :3] * a
    if not top: o = lay(o)
    if cv is not None: o = np.where(cv[..., 3:] > 0, cv[..., :3], o)
    if top: n = NEAR[i][..., None]; o = lay(o * (1 - n) + INK * n)
    return o
if __name__ == '__main__':
    for i in range(4):
        rows = []
        for c in DIG[i]:
            s = SPOT[f'{i}{c}']; E = [(n, *p) for n, v in s['eyes'].items() for p in v]; col = []
            for part in (E[0::2], E[1::2]):
                cv = None; busy = []
                for n, x, y in part:
                    if all(abs(x - a) > 34 or abs(y - b) > 14 for a, b in busy): cv = play(n, 18, cv, x, y); busy.append((x, y))
                col.append(view(i, c, 'night', cv))
            for k in range(2): col.append(view(i, c, 'night', play('claw_' + s['claws'][k][0], 34, None, *s['claws'][k][1:]), False) if k < len(s['claws']) else view(i, c, 'night'))
            f = s['fig']; cv = play(s['bolt'][0], 2, None, s['bolt'][1]); col += [view(i, c, 'lit', cv), view(i, c, 'lit', play('beast_far', 2, None, *f['beast'][:2])), view(i, c, 'weak', play('beast_near', 2, None, *f['beast'][4:6])), view(i, c, 'lit', play('tall_far', 2, None, *f['tall'][:2])), view(i, c, 'weak', play('tall_near', 2, None, *f['tall'][4:6])), view(i, c, 'night', play('run' + c, 4))]
            rows.append(np.concatenate(col, 0))
        Image.fromarray(np.concatenate(rows, 1).clip(0, 255).astype('uint8')).save(f'build/check-{i}.png')
    Image.fromarray(np.concatenate([board(f) for f in STILLS.values()], 1).clip(0, 255).astype('uint8')).save('build/stillset.png'); import pickle; pickle.dump(R, open('build/movies.pkl', 'wb')); print(round(time.time() - t0), 's')
