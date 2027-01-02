"""The digits as white shapes on black, every one in a cell of 180 x 214 points -> art/guide.png (5 x 2, 4 times as large) and build/masks.npy.
The cell: 34 points above the digit for the flames, 172 the digit, 8 below. ':' (10) has the same height and is 70 wide."""
import numpy as np, os
from PIL import Image, ImageDraw, ImageFont
CW, CH, TOP, DH, K = 180, 214, 34, 172, 4
FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../assets/fonts/Montserrat-Bold.ttf')
def digit(c):
    f = ImageFont.truetype(FONT, 900); i = Image.new('L', (1400, 1400)); d = ImageDraw.Draw(i); d.text((400, 100), c, 255, font=f, stroke_width=9, stroke_fill=255); i = i.crop(i.getbbox())
    w = {'1': 116, '4': 168, '7': 152}.get(c, 160); i = i.resize((w * K, DH * K), Image.LANCZOS)
    out = Image.new('L', (CW * K, CH * K)); out.paste(i, ((CW - w) * K // 2, TOP * K)); d = ImageDraw.Draw(out)
    if c == '1': # a stem in the middle that stands on a foot
        out.paste(0, (0, 0, CW * K, CH * K)); s = lambda *p: [((90 + (x - 90) * 1.13) * K, (206 - (206 - y) * DH / 160) * K) for x, y in p]
        d.polygon(s((70, 46), (114, 46), (114, 166), (138, 166), (138, 206), (42, 206), (42, 166), (68, 166), (68, 93), (44, 102), (38, 66)), 255)
    return out
def colon(): o = Image.new('L', (CW * K, CH * K)); d = ImageDraw.Draw(o); [d.rounded_rectangle([(CW / 2 - 21) * K, y * K, (CW / 2 + 21) * K, (y + 42) * K], 9 * K, 255) for y in (80, 156)]; return o
if __name__ == '__main__':
    g = [digit(c) for c in '0123456789']; s = Image.new('L', (CW * K * 5, CH * K * 2))
    for i, p in enumerate(g): s.paste(p, (i % 5 * CW * K, i // 5 * CH * K))
    s.resize((1800, 856), Image.LANCZOS).save('art/guide.png'); np.save('build/masks.npy', np.stack([np.asarray(p.resize((CW, CH), Image.LANCZOS)) for p in g + [colon()]]))
