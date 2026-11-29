"""Key the magenta off the two sheets (digits, ornaments) and cut every picture the face needs into art/ (RGBA PNG at watch size).
Run from the face folder: python3 src/cut.py     Sheets in sheets/: digits.png (0-9 + colon), ornaments.png (4 x 3 grid)."""
from PIL import Image, ImageFilter
import numpy as np, os, json, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
SH = ROOT + '/sheets/'; ART = ROOT + '/art/'; os.makedirs(ART, exist_ok=True)
DIG_H = float(os.environ.get('DIG_H', 36))      # ink height of the time digits (device px): the reference's 16:25 are 84 px tall
COLON_K = float(os.environ.get('COLON_K', 0.72))  # colon dots relative to the digit scale


def key(path):
    a = np.array(Image.open(path).convert('RGB')).astype(float)
    bg = np.array([250.0, 5.0, 249.0])
    m = np.minimum(a[:, :, 0], a[:, :, 2]) - a[:, :, 1]
    al = 1 - np.clip(m / 244.0, 0, 1)
    al[al < 0.06] = 0
    out = np.zeros(a.shape[:2] + (4,)); k = al > 0
    for c in range(3):
        out[:, :, c] = np.where(k, np.clip((a[:, :, c] - (1 - al) * bg[c]) / np.maximum(al, 1e-3), 0, 255), 0) / 255.0
    out[:, :, 3] = al
    return out


def resize(rgba, w, h):
    pm = rgba.copy(); pm[:, :, :3] *= pm[:, :, 3:4]
    ch = [Image.fromarray((pm[:, :, i] * 255).astype(np.uint8)).resize((w, h), Image.LANCZOS) for i in range(4)]
    r = np.stack([np.array(c).astype(float) / 255 for c in ch], 2); a = r[:, :, 3:4]
    r[:, :, :3] = np.where(a > 0.004, r[:, :, :3] / np.maximum(a, 1e-3), 0)
    return np.clip(r, 0, 1)


def save(rgba, name):
    Image.fromarray((rgba * 255 + 0.5).astype(np.uint8), 'RGBA').save(ART + name)


def runs(m, gap=6):
    out = []; s = None; last = None
    for i, v in enumerate(m):
        if v:
            if s is None: s = i
            last = i
        elif s is not None and i - last > gap: out.append((s, last + 1)); s = None
    if s is not None: out.append((s, last + 1))
    return out


meta = {}
# ---------------------------------------------------------------- digits: ten digits + colon, equal cells (the watch draws a set in one cell size)
d = key(SH + 'digits.png'); al = d[:, :, 3]
bands = [(0, 372), (372, 722), (722, al.shape[0])]   # the rows of the sheet (splatters of one row touch the next, so fixed bands)
rows = []
for (b0, b1) in bands:
    ys = np.where((al[b0:b1] > 0.5).sum(1) > 3)[0]; rows.append((b0 + ys.min(), b0 + ys.max() + 1))
cells = []
for (b0, b1), (y0, y1) in zip(bands, rows):
    for (x0, x1) in runs((al[y0:y1] > 0.5).any(0), 30): cells.append((y0, y1, x0, x1))
assert len(cells) == 11, len(cells)
names = list('0123456789') + ['colon']
h0 = rows[0][1] - rows[0][0]
AOD_H = float(os.environ.get('AOD_H', 70))      # the always-on clock keeps the larger size (time digits must stay >= 14 % of the screen there)


def digit_sheet(DH, prefix, tint):
    """ten digits + colon at ink height DH, one cell size; tint=None keeps the ink colours, else one dim colour from the alpha"""
    sc = DH / float(h0); pics = {}
    for (y0, y1, x0, x1), nm in zip(cells, names):
        k = sc * (COLON_K if nm == 'colon' else 1)
        if nm != 'colon':   # every digit keeps its row's frame, so the ink sits on one line
            y0, y1 = rows[0] if nm in '0123' else rows[1] if nm in '4567' else rows[2]
        crop = d[y0:y1, x0:x1]
        w = max(1, int(round((x1 - x0) * k))); h = int(round((y1 - y0) * k))
        pics[nm] = resize(crop, w, h)
    H = int(round(max(p.shape[0] for n, p in pics.items() if n != 'colon')))
    W = max(p.shape[1] for n, p in pics.items() if n != 'colon')
    for nm, p in pics.items():
        if nm == 'colon': cv = p
        else:
            cv = np.zeros((H, W, 4)); ox = (W - p.shape[1]) // 2; oy = (H - p.shape[0]) // 2
            cv[oy:oy + p.shape[0], ox:ox + p.shape[1]] = p
        if tint: cv = cv.copy(); cv[:, :, 0], cv[:, :, 1], cv[:, :, 2] = tint; cv[:, :, 3] = cv[:, :, 3] * 0.9
        save(cv, f'{prefix}_{nm}.png')
    return W, H


meta['digit_cell'] = digit_sheet(DIG_H, 'd', None)
meta['aod_cell'] = digit_sheet(AOD_H, 'da', (0.78, 0.36, 0.26))

# ---------------------------------------------------------------- ornaments: 4 x 3 grid, each cut to its measured size in the reference (ink box, device px)
o = key(SH + 'ornaments.png'); oal = o[:, :, 3]
orows = runs((oal > 0.3).any(1), 40); assert len(orows) == 3, orows
pieces = []
for (y0, y1) in orows:
    for (x0, x1) in runs((oal[y0:y1] > 0.3).any(0), 20):
        sub = oal[y0:y1, x0:x1]; ys = np.where((sub > 0.3).any(1))[0]
        pieces.append((y0 + ys.min(), y0 + ys.max() + 1, x0, x1))
print('ornament pieces', len(pieces))
assert len(pieces) == 11, len(pieces)
# name, target ink width x height in the reference
T = [('hibiscus', 155, 52), ('roseL', 122, 72), ('roseR', 121, 71), ('thermo', 28, 38), ('battery', 43, 22), ('feet', 30, 28), ('heart', 26, 22),
     ('swashA', 80, 30), ('swashB', 78, 30), ('divtall', 2, 38), ('divshort', 2, 30)]
for (y0, y1, x0, x1), (nm, tw, th) in zip(pieces, T):
    c = o[y0:y1, x0:x1]
    # fit to the target box: use the width, keep the aspect, except the dividers (height)
    if nm.startswith('div'):
        h = th; w = max(2, int(round((x1 - x0) * h / float(y1 - y0))))
        w = max(w, tw)
    else:   # fit inside the target box, keeping the aspect
        k = min(tw / float(x1 - x0), th / float(y1 - y0)); w = max(1, int(round((x1 - x0) * k))); h = max(1, int(round((y1 - y0) * k)))
    save(resize(c, w, h), f'o_{nm}.png'); meta['o_' + nm] = [w, h]
# the same two swashes again, smaller, for under the steps and the heart rate
for (idx, nm, tw, th) in [(8, 'swashS', 66, 24), (7, 'swashH', 66, 22)]:
    y0, y1, x0, x1 = pieces[idx]; c = o[y0:y1, x0:x1]
    k = min(tw / float(x1 - x0), th / float(y1 - y0)); w = max(1, int(round((x1 - x0) * k))); h = max(1, int(round((y1 - y0) * k)))
    save(resize(c, w, h), f'o_{nm}.png'); meta['o_' + nm] = [w, h]

# ---------------------------------------------------------------- the readings' digits (reference-style italic ink): equal cells, one baseline per row
ST_INK = float(os.environ.get('ST_INK', 22))      # ink height of a reading digit, device px
st = key(SH + 'stats.png'); sal = st[:, :, 3]
sb = [(0, 380), (380, 740), (740, sal.shape[0])]
glyphs = []     # (name, crop, baseline_row_y, x0, x1, y0, y1)
for (b0, b1), nms in zip(sb, [list('0123'), list('4567'), ['8', '9', 'comma', 'degc', 'pct']]):
    ys = np.where((sal[b0:b1] > 0.5).sum(1) > 3)[0]; y0, y1 = b0 + ys.min(), b0 + ys.max() + 1
    xr = runs((sal[y0:y1] > 0.5).any(0), 30); assert len(xr) == len(nms), (nms, xr)
    base = None
    for (x0, x1), nm in zip(xr, nms):
        sub = sal[b0:b1, x0:x1]; yy = np.where((sub > 0.5).any(1))[0]; top, bot = b0 + yy.min(), b0 + yy.max() + 1
        glyphs.append((nm, x0, x1, top, bot, (b0, b1)))
# one baseline per row = the bottom of the row's digits (not the comma, which floats)
rowbase = {}
for nm, x0, x1, top, bot, band in glyphs:
    if nm.isdigit(): rowbase.setdefault(band, []).append(bot)
rowbase = {b: int(np.median(v)) for b, v in rowbase.items()}
dh = np.median([bot - top for nm, x0, x1, top, bot, band in glyphs if nm.isdigit()])
k = ST_INK / dh; ASC, DESC = int(dh * 1.08), int(dh * 0.3)
Hc = int(round((ASC + DESC) * k)); out = {}
for nm, x0, x1, top, bot, band in glyphs:
    bl = rowbase[band]
    if nm == 'comma': bl = bot - int(dh * 0.18)             # the comma hangs below the baseline
    crop = st[bl - ASC:bl + DESC, x0:x1]
    w = max(1, int(round((x1 - x0) * k))); pic = resize(crop, w, Hc)
    a3 = np.array(Image.fromarray((pic[:, :, 3] * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3))) / 255.0   # the reference's ink is a little heavier
    pic[:, :, 3] = np.clip(pic[:, :, 3] * 0.7 + a3 * 0.3, 0, 1); out[nm] = pic
W = max(p.shape[1] for n, p in out.items() if n.isdigit()) + 2
for nm, p in out.items():
    if nm.isdigit() or nm in ('degc', 'pct', 'comma'):
        cv = np.zeros((Hc, W if nm.isdigit() else p.shape[1] + 2, 4)); ox = (cv.shape[1] - p.shape[1]) // 2; cv[:, ox:ox + p.shape[1]] = p
        save(cv, ('n_%s.png' % nm)); meta['n_' + nm] = [cv.shape[1], Hc]
json.dump(meta, open(ART + 'meta.json', 'w'))
print(json.dumps(meta))
