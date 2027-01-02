"""all.py: the four GIFs side by side with letter and name"""
import os, subprocess; from PIL import Image, ImageDraw, ImageFont
R = '../../previews/rectangle-ideas/'; N = [('A', 'swash', 'Swash'), ('B', 'wash', 'Wash over'), ('C', 'pools', 'Tide pools'), ('D', 'crab', 'Crab')]; G = [Image.open(f'{R}1-{a}-{f}.gif') for a, f, _ in N]; w, h = 300, 357; F = ImageFont.truetype('../../assets/fonts/Inter-Bold.ttf', 22)
W = 4 * (w + 16) + 16; H = h + 60; A = []
for t in range(min(g.n_frames for g in G)):
    o = Image.new('RGB', (W, H), (34, 34, 38)); d = ImageDraw.Draw(o)
    for i, g in enumerate(G): g.seek(t); x = 16 + i * (w + 16); o.paste(g.convert('RGB').resize((w, h), Image.LANCZOS), (x, 46)); d.text((x + w / 2, 24), f'{N[i][0]}  {N[i][2]}', (255, 255, 255), font=F, anchor='mm')
    A.append(o)
KEEP = [(238, 51, 34), (170, 34, 17), (200, 45, 28), (255, 136, 68), (255, 119, 17), (255, 221, 51), (225, 195, 50), (190, 165, 60), (17, 17, 17), (255, 255, 255)] # small things that a common palette forgets
m = Image.new('RGB', (W, H * 6)); [m.paste(A[k * 20 + 5], (0, H * k)) for k in range(6)]; q = m.quantize(244, dither=0).getpalette()[:732] + [v for c in KEEP for v in c]; P = Image.new('P', (1, 1)); P.putpalette(q + [0] * (768 - len(q)))
pal = Image.new('RGB', (16, 16)); pal.putdata([tuple((q + [0] * (768 - len(q)))[k * 3:k * 3 + 3]) for k in range(256)]); pal.save('build/pal.png')
p = subprocess.Popen(f'ffmpeg -v error -y -f rawvideo -pix_fmt rgb24 -s {W}x{H} -r 50/3 -i - -i build/pal.png -lavfi [0][1]paletteuse=dither=none {R}1-all.gif'.split(), stdin=subprocess.PIPE); [p.stdin.write(a.tobytes()) for a in A]; p.stdin.close(); p.wait()
Image.open(R + '1-all.gif').seek(0); g = Image.open(R + '1-all.gif'); print(g.n_frames, g.size); o = Image.new('RGB', (W, H * 4))
for k, t in enumerate((30, 44, 62, 84)): g.seek(t); o.paste(g.convert('RGB'), (0, H * k))
o.save('build/v.png')
