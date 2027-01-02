"""Tide Pools: the still parts. ten.png -> DIG: for every digit its groove (0..1) and the sand that lies over the water, as a cell of DW x DH that stands at any place; the beach under it; the water."""
import os, numpy as np; from PIL import Image, ImageFont, ImageDraw; from scipy.ndimage import gaussian_filter as G, label, distance_transform_edt as EDT, binary_erosion, binary_dilation
from tide import HH, WW, C
L3 = C(.3, .59, .11); DW, DH, TALL = 190, 226, 202; CX, CY = (124, 308), (161, 383); AT = [(CX[i % 2] - DW // 2, CY[i // 2] - DH // 2) for i in range(4)]  # top left corner of the cells
PW, PH = 168, 206; PX, PY = (DW - PW) // 2, (DH - PH) // 2  # the water and the fish: a smaller cell in the middle, the sand covers the rest
POOL = [(x + PX, y + PY) for x, y in AT]; SHEET = np.asarray(Image.open('art/fat.png').convert('RGB')) / 255.; VIEW = 1717 / SHEET.shape[1]
rs = lambda v, w, h: np.asarray(Image.fromarray(v.astype('float32')).resize((w, h), Image.LANCZOS)).astype(float)
def grain(seed=3):
    """Even sand without a pattern: the grain of an empty piece of digits.png, drawn again with other phases"""
    s = np.asarray(Image.open('art/digits.png').convert('RGB').resize((WW, HH), Image.LANCZOS)) / 255.; p = s[112:202, 275:332]; base = C(.945, .655, .395); l = p @ L3; l = l / G(l, 9) - 1; win = np.outer(np.hanning(l.shape[0]), np.hanning(l.shape[1])); big = np.zeros((HH, WW)); big[:l.shape[0], :l.shape[1]] = l * win
    f = np.abs(np.fft.rfft2(big)); f = np.sqrt(G(f ** 2, 2)); n = np.fft.irfft2(f * np.exp(1j * np.angle(np.fft.rfft2(np.random.default_rng(seed).normal(size=(HH, WW))))), (HH, WW)); n = n / n.std() * max(l.std(), .018)
    soft = G(np.random.default_rng(seed + 1).normal(size=(HH, WW)), 26, mode='wrap'); return base * (1 + n + .008 * soft / soft.std())[..., None]
BEACH = grain(); FLAT = C(.945, .655, .395)
def dig():
    a = SHEET; key = np.clip((a[..., 2] - a[..., 0] + .12) / .34, 0, 1); lab, k = label(key > .5); n = np.bincount(lab.ravel()); ids = [i for i in range(1, k + 1) if n[i] > 9000]; at = {i: np.argwhere(lab == i).mean(0) for i in ids}; ids.sort(key=lambda i: (at[i][0] > a.shape[0] / 2, at[i][1])); assert len(ids) == 10, len(ids); out = []
    near = EDT(key > .02, return_indices=True)[1]; clean = a[near[0], near[1]]  # the turquoise edge of the grains gets the colour of the sand beside it
    for i in ids:
        m = lab == i; y, x = np.nonzero(m); cx, cy = (x.min() + x.max()) / 2, (y.min() + y.max()) / 2; z = TALL / (y.max() - y.min() + 1); w, h = DW / z, DH / z; box = (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)
        cut = lambda v: np.asarray(Image.fromarray(v.astype('float32')).transform((DW * 2, DH * 2), Image.AFFINE, (w / DW / 2, 0, box[0], 0, h / DH / 2, box[1]), Image.BICUBIC).resize((DW, DH), Image.BOX)).astype(float)
        g = cut(key * binary_dilation(m, iterations=3)).clip(0, 1); rgb = np.dstack([cut(clean[..., c]) for c in range(3)]); other = cut(((lab > 0) & ~m).astype(float)) > .01
        d = EDT(g < .5); far = np.clip((d - 14.5) / 4, 0, 1); far = np.maximum(far, other); loc = np.median(rgb[(d > 22) & ~other], 0); r = rgb / loc; sh = (r @ L3) / L3.sum(); sh = np.where(other | (d < 12), 1, sh); sh = 1 - (1 - sh) * np.clip((32 - d) / 8, 0, 1); shade = np.clip(G(sh, 2.2), 0, 1.0); out.append(dict(hole=(x.min(), y.min(), x.max(), y.max()), g=g, rgb=rgb / loc * FLAT, far=far, shade=shade, box=box, z=z, d=d))
    return out
def cover(D, seed):
    """The sand of one digit: clear in the groove (with the shadow of its edge), full over the whole pool, fading into the beach at the border"""
    n = BEACH[40 + seed * 11:40 + seed * 11 + DH, 60 + seed * 13:60 + seed * 13 + DW]; f = D['far'][..., None]; s = D['rgb'] * (1 - f) + n * D['shade'][..., None] * f; g = D['g']; cast = np.clip(1 - np.roll(G(g, 4), (5, 4), (0, 1)), 0, 1) * .6; rim = np.clip(G(g, 2) * 2, 0, 1) * (1 - g); al = 1 - g * (1 - cast)
    rgb = s * (1 - .22 * rim)[..., None] * ((1 - g) / np.maximum(al, 1e-6))[..., None] + C(0, .16, .20) * (g * cast / np.maximum(al, 1e-6))[..., None]; y, x = np.mgrid[0:DH, 0:DW]; e = np.minimum(np.minimum(x + .5, DW - x - .5) / (PX - 3), np.minimum(y + .5, DH - y - .5) / (PY - 3)); e = np.clip(e, 0, 1); e = e * e * (3 - 2 * e)
    solid = np.clip((20 - D['d']) / 5, 0, 1); return np.dstack([rgb.clip(0, 1), al * np.maximum(e, solid * np.clip(e * 4, 0, 1))])
def film(n, speed, fps, zoom=.40):
    """The clip upright, n pictures: light 0..1 of the piece of PW x PH in which the sun glitters least (its white spots have hard edges)"""
    import subprocess; w, h = int(1920 * zoom) // 2 * 2, int(1080 * zoom) // 2 * 2; b = subprocess.run(['ffmpeg', '-v', 'error', '-i', 'footage/263676_small.mp4', '-vf', f'setpts=PTS/{speed},fps={fps},scale={w}:{h}', '-frames:v', str(n), '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True, check=True).stdout
    f = np.frombuffer(b, 'uint8').reshape(-1, h, w, 3).transpose(0, 2, 1, 3) / 255.; assert len(f) == n, len(f); sun = np.array([(G((a[..., 0] > .62).astype(float), 5) > .03) for a in f]); c = np.cumsum(np.cumsum(np.pad(sun.mean(0), ((1, 0), (1, 0))), 0), 1); box = c[PH:, PW:] - c[:-PH, PW:] - c[PH:, :-PW] + c[:-PH, :-PW]; y, x = np.unravel_index(box.argmin(), box.shape); print('piece of the clip', x, y, 'sun', round(box.min() / PW / PH, 4)); out = []
    for a, s in zip(f, sun): w = G(s.astype(float), 3)[..., None] if s.any() else 0; g = a[..., 1]; g = g * (1 - w[..., 0]) + np.median(g) * w[..., 0] if s.any() else g; out.append((g - G(g, 26))[y:y + PH, x:x + PW])
    lo, hi = np.percentile(out[::5], [20, 99.3]); return [np.clip((v - lo) / (hi - lo), 0, 1) for v in out]
def water(n, fps=8, speed=.8):
    """n pictures of real pool water, PW x PH, in few colours, as palette pictures; the end runs into the beginning"""
    f = film(n + 8, speed, fps)
    for i in range(8): w = (i + 1) / 9; f[i] = f[n + i] * (1 - w) + f[i] * w
    y = np.linspace(0, 1, 7); R = np.array([(0, .33, .44), (.01, .45, .54), (.05, .57, .63), (.17, .70, .72), (.42, .84, .82), (.74, .95, .90), (.95, 1, .97)]); W = []
    for v in f[:n]: v = np.clip(.10 + .95 * v, 0, 1) ** .9; W.append((np.dstack([np.interp(v, y, R[:, j]) for j in range(3)]) * 255).round().astype('uint8'))
    pal = Image.fromarray(np.concatenate(W[::6])).quantize(32); return [Image.fromarray(w).quantize(palette=pal, dither=Image.Dither.NONE) for w in W]
def over(o, p, x, y): h, w = p.shape[:2]; o[y:y + h, x:x + w] = o[y:y + h, x:x + w] * (1 - p[..., 3:]) + p[..., :3] * p[..., 3:]
if __name__ == '__main__':
    D = dig(); K = [cover(d, i) for i, d in enumerate(D)]; W = water(48)[::12]; out = []
    for t in ('1009', '2346', '1558', '0727'):
        o = BEACH.copy()
        for i, c in enumerate(t): x, y = POOL[i]; o[y:y + PH, x:x + PW] = np.asarray(W[i].convert('RGB')) / 255.
        for i, c in enumerate(t): over(o, K[int(c)], *AT[i])
        out.append(o)
    Image.fromarray((np.concatenate(out, 1).clip(0, 1) * 255).astype('uint8')).save('build/sand.png'); print([(round(d['z'], 3), [round(v) for v in (np.nonzero(d['g'] > .5)[1].min(), np.nonzero(d['g'] > .5)[1].max(), np.nonzero(d['g'] > .5)[0].min(), np.nonzero(d['g'] > .5)[0].max())]) for d in D])
