"""Colour as a variable: the movie only knows how bright a place is; the hue comes at waking. Every hue gets the same brightness steps, so the contrast stays."""
import numpy as np, colorsys
lin = lambda a: np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4); srgb = lambda a: np.where(a <= .0031308, a * 12.92, 1.055 * np.maximum(a, 1e-9) ** (1 / 2.4) - .055); K = np.array([.2126, .7152, .0722])
def tone(h, L): # the colour of hue h (degrees) with brightness L: darker, or mixed with white
    c = lin(np.array(colorsys.hsv_to_rgb(h % 360 / 360, 1, 1))); l = c @ K; return srgb(c * L / l if L <= l else c + (1 - c) * (L - l) / (1 - l))
def ramp(h0, h1, steps, gain=1, n=96):
    """steps: [(I, brightness)]; the hue goes from h0 (dark) to h1 (bright). -> f(I) -> rgb"""
    I = np.linspace(0, steps[-1][0], n); L = np.minimum(np.interp(I, *zip(*steps)) * gain, .9); u = I / I[-1]; d = (h1 - h0 + 180) % 360 - 180; T = np.stack([tone(h0 + d * x, l) for x, l in zip(u, L)])
    return lambda i: T[np.rint(np.clip(i / I[-1], 0, 1) * (n - 1)).astype(int)]
