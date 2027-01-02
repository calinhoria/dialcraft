"""make.py [rectangles] -> assets/peek.loop: places '0'..'3': the balls come out, then one round without an end. Ready rectangles."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); B = os.path.abspath('build/enc'); os.makedirs(B, exist_ok=True); os.environ['BUILD'] = B
import subprocess, clay, cells
N, IN = 112, 12; _, C, _ = clay.peek(N); calls = int(sys.argv[1]) if len(sys.argv) > 1 else 70
cells.encode(B + '/peek.loop', {str(i): dict(plate=p, arrive=F[:IN], branches=[F[IN:] + F[:IN]]) for i, (x, y, p, F) in enumerate(C)}, (216, 240), calls, fps=16, ahead=2, ming=300, label='Clay balls')
os.makedirs('assets', exist_ok=True); subprocess.run([sys.executable, '../burning-timber/tools/ready.py', B + '/peek.loop', 'assets/peek.loop'], check=True)
