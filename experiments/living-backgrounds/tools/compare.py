"""Movie (left) and what the watch draws (right), as pictures. compare.py lamp"""
import sys, json, struct, numpy as np; from PIL import Image
n = sys.argv[1]; w = np.load(f'build/{n}-want.npy', mmap_mode='r'); B = open(f'assets/{n}.loop', 'rb').read(); ns = json.loads(B[8:8 + struct.unpack_from('<I', B, 4)[0]])['n']; o = Image.new('RGB', (4 * 432 , 514))
for i, (k, t) in enumerate([(0, ns[0] // 3), (1, ns[1] // 2)]):
    d = np.frombuffer(open(f'build/{n}-{k}.out', 'rb').read(), 'uint8').reshape(-1, 240, 432, 3)[t]
    for z, p in enumerate((np.array(w[sum(ns[:k]) + t]), d)): o.paste(Image.fromarray(p).resize((432, 514), 0), ((i * 2 + z) * 432, 0))
o.save(f'build/{n}-compare.png')
