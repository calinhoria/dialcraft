"""the 18 pictures of the film that differ most from each other, in their order -> build/film.png (6 x 3)"""
import numpy as np; from PIL import Image
f = np.memmap('build/film.rgb', 'uint8').reshape(-1, 514, 432, 3); s = f[:, ::4, ::4].astype('float32') ** .7; s = s.reshape(len(s), -1); pick = [0]; d = np.full(len(s), 1e9)
while len(pick) < 18: d = np.minimum(d, np.abs(s - s[pick[-1]]).max(1) * 4 + np.abs(s - s[pick[-1]]).mean(1) * 8); d[max(0, pick[-1] - 3):pick[-1] + 4] = 0; pick.append(int(d.argmax()))
pick.sort(); print('film stills', pick); Image.fromarray(np.concatenate([np.concatenate([f[k] for k in pick[j:j + 6]], 1) for j in (0, 6, 12)])).save('build/film.png')
