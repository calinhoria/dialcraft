import json, base64, sys
from PIL import Image, ImageDraw
t, W, H = ('bip-max', 432, 514); s = json.load(open('build/shots.json')); A = f'face/assets/{t}/'; o = Image.new('RGB', (6 * 300, 2 * 357), '#333')
D = [Image.open(A + f'images/d{i}.png') for i in range(10)]; C = Image.open(A + 'images/colon.png'); cw, kw = D[0].width, C.width
for i, n in enumerate(['waves', 'hearth', 'lamp', 'blob', 'snow', 'rain']):
    for j in (0, 1):
        q = s[n + str(j)]; im = Image.new('RGB', (W, H))
        if q['still']: im.paste(Image.open(A + q['still']), (0, 0))
        for l in q['layers']: p = Image.frombytes('RGBA', (W, H), base64.b64decode(l)); im.paste(p, (0, 0), p)
        x, y = round((W - 4 * cw - kw) / 2), round(H * .13)
        for g in (D[1], D[0], C, D[0], D[9]): im.paste(g, (x, y), g); x += g.width
        m = Image.new('L', (W, H)); ImageDraw.Draw(m).rounded_rectangle((0, 0, W - 1, H - 1), 106, fill=255); r = Image.new('RGB', (W, H), '#333'); r.paste(im, (0, 0), m); o.paste(r.resize((294, 350), Image.LANCZOS), (i * 300 + 3, j * 357 + 3))
o.save('build/face.png')
