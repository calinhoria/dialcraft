"""pass.py: the tabby walks by behind the sleeping cat; the sleeper is a still picture above the canvas -> build/pass.gif, pass.mp4, pass.png"""
import numpy as np, subprocess; from PIL import Image
w = np.load('build/real-back-12.npy', mmap_mode='r'); s = np.load('build/real-sleep-12.npy', mmap_mode='r'); z = np.load('build/sleeper.npy'); over = lambda f: np.rint(f * (1 - z[..., 3:]) + z[..., :3] * 255).clip(0, 255).astype('uint8')
out = np.stack([over(w[i]) for i in range(16, 240, 2)] + [over(w[0])] * 12 + [s[i] for i in range(0, 120, 2)]); print(len(out) / 12, 's'); i = '-v error -y -f rawvideo -pix_fmt rgb24 -s 432x514 -r 12 -i -'
for c in (f'ffmpeg {i} -c:v libx264 -crf 12 -pix_fmt yuv420p -movflags +faststart build/pass.mp4', f'ffmpeg {i} -vf split[a][b];[a]palettegen=255:stats_mode=full[p];[b][p]paletteuse=dither=none:diff_mode=rectangle build/pass.gif'): subprocess.run(c.split(), input=out.tobytes(), check=True)
T = [6, 14, 24, 36, 46, 52, 72, 82, 92, 98, 106, 130]; Image.fromarray(np.concatenate([np.concatenate([out[j][240:] for j in T[r:r + 4]], 1) for r in (0, 4, 8)])).save('build/pass.png')
