"""Fire that grows out of the edges of a shape (stable fluids, after living-backgrounds/tools/flames.py).
burn(mask, frames, light): brightness 0..1 of every picture, in the cell of the mask. light: seconds in which the fire climbs from the foot to the top, 0: it burns already."""
import numpy as np
PX, PT, PB = 38, 26, 16 # room around the cell: it wraps round
def blur(a, s):
    fy, fx = np.fft.fftfreq(a.shape[0])[:, None], np.fft.rfftfreq(a.shape[1])[None]; return np.fft.irfft2(np.fft.rfft2(a) * np.exp(-2 * (np.pi * s) ** 2 * (fx ** 2 + fy ** 2)), a.shape)
def burn(mask, frames, light=0, seed=5, warm=70, sub=2, fps=20):
    m = np.pad(mask.astype(float) / 255, ((PT, PB), (PX, PX))); M, N = m.shape; r = np.random.default_rng(seed); y, x = np.mgrid[0:M, 0:N].astype(float)
    soft = blur(m, 2.0); gy, gx = np.gradient(soft); up = np.clip(gy / .2, 0, 1); side = np.clip(np.abs(gx) / .2, 0, 1) * (gy > -.03) # gy > 0: free air above it
    edge = np.clip(up ** .8 + .30 * side, 0, 1); inside = blur(m, 1)
    k = 26; ang = r.uniform(0, 6.283, k); wl = r.uniform(20, 62, k); kx, ky = np.cos(ang) * 6.283 / wl, np.sin(ang) * 6.283 / wl; om = r.uniform(.4, 1.7, k) * 6.283 * r.choice([-1, 1], k); ph = r.uniform(0, 6.283, k)
    ex, ey = np.exp(1j * np.outer(x[0], kx)), np.exp(1j * np.outer(y[:, 0], ky))
    fx, fy = np.fft.rfftfreq(N)[None], np.fft.fftfreq(M)[:, None]; k2 = fx ** 2 + fy ** 2; k2[0, 0] = 1
    u = np.zeros((M, N)); v = np.zeros((M, N)); T = np.zeros((M, N)); out = []; wall = np.clip((8 - y) / 8, 0, 1) + np.clip((8 - x) / 8, 0, 1) + np.clip((x - N + 9) / 8, 0, 1)
    def adv(f, q):
        a0, a1, b0, b1, p, w = q; return (f[b0, a0] * (1 - p) + f[b0, a1] * p) * (1 - w) + (f[b1, a0] * (1 - p) + f[b1, a1] * p) * w
    if light: warm = 0
    for n in range((frames + warm) * sub):
        t = n / 40; wave = ((ey * np.exp(1j * (ph + om * t))) @ ex.T).real / np.sqrt(k / 2)
        src = edge * np.clip(.52 + .62 * wave, 0, 1.15)
        if light: front = PT + 214 - 206 * min(1.3, n / sub / fps / light); src = src * np.clip((y - front) / 14, 0, 1)
        T = np.maximum(T, src)
        cv = (np.roll(v, -1, 1) - np.roll(v, 1, 1) - np.roll(u, -1, 0) + np.roll(u, 1, 0)) / 2; ac = np.abs(cv); gx2, gy2 = (np.roll(ac, -1, 1) - np.roll(ac, 1, 1)) / 2, (np.roll(ac, -1, 0) - np.roll(ac, 1, 0)) / 2; g = np.hypot(gx2, gy2) + 1e-4
        u += .17 * gy2 / g * cv; v += -.17 * gx2 / g * cv - .18 * T; u *= 1 - .5 * np.clip(wall, 0, 1); v *= 1 - .5 * np.clip(wall, 0, 1)
        U, V = np.fft.rfft2(u), np.fft.rfft2(v); D = np.fft.rfft2(.03 * np.clip(T, 0, 1)); D[0, 0] = 0; d = (fx * U + fy * V - D / (2j * np.pi)) / k2; u, v = np.fft.irfft2(U - fx * d, (M, N)), np.fft.irfft2(V - fy * d, (M, N))
        px, py = x - u, y - v; a, b = np.floor(px).astype(int), np.floor(py).astype(int); q = (a % N, (a + 1) % N, b % M, (b + 1) % M, px - a, py - b)
        u, v, T = adv(u, q) * .975, adv(v, q) * .975, adv(T, q); T = np.clip(T - .0095 - .022 * T, 0, None) * (1 - .4 * np.clip(wall, 0, 1))
        if n % sub == sub - 1 and n >= warm * sub: out.append((blur(T, .9) * (1 - np.clip(blur(m, 2) * 2.6 - 1.5, 0, 1)))[PT:M - PB, PX:N - PX].astype('float32') * np.clip(np.arange(M - PT - PB) / 12, 0, 1)[:, None] ** .6) # only at the edges, never in front of the wood: flat rectangles would hide its grain
    return np.array(out)
def colour(T):
    T = np.clip(T * 1.25 - .05, 0, 1); T = T * np.clip((T - .2) / .14, 0, 1); return np.stack([np.clip(1.55 * T, 0, 1) ** .9, .86 * T ** 1.75, .38 * T ** 4], -1)
def over(plate, T): return 1 - (1 - plate) * (1 - colour(T)) # light is added to light
