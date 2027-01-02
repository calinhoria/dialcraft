"""guide.py <out.png>: the ten digits in Montserrat Bold, equal cells 5 x 2, cream on magenta"""
import sys, glob, os; from PIL import Image, ImageDraw, ImageFont
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)) + '/../../ink-windows/tools', os.path.dirname(os.path.abspath(__file__)) + '/../../square-digits/tools']; import digits; F = digits.paper.FONTS + 'Montserrat-Bold.ttf'
im = Image.new('RGB', (1536, 1024), (255, 0, 255)); f = ImageFont.truetype(F, 560)
for i, c in enumerate('0123456789'):
    b = f.getbbox(c); g = Image.new('L', (b[2] - b[0], b[3] - b[1])); ImageDraw.Draw(g).text((-b[0], -b[1]), c, font=f, fill=255); z = 400 / g.height; w = min(270, round(g.width * z * .88)); g = g.resize((w, 400), 1); im.paste((240, 205, 165), (round(1536 / 5 * (i % 5 + .5) - w / 2), 512 * (i // 5) + 56), g)
im.save(sys.argv[1])
