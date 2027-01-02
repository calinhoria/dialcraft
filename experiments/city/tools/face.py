"""face.py <folder of the project> -> build/city/recipe.json: sky, walls with curtains, amber digits (only if something fails), date, always-on, code"""
import sys, os; DEST = os.path.abspath(sys.argv[1]); sys.argv = ['city-face.py']
import numpy as np; from city import HERE, GLASS, PX, PY, WW, WH, WARM, TV, DARK, night, blur, yy; sys.path.insert(0, HERE + '/../square-digits/tools'); import kit; from kit import pic, shape, CELL, D, CW, CH, PAD
SKY = np.array([.022, .033, .075]); COLS, ROWS = 13, 14; hexa = lambda a: [int(r) << 16 | int(g) << 8 | int(b) for r, g, b in np.rint(np.array(a) * 15).astype(int) * 17]
back = pic('back_0.png', night(np.random.default_rng(3)).clip(0, 1) * GLASS[..., None], 200); at = {}; covers = {}; prev = []; plates = {}
for c in '0123456789':
    r = np.random.default_rng(50 + int(c)); m = shape(c)[CELL]; frame = np.ones((CH, CW)); shade = np.zeros((CH, CW)); spill = np.zeros((CH, CW)); W = []; lit = np.zeros((CH, CW, 3))
    for k in range(COLS * ROWS):
        x, y = PAD + 2 + k % COLS * PX, PAD + 2 + k // COLS * PY
        if x + WW > CW or y + WH > CH or m[y:y + WH, x:x + WW].mean() < .30: continue
        W.append(k); q = np.s_[y:y + WH, x:x + WW]; frame[q] = 0; spill[q] = 1; a = r.random(); s = np.zeros((WH, WW)); s[:, WW // 2] = .55
        if a < .5: s[3] = .5
        if a < .30: s[:, :2] = .32; s[:, -2:] = .32
        elif a < .45: s[:4] = .38
        elif a < .55: s[6:, 2:5] = .45
        shade[q] = (s + np.linspace(0, .22, WH)[:, None]).clip(0, .8); lit[q] = WARM[r.integers(6)] if r.random() < .88 else DARK[0]
    at[c] = W; gy, gx = np.gradient(blur(m, 1.6)); wall = np.array([.150, .125, .118]) * (1 + np.clip((gx + gy) * 3.5, -.6, 1.9))[..., None]; inn = np.where(frame > 0, 1, shade); out = np.clip(blur(spill, 1) * 2, 0, 1); out[spill > 0] = 1; A = inn * m + out * (1 - m); k = wall * (frame * m)[..., None] + SKY * (out * (1 - m))[..., None]; cov = np.dstack([k / np.maximum(A, 1e-6)[..., None], A]); covers[c] = pic(f'cover_{c}.png', cov); p = lit * (1 - A[..., None]) + k; prev.append(pic(f'preview_{c}__src.png', np.dstack([p, np.maximum(m, out * .0)]))); plates[c] = pic(f'digit_0_{c}.png', np.dstack([np.broadcast_to(np.array([.93, .67, .30]), (kit.DH, kit.DW, 3)), shape(c)[D]]))
kit.common(back, plates, covers, prev, (228, 214, 190), [.74, .66, .52])
kit.recipe(HERE, 'city', 'City Lights', 'Every digit is a house at night: floor by floor the windows light up, never twice in the same way.', DEST, dict(hues=1, live=dict(at=at, cols=COLS, floors=13, pitch=[PX, PY], size=[WW, WH], **{'from': [PAD + 2, PAD + 2]}, warm=hexa(WARM) + hexa(WARM * .9), tv=hexa(TV) + hexa(TV * .72), dark=hexa(DARK))), ['windows.js'])
