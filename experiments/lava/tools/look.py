import sys; from lava import *; from PIL import Image
time, name = sys.argv[1], sys.argv[2]; L = LOOKS[name]; W, _ = wall(time, L); out = []
B = [balls(c, p) for p, c in enumerate(time)]
for i in [int(v) for v in sys.argv[3:]]:
    o = W.copy()
    for p, c in enumerate(time):
        v = wax(c, p, i, B[p]); k = np.clip(v / .2, 0, 1)[..., None]; q = liquid(L) * (1 - k) + ramp(v, L) * k; q = q * (1 - .8 * dark(i)[..., None]); a, r = cover(c); q = q + (np.array(L['rim']) - q) * (r * (1 - .75 * dark(i)))[..., None]; h = min(CH, 514 - PY[p]); w = min(CW, 432 - PX[p]); s = o[PY[p]:PY[p] + h, PX[p]:PX[p] + w]; s[:] = (s + (q - s) * a[..., None])[:h, :w]
    out.append(o)
n = (len(out) + 1) // 2; Image.fromarray((np.concatenate([np.concatenate(out[:n], 1), np.concatenate(out[n:], 1)]) * 255).clip(0, 255).astype('uint8')).save(HERE + '/build/look.png')
