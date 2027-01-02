"""The colours of the day. KEYS: minute of the day -> sky from top to bottom, clouds from thin edge over shadow to light; everything between is mixed. moods.py prints the contrast with the card."""
import numpy as np
CARD = (9, 13, 28); H = lambda h, m=0: h * 60 + m
NIGHT = ([(80, 104, 194), (88, 114, 206), (102, 138, 220)], [(142, 166, 224), (162, 184, 232), (192, 210, 244), (226, 236, 255)])
KEYS = [(H(0), *NIGHT), (H(5), *NIGHT),
    (H(6, 10), [(98, 104, 192), (150, 126, 196), (216, 146, 168)], [(206, 158, 186), (224, 170, 184), (242, 192, 184), (252, 214, 200)]),
    (H(7, 12), [(96, 130, 196), (190, 160, 200), (255, 178, 140)], [(248, 188, 172), (252, 200, 172), (255, 218, 184), (255, 242, 216)]),
    (H(9), [(64, 138, 224), (120, 180, 238), (186, 216, 242)], [(214, 206, 222), (232, 220, 220), (252, 240, 228), (255, 255, 255)]),
    (H(12, 30), [(34, 114, 224), (48, 140, 234), (112, 188, 246)], [(172, 204, 246), (196, 218, 250), (226, 238, 255), (255, 255, 255)]),
    (H(16, 30), [(50, 122, 216), (98, 162, 228), (190, 206, 216)], [(190, 190, 208), (212, 206, 208), (246, 234, 216), (255, 252, 238)]),
    (H(18, 20), [(104, 118, 196), (208, 144, 156), (252, 178, 112)], [(246, 176, 142), (252, 190, 140), (255, 210, 146), (255, 238, 184)]),
    (H(19, 35), [(134, 90, 190), (190, 84, 142), (234, 104, 94)], [(244, 124, 108), (250, 142, 106), (255, 174, 110), (255, 220, 150)]),
    (H(20, 45), [(104, 102, 198), (130, 106, 196), (172, 114, 182)], [(162, 124, 192), (180, 142, 202), (208, 176, 226), (238, 218, 246)]),
    (H(21, 50), *NIGHT), (H(24), *NIGHT)]
SKIES = [H(2), H(5, 35), H(6, 15), H(7, 10), H(8, 5), H(9, 30), H(13), H(16, 30), H(17, 45), H(18, 45), H(19, 35), H(20, 20), H(21, 5)] # the still pictures: each is on show from half way to the one before until half way to the next
STARRY = {0: 1, 1: .5, 12: .6} # how bright the stars are
SWITCH = [(a + b) // 2 for a, b in zip(SKIES, SKIES[1:])] + [H(21, 35)] # the last one: back to the night
def ramp(stops, x, at=None): s = np.array(stops, float); at = np.linspace(0, 1, len(s)) if at is None else at; return np.stack([np.interp(x, at, s[:, i]) for i in range(3)], -1)
def mixed(m, which): T = [k[0] for k in KEYS]; A = np.array([k[which] for k in KEYS], float); i = min(np.searchsorted(T, m, 'right') - 1, len(T) - 2); u = (m - T[i]) / (T[i + 1] - T[i]); return A[i] * (1 - u) + A[i + 1] * u
def gradient(m): return ramp(mixed(m, 1), np.linspace(0, 1, 462))
STEPS = np.arange(16) / 15
def table(stops): return ramp(stops, STEPS, [.36, .5, .78, 1.])
def light(c): c = np.asarray(c, float) / 255; c = np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4); return c @ [.2126, .7152, .0722]
def contrast(a, b=CARD): a, b = light(a), light(b); return (np.maximum(a, b) + .05) / (np.minimum(a, b) + .05)
def which(m): return next((i for i, s in enumerate(SWITCH) if m < s), 0)
if __name__ == '__main__':
    for h in range(24): g = gradient(SKIES[which(h * 60)]); t = table(mixed(h * 60, 2))[5:]; print(f'{h:02}:00 sky {which(h * 60):2} against the card: top {contrast(g[5]):.1f} lowest {contrast(g).min():.1f} | clouds lowest {contrast(t).min():.1f} brightest {contrast(t).max():.1f} | shadow cloud against the sky beside it {min(contrast(t[0], g[150]), 9):.2f}, light cloud {contrast(t[-1], g[150]):.2f}')
