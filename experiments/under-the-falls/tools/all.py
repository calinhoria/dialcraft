"""the four GIFs -> previews/rectangle-ideas/7-*.gif and one of them side by side"""
import shutil, subprocess; from PIL import Image, ImageDraw, ImageFont
O = '../../previews/rectangle-ideas/'; N = [('A', 'curtain'), ('B', 'strands'), ('C', 'pool'), ('D', 'cave')]; names = dict(curtain='Curtain', strands='Strands', pool='Drip pool', cave='Behind the falls')
im = Image.new('RGB', (1344, 44), (20, 22, 26)); d = ImageDraw.Draw(im); f = ImageFont.truetype('../../assets/fonts/Inter-Bold.ttf', 24)
for i, (l, n) in enumerate(N): shutil.copy(f'build/{n}.gif', f'{O}7-{l}-{n}.gif'); d.text((i * 336 + 168, 22), f'{l}  {names[n]}', (235, 238, 242), font=f, anchor='mm')
im.save('build/label.png'); cmd = ['ffmpeg', '-v', 'error', '-y'] + sum([['-i', f'build/{n}.gif'] for _, n in N], []) + ['-i', 'build/label.png', '-filter_complex', ''.join(f'[{i}]scale=320:-1:flags=lanczos,pad=336:ih+8:8:0:0x14161a[v{i}];' for i in range(4)) + '[v0][v1][v2][v3]hstack=4[h];[4][h]vstack,split[a][b];[a]palettegen=255[p];[b][p]paletteuse=dither=none', O + '7-all.gif']; subprocess.run(cmd, check=True)
