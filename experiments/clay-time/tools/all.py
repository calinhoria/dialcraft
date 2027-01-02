"""The four GIFs to previews/rectangle-ideas and one with all of them side by side"""
import os, shutil, numpy as np, subprocess; from PIL import Image, ImageDraw, ImageFont, ImageSequence
O = '../../previews/rectangle-ideas/'; N = [('alive', 'A', 'Alive'), ('kneading', 'B', 'Kneading'), ('visitors', 'C', 'Visitors'), ('peek', 'D', 'Peek')]; W, H = 324, 386; G = []; f = ImageFont.truetype('../../assets/fonts/Inter-Bold.ttf', 22)
for n, l, t in N: shutil.copy(f'build/{n}.gif', f'{O}5-{l}-{n}.gif'); G.append([p.convert('RGB').resize((W, H), Image.LANCZOS) for p in ImageSequence.Iterator(Image.open(f'build/{n}.gif'))])
w = W * 4 + 60; p = subprocess.Popen(f'ffmpeg -v error -y -f rawvideo -pix_fmt rgb24 -s {w}x{H + 50} -r 50/3 -i - -vf split[a][b];[a]palettegen=255[p];[b][p]paletteuse=dither=none {O}5-all.gif'.split(), stdin=subprocess.PIPE)
for k in range(112):
    o = Image.new('RGB', (w, H + 50), (0, 0, 0)); d = ImageDraw.Draw(o)
    for i, (n, l, t) in enumerate(N): x = i * (W + 20); o.paste(G[i][k], (x, 46)); d.text((x + W / 2, 22), f'{l}  {t}', font=f, fill=(255, 255, 255), anchor='mm')
    p.stdin.write(o.tobytes()); 
    if k == 22: o.save('build/all.png')
p.stdin.close(); p.wait()
