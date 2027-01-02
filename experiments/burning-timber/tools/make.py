"""Burning timber: make.py 09 [rectangles] -> assets/timber-fire.loop, build/plate-N.png"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import numpy as np
from PIL import Image; from concurrent.futures import ProcessPoolExecutor; from fire import burn, over; from plates import plates; import digits
SUB = int(os.environ.get('SUB', 1)); FP = int(os.environ.get('FPS', 16)); IN, BLEND, LEN = 3, 9, (52, 47, 57); sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def colon_plate(): # two blocks cut from the timber of the 1, with the same glowing line around them
    P = plates()[1]; o = np.zeros((214, 80, 3)); m = np.load('build/masks.npy')[10][:, 50:130] / 255.; o[78:124, 17:63] = P[96:142, 68:114]; o[154:200, 17:63] = P[120:166, 68:114]
    from fire import blur; rim = np.clip(m * (1 - blur(m, 1.3)) * 3.2, 0, 1)[..., None]; return o * m[..., None] * (1 - rim) + rim * np.array([1, .3, .05])
def film(d):
    m = np.load('build/masks.npy')[d]; m = m[:, 50:130] if d == 10 else m; f = burn(m, 250, seed=20 + d, fps=FP, sub=SUB); P = colon_plate() if d == 10 else plates()[d]; HUB = 40; mix = lambda a, b, w: a * (1 - w) + b * w
    arrive = [over(P, f[HUB + i - IN]) for i in range(1, IN + 1)] # it burns already in the first picture: a watch is looked at for five seconds, none of them is for lighting the fire
    out = []
    for s, n in zip((75, 130, 185), LEN): out.append([over(P, mix(mix(f[min(HUB + i, 249)], f[s + i], sm(0, BLEND, i)), f[HUB + i - n if i >= n - BLEND else 0], sm(n - BLEND, n, i))) for i in range(1, n + 1)])
    return dict(plate=P, arrive=arrive, branches=out)
if __name__ == '__main__':
    which = [10 if c == ':' else int(c) for c in (sys.argv[1] if len(sys.argv) > 1 else '0123456789')]; calls = int(sys.argv[2]) if len(sys.argv) > 2 else 90
    with ProcessPoolExecutor(4) as ex: films = dict(zip([':' if d == 10 else str(d) for d in which], ex.map(film, which)))
    for k, c in films.items(): Image.fromarray((c['plate'] * 255).astype('uint8')).save(f'build/plate-{k.replace(":", "colon")}.png')
    if len(which) <= 2: np.save('build/want.npy', {k: (np.array([p for v in [c['arrive']] + c['branches'] for p in v]) * 255).astype('uint8') for k, c in films.items()}, allow_pickle=True)
    digits.encode('assets/timber-colon.loop' if which == [10] else f'assets/timber-fire{"" if calls == 90 else calls}.loop', films, (80 if which == [10] else 180, 214), calls, fps=int(os.environ.get('FPS', 16)), ahead=int(os.environ.get('AHEAD', 4)), ming=int(os.environ.get('MING', 500)), label='Burning timber', sparks=dict(n=8, size=[1, 2], vx=[-12, 12], vy=[-95, -45], sway=7, life=[.7, 1.6]), glow=[0xffcc55, 0xcc3300])
