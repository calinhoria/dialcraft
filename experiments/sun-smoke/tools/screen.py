"""film(name, glances): whole-screen pictures (n, 514, 432, 3) 0..1, each quarter (216 x 240, one digit) as rectangles with the real encoder, 16 a second -> build/name.gif, build/name.png
Digits: those of Ink Windows, at the same places. mask(time) -> 0..1 of the whole screen"""
import os, sys, subprocess, numpy as np; from PIL import Image
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, HERE + '/../square-digits/tools')
import rects; from digits import shape; rects.B = HERE + '/build/enc-' + os.path.basename(sys.argv[0])[:-3]; rects.CH, rects.CW = 240, 216; CH, CW = 240, 216
AT = [(0, 0), (216, 0), (0, 240), (216, 240)]; PLACE = [(32, 26), (216, 26), (32, 248), (216, 248)]; N = 80; yy, xx = np.mgrid[:514, :432].astype('float32')
_dx = np.maximum(106 - xx - .5, xx + .5 - 326).clip(0); _dy = np.maximum(106 - yy - .5, yy + .5 - 408).clip(0); GLASS = (_dx ** 2 + _dy ** 2 <= 106 ** 2)
def mask(t):
    o = np.zeros((514, 432), 'float32')
    for c, (x, y) in zip(t, PLACE): a = shape(c); w = min(a.shape[1], 432 - x); o[y:y + a.shape[0], x:x + w] = np.maximum(o[y:y + a.shape[0], x:x + w], a[:, :w])
    return o
def film(name, glances, calls, plan=None, over=None, under=None): # under: for every glance the real picture under the canvas, if it is not its first one; # over(picture 0..1): what a still, see-through picture on top of the canvas makes of it; # plan: for every quarter the limit of every picture
    clips = {}
    for g, (pics, _) in enumerate(glances):
        for p, (x, y) in enumerate(AT): q = pics[:, y:y + CH, x:x + CW] * GLASS[y:y + CH, x:x + CW, None]; clips[f'{g}{p}'] = dict(plate=q[0] if under is None else under[g][y:y + CH, x:x + CW] * GLASS[y:y + CH, x:x + CW, None], pics=list(q), calls=calls[p] if isinstance(calls, (list, tuple)) else calls, ming=60, k=3, plan=[] if plan is None else plan[p])
    enc = rects.encode(clips); out = []; cnt = []; side = []
    for g, (pics, _) in enumerate(glances):
        s = (((pics[0] if under is None else under[g]) * GLASS[..., None]).clip(0, 1) * 255).astype('uint8'); base = s.copy() # the first picture is a real picture under the canvas
        for i in range(len(pics)):
            n = 0
            for p, (x, y) in enumerate(AT):
                r = enc[f'{g}{p}'][i]; n += len(r)
                for a, b, c, d, col in r: s[y + b:y + d, x + a:x + c] = base[y + b:y + d, x + a:x + c] if col is None else col
            cnt.append(n); out.append(s.copy())
        if over: # not for the encoder, only for the eye
            for q in range(len(out) - len(pics), len(out)): out[q] = (over(out[q].astype('float32') / 255) * GLASS[..., None] * 255).clip(0, 255).astype('uint8')
            pics = over(pics)
        out += [np.zeros_like(s)] * 5; o = (pics * GLASS[..., None] * 255).clip(0, 255).astype('uint8'); k = len(out) - 5 - len(pics); pick = [int(v) for v in os.environ.get('PICK', '0 4 9 15 22 32 70').split()]
        side.append(np.concatenate([o[i] for i in pick], 1)); side.append(np.concatenate([out[k + i] for i in pick], 1))
    c = np.array(cnt).reshape(len(glances), -1); print(name, 'rectangles on the screen: first', c[:, 0], 'mean', round(c[:, 1:].mean()), 'most', c[:, 1:].max(), '=', round(28 + .076 * c[:, 1:].max()), 'of 62 ms')
    f = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '432x514', '-r', '16.667', '-i', '-', '-vf', 'split[a][b];[a]palettegen=255:stats_mode=full[p];[b][p]paletteuse=dither=none:diff_mode=rectangle', f'{HERE}/build/{name}.gif'], stdin=subprocess.PIPE); f.communicate(np.stack(out).tobytes())
    Image.fromarray(np.concatenate(side)).resize((216 * len(pick), 514 * len(side) // 2), 1).save(f'{HERE}/build/{name}.png')
