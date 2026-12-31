"""Flames of our own: hot gas that rises, swirls and cools (stable fluids, FFT). -> build/flames.npy, brightness 0-255, 270 rows x 330."""
import numpy as np
from PIL import Image
N, M = 192, 224  # columns, rows (row 0 is the floor); wraps round, with room to spare at the sides and above
def run(count, seed=5, warm=160, sub=2):
    r = np.random.default_rng(seed); u = np.zeros((M, N)); v = np.zeros((M, N)); T = np.zeros((M, N)); x, y = np.meshgrid(np.arange(N), np.arange(M))
    kx, ky = np.meshgrid(np.fft.fftfreq(N), np.fft.rfftfreq(M), indexing='xy'); kx = np.fft.fftfreq(N)[None, :N // 2 + 1] * 0 + np.fft.rfftfreq(N)[None]; ky = np.fft.fftfreq(M)[:, None]; k2 = kx ** 2 + ky ** 2; k2[0, 0] = 1
    def adv(f, dt):
        px, py = x - u * dt, y - v * dt; a, b = np.floor(px).astype(int), np.floor(py).astype(int); q, w = px - a, py - b; a0, a1, b0, b1 = a % N, (a + 1) % N, b % M, (b + 1) % M
        return (f[b0, a0] * (1 - q) + f[b0, a1] * q) * (1 - w) + (f[b1, a0] * (1 - q) + f[b1, a1] * q) * w
    ph = r.uniform(0, 6.28, (5, 3)); out = []; floor = np.clip((y - 200) / 20, 0, 1) + np.clip((3 - y) / 3, 0, 1); cx = N / 2
    for n in range((count + warm) * sub):
        t = n * .05; src = np.zeros(N)
        for i, (c, w, s) in enumerate([(-26, 9, .9), (-9, 11, 1.1), (9, 10, 1.05), (27, 9, .85), (0, 24, .55)]):
            src += s * (.75 + .35 * np.sin(t * (1.1 + .37 * i) + ph[i, 0]) + .25 * np.sin(t * (2.7 + .5 * i) + ph[i, 1])) * np.exp(-((np.arange(N) - cx - c - 4 * np.sin(t * .8 + ph[i, 2])) / w) ** 2)
        band = np.exp(-((y - 7) / 4.0) ** 2); T = np.maximum(T, np.clip(src, 0, 1.25)[None] * band)
        cv = (np.roll(v, -1, 1) - np.roll(v, 1, 1) - np.roll(u, -1, 0) + np.roll(u, 1, 0)) / 2; ac = np.abs(cv); gx, gy = (np.roll(ac, -1, 1) - np.roll(ac, 1, 1)) / 2, (np.roll(ac, -1, 0) - np.roll(ac, 1, 0)) / 2; g = np.hypot(gx, gy) + 1e-4
        u += .16 * gy / g * cv - .0008 * (x - cx) * np.clip(1 - y / 120, 0, 1) * (T > .02); v += -.16 * gx / g * cv + .075 * T
        u *= 1 - .5 * floor; v *= 1 - .5 * floor; U, V = np.fft.rfft2(u), np.fft.rfft2(v); D = np.fft.rfft2(.055 * np.clip(T, 0, 1) * np.exp(-y / 45)); D[0, 0] = 0; d = (kx * U + ky * V - D / (2j * np.pi)) / k2; u, v = np.fft.irfft2(U - kx * d, (M, N)), np.fft.irfft2(V - ky * d, (M, N))
        u, v, T = adv(u, 1), adv(v, 1), adv(T, 1); u *= .996; v *= .996; T = np.clip(T - .0085 - .007 * T, 0, None) * (1 - .3 * floor)
        if n % sub == 0 and n >= warm * sub: out.append(T[4:154, 6:186][::-1].copy())
    return np.array(out)
if __name__ == '__main__':
    f = run(420); f = np.clip(f * 1.15, 0, 1); print(f.shape, round(float(f.mean()), 3), [round(float((f[k] > .15).any(1).mean()), 2) for k in range(0, 420, 60)])
    np.save('build/flames.npy', np.stack([np.asarray(Image.fromarray((p * 255).astype('uint8')).resize((330, 270), Image.BICUBIC)) for p in f]))
    a = np.load('build/flames.npy'); Image.fromarray(np.concatenate([a[i] for i in range(0, 420, 84)], 1)).save('build/flames.png')
