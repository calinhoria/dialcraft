"""retable.py energy|cells: new colour tables in a finished build/<name>.glow"""
import sys, struct, json, numpy as np; import os; sys.path.insert(0, 'tools'); import pack; p = f'build/{pack.name}.glow'; b = bytearray(open(p, 'rb').read()); z = 8 + struct.unpack_from('<I', b, 4)[0]; s = json.loads(b[8:z]); t = np.frombuffer(bytes(b[z:z + 1024]), '<u4'); n = max(np.nonzero(t)[0]) + 1; used = np.stack([t[:n] >> 16 & 255, t[:n] >> 8 & 255, t[:n] & 255], 1).astype(int)
T = pack.tables(used); assert len(T) == s['hues']; out = [used] + list(T[1:]); print(pack.name, 'colours', n, 'mean error in the first hue', np.abs(T[0] - used).mean().round(1))
for h, q in enumerate(out): b[z + h * 1024:z + h * 1024 + n * 4] = (q[:, 0] << 16 | q[:, 1] << 8 | q[:, 2]).astype('<u4').tobytes()
open(p, 'wb').write(b)
