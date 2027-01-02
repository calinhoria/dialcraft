"""The plan of the ten houses: outline, rooms, ladders, chimney, who lives where. A digit is 160 x 216 points in a cell of 174 x 232 (7 left, 16 above). plan.py -> art/plan.png (5 x 2 cells, 4 times as large)
Floors: A 0..54, B 81..135, C 162..216, between them gaps of 27. Columns: L 0..56, R 104..160."""
import numpy as np, os
from PIL import Image, ImageDraw, ImageChops, ImageFilter
CW, CH, DX, DY, K, FR = 174, 232, 7, 16, 4, 5
A, B, C = (0, 0, 160, 54), (0, 81, 160, 135), (0, 162, 160, 216); L1, L2, R1, R2 = (0, 30, 56, 110), (0, 110, 56, 190), (104, 30, 160, 110), (104, 110, 160, 190)
# shape: boxes that are joined; floors: (x0, x1, y) the line under a room; ladder: (x, top, bottom) feet of the climber; folk: (who, ...) feet in points of the digit
H = {
 '0': dict(shape=[A, C, L1, L2, R1, R2], floors=[(56, 160, 54), (104, 160, 108), (56, 160, 162)], ladder=(28, 62, 211), folk=[('climb', 28, 100, 211), ('cello', 82, 49), ('walk', 50, 138, 211)], chimney=112),
 '1': dict(shape=[(50, 0, 114, 216)], poly=[(54, 0), (6, 36), (6, 66), (54, 66)], foot=(14, 197, 150, 216), floors=[(6, 114, 66), (50, 114, 131)], ladder=None, folk=[('walk', 34, 92, 61), ('dance', 82, 126), ('cat', 68, 98, 192)], chimney=92),
 '2': dict(shape=[A, B, C, R1, L2], floors=[(0, 104, 54), (56, 160, 135)], ladder=(132, 56, 130), folk=[('climb', 132, 64, 130), ('walk', 28, 100, 49), ('cat', 30, 130, 211)], chimney=30),
 '3': dict(shape=[A, B, C, R1, R2], floors=[(0, 104, 54), (0, 104, 135)], ladder=(132, 56, 211), folk=[('climb', 132, 64, 211), ('dance', 58, 49), ('cat', 26, 96, 211)], chimney=24),
 '4': dict(shape=[(0, 0, 56, 135), B, (104, 0, 160, 216)], floors=[(104, 160, 81), (104, 160, 135)], ladder=(28, 45, 130), folk=[('climb', 28, 60, 130), ('walk', 62, 138, 130), ('cello', 132, 211)], chimney=124),
 '5': dict(shape=[A, B, C, L1, R2], floors=[(56, 160, 54), (0, 104, 135)], ladder=(28, 56, 130), folk=[('climb', 28, 64, 130), ('cello', 100, 49), ('walk', 26, 130, 211)], chimney=120),
 '6': dict(shape=[A, B, C, L1, L2, R2], floors=[(56, 160, 54), (56, 104, 135)], ladder=(28, 56, 211), folk=[('climb', 28, 64, 211), ('walk', 64, 134, 49), ('dance', 100, 211)], chimney=116),
 '7': dict(shape=[A, (104, 0, 160, 216)], floors=[(0, 104, 54), (104, 160, 135)], ladder=(132, 56, 130), folk=[('climb', 132, 64, 130), ('walk', 26, 100, 49), ('cat', 122, 144, 211)], chimney=24),
 '8': dict(shape=[A, B, C, L1, L2, R1, R2], floors=[(0, 104, 54), (56, 104, 81), (56, 104, 135), (56, 160, 162)], ladder=(132, 56, 157), folk=[('climb', 132, 64, 157), ('dance', 56, 49), ('walk', 60, 134, 211)], chimney=26),
 '9': dict(shape=[A, B, C, L1, R1, R2], floors=[(56, 160, 54), (0, 104, 135)], ladder=(28, 56, 130), folk=[('climb', 28, 64, 130), ('cat', 66, 130, 49), ('cello', 70, 211)], chimney=118)}
def solid(d, k=K, more=0): # the outline, all corners rounded; more: points of air below
    h = H[d]; i = Image.new('L', (CW * k, (CH + 30) * k)); D = ImageDraw.Draw(i); q = lambda b: [((b[0] + DX) * k), (b[1] + DY) * k, (b[2] + DX) * k - 1, (b[3] + DY) * k - 1]; [D.rectangle(q(b), 255) for b in h['shape']]
    if 'poly' in h: D.polygon([((x + DX) * k, (y + DY) * k) for x, y in h['poly']], 255)
    r = (9 if d in '147' else 15) * k; from_ = lambda im, s: im.filter(ImageFilter.GaussianBlur(s)).point(lambda v: 255 if v > 127 else 0); i = from_(i, r * .62)
    if 'foot' in h: ImageDraw.Draw(i).rounded_rectangle(q(h['foot']), 4 * k, 255)
    return i.crop((0, 0, CW * k, (CH + more) * k))
def inner(d, k=K): # the rooms, without frame and floors
    h = H[d]; i = solid(d, k, 20); s = np.asarray(i) > 127; from scipy.ndimage import distance_transform_edt as E; m = (E(s) > FR * k)[:CH * k]; i = Image.fromarray((m * 255).astype('uint8')); D = ImageDraw.Draw(i)
    for a, b, y in h['floors']: D.rectangle([(a + DX) * k, (y + DY - FR) * k, (b + DX) * k - 1, (y + DY) * k - 1], 0)
    if 'foot' in h: D.rectangle([0, (196 - 3 + DY) * k, CW * k, CH * k], 0)
    return i
if __name__ == '__main__':
    from scipy.ndimage import label; P = [(226, 160, 92), (205, 120, 96), (150, 176, 134), (232, 184, 110), (196, 140, 84)]; o = Image.new('RGB', (CW * K * 5, CH * K * 2), (0, 2, 30))
    for n, d in enumerate('0123456789'):
        c = Image.new('RGB', (CW * K, CH * K), (0, 2, 30)); D = ImageDraw.Draw(c); x = (H[d]['chimney'] + DX) * K; D.rectangle([x, 3 * K, x + 13 * K, (DY + 3) * K], (190, 90, 80)); c.paste((228, 190, 165), mask=solid(d)); m = np.asarray(inner(d)) > 127; L, k = label(m); a = np.asarray(c).copy()
        for i in range(1, k + 1): a[L == i] = P[(i + n) % 5]
        c = Image.fromarray(a); D = ImageDraw.Draw(c)
        if H[d]['ladder']:
            lx, t, b = H[d]['ladder']; X = lambda v: (v + DX) * K; Y = lambda v: (v + DY) * K
            for s in (-8, 8): D.line([X(lx + s), Y(t - 8), X(lx + s), Y(b)], (120, 70, 35), 2 * K)
            for y in range(t - 4, b, 8): D.line([X(lx - 8), Y(y), X(lx + 8), Y(y)], (120, 70, 35), int(1.6 * K))
        o.paste(c, (n % 5 * CW * K, n // 5 * CH * K))
    o.resize((1740, 928), Image.LANCZOS).save('art/plan.png')
