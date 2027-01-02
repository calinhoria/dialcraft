"""Leaf Shade: the shadow movies -> rectangles by the real encoder -> pictures as the watch shows them. One film for the whole screen on four canvases of 216 x 256;
the digits are only holes in the wall that lies over it. shade.py [rectangles] [films]"""
import sys, os, subprocess, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); B = os.path.abspath('build/enc'); os.makedirs(B, exist_ok=True); os.environ['BUILD'] = B
import numpy as np, cells; from film import TONE, N
CW_, CH_ = 216, 256; cut = lambda p, i: p[1 + 256 * (i // 2):257 + 256 * (i // 2), 216 * (i % 2):216 + 216 * (i % 2)]
if __name__ == '__main__':
    calls = int(sys.argv[1]) if len(sys.argv) > 1 else 75; films = (sys.argv[2] if len(sys.argv) > 2 else 'gust').split(','); t0 = time.time(); F = [TONE[np.load(f'build/{k}.npy')] / 255. for k in films]; sun = np.broadcast_to(TONE[0] / 255., (CH_, CW_, 3))
    IN = 8; first = F[0][-1]; arrive = lambda i: [np.where((np.indices((CH_, CW_)).sum(0) < (k + 1) * 472 / IN)[..., None], cut(first, i), sun) for k in range(IN)] # the shade comes in from a corner
    cells.encode(B + '/t.loop', {str(i): dict(plate=sun, arrive=arrive(i), branches=[[cut(p, i) for p in f] for f in F]) for i in range(4)}, (CW_, CH_), calls, fps=16, ahead=4, ming=400, label='Leaf shade')
    subprocess.run([sys.executable, '../burning-timber/tools/ready.py', B + '/t.loop', 'build/leaf-shade.loop'], check=True); print(os.path.getsize('build/leaf-shade.loop') // 1024, 'KB', round(time.time() - t0), 's')
