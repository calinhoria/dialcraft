"""make.py [rectangles] -> assets/ink.loop: places '0'..'3' (a cell of the screen each): the ink spreads, then one round without an end. Ready rectangles."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); B = os.path.abspath('build/enc'); os.makedirs(B, exist_ok=True); os.environ['BUILD'] = B
import numpy as np, subprocess, ink, cells; from concurrent.futures import ProcessPoolExecutor; from paper import CW, CH, XS, YS
def one(t): return ink.marbled(t, None if t >= 0 else 1 + t / ink.IN).astype('float32')
if __name__ == '__main__':
    calls = int(sys.argv[1]) if len(sys.argv) > 1 else 70; ts = list(range(1 - ink.IN, ink.LOOP + 1))
    with ProcessPoolExecutor(5) as ex: F = list(ex.map(one, ts, chunksize=8))
    cut = lambda p, i: p[YS[i // 2] - 26:YS[i // 2] - 26 + CH, XS[i % 2] - 40:XS[i % 2] - 40 + CW]; np.save('build/hub.npy', F[ink.IN - 1]); print('join', float(np.abs(F[ink.IN - 1] - F[-1]).max()))
    d = [float(np.abs(a - b).mean()) for a, b in zip(F[ink.IN - 1:], F[ink.IN:])]; print('change a picture: mean', round(np.mean(d), 4), 'most', round(max(d), 4))
    cells.encode(B + '/ink.loop', {str(i): dict(plate=np.broadcast_to(ink.NAVY, (CH, CW, 3)).astype(float), arrive=[cut(p, i) for p in F[:ink.IN]], branches=[[cut(p, i) for p in F[ink.IN:]]]) for i in range(4)}, (CW, CH), calls, fps=16, ahead=4, ming=500, label='Marbled ink')
    os.makedirs('assets', exist_ok=True); subprocess.run([sys.executable, '../burning-timber/tools/ready.py', B + '/ink.loop', 'assets/ink.loop'], check=True)
