import sys; from face import *; import aurora as A
R = []
for l in ('soft', 'rays'):
    r = []
    for k in (0, 40, 80, 120):
        q = A.tones(A.picture(k, l)); o = sky(); o[:480] = np.where(q[..., None] > 0, A.TONE[q], o[:480]); r.append(join(o, '1009' if k < 80 else '2346') if k != 120 else (o * screen).astype('uint8'))
    R.append(np.concatenate(r, 1))
Image.fromarray(np.concatenate(R)).save('build/look.png')
