"""look.py <time> <four tables, such as 1,6,4,3> [pictures ...] -> build/real.png: the painted rectangles at some moments"""
import sys; A = sys.argv[1:]; sys.argv = ['look.py']; from balloon import *; from pack import play; z = np.load(HERE + '/build/enc.npz'); tab = [int(v) for v in A[1].split(',')]; at = [int(v) for v in A[2:]] or [5, 9, 13, 17, 21, 25, 30, 46, 80, 180]
wall = (wall() * 255).round().astype('uint8'); rows = [wall.copy() for _ in at]
for k, (p, off) in enumerate(TILES):
    f = [[] for _ in range(N)]; [f[r[0]].append(r[1:]) for r in z[f'{k}_{A[0][p]}'].tolist()]; h = min(CH, H[p] - off); pl = play(f, h); T = z['T'][tab[p]]; T = np.r_[T, np.zeros((256 - len(T), 3), int)]
    for o, i in zip(rows, at): a = pl[i]; m = (a >= 0) & (a < 255); o[Y[p] + off:Y[p] + off + h, X[p]:X[p] + CW][m] = T[a[m]]
n = (len(rows) + 1) // 2; o = np.concatenate([np.concatenate(rows[:n], 1), np.concatenate(rows[n:], 1)]); cv2.imwrite(HERE + '/build/real.png', o[..., ::-1])
