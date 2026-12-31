"""the shapes of every moving part and where each one lies on the parts sheet (1296 x 1542, Z sheet pixels per screen pixel). Run it to draw the guide for GPT Image."""
import os
from PIL import Image, ImageDraw
Z, SHEET = 5, (1296, 1542)
# measured on the original: minute hand 86 %, seconds hand 92 %, hour hand 51 % of the dial's radius; the blades start right beside the hub
HOUR = [('base', [(16, 100), (28, 100), (28, 112), (36, 167), (8, 167), (16, 112)]), ('frame', [(22, 4), (41, 36), (33, 102), (11, 102), (3, 36)]), ('lume', [(22, 10.5), (36.8, 37), (29.6, 98.4), (14.4, 98.4), (7.2, 37)])]
MINUTE = [('base', [(13.5, 168), (22.5, 168), (22.5, 190), (31, 244), (5, 244), (13.5, 190)]), ('frame', [(18, 4), (29, 44), (26.5, 172), (9.5, 172), (7, 44)]), ('lume', [(18, 17), (25.6, 44.4), (23.4, 169), (12.6, 169), (10.4, 44.4)])]
SECOND = [('base', [(14.9, 66), (17.1, 66), (17.6, 206), (26, 262), (23, 288), (9, 288), (6, 262), (14.4, 206)]), ('red', [(16, 22), (20.5, 48), (17.3, 62), (17.3, 118), (14.7, 118), (14.7, 62), (11.5, 48)]), ('frame', [(15, 4), (17, 4), (17.2, 27), (14.8, 27)])]
SLIM = [('base', [(18.5, 46), (25.5, 46), (28, 61), (16, 61)]), ('frame', [(19, 42), (25, 42), (27, 24), (22, 5), (17, 24)])]
DAYN = [('base', [(12, 62), (32, 62), (23.4, 5), (20.6, 5)]), ('warm', [(18.6, 38), (25.4, 38), (22.5, 10), (21.5, 10)])]
PARTS = dict(hour=((44, 172), (22, 117), (10, 60), HOUR), minute=((36, 250), (18, 194), (66, 28), MINUTE), second=((32, 292), (16, 206), (116, 8), SECOND),
             cap=((30, 30), (15, 15), (178, 24), None), slim=((44, 70), (22, 46), (171, 80), SLIM), day=((44, 70), (22, 46), (171, 180), DAYN))   # third: where the part's top left corner lies on the sheet
COL = dict(base=(24, 24, 26), frame=(238, 238, 234), lume=(208, 211, 205), red=(214, 28, 40), warm=(240, 172, 36))
def draw():
    K = 3; im = Image.new('RGB', (SHEET[0] * K, SHEET[1] * K), (128, 128, 128)); d = ImageDraw.Draw(im); q = Z * K
    for size, piv, (ox, oy), pieces in PARTS.values():
        for role, pts in pieces or []: d.polygon([((ox + x) * q, (oy + y) * q) for x, y in pts], fill=COL[role])
        if pieces is None or size == (44, 70):
            cx, cy = (ox + piv[0]) * q, (oy + piv[1]) * q
            for r, col in (((11.6, (30, 31, 33)), (10.4, (70, 72, 75)), (6, (30, 31, 33)), (4.8, (84, 86, 90)), (1.8, (24, 24, 26))) if pieces is None else ((5.2, (40, 41, 43)), (2.2, (120, 122, 126)), (1.1, (24, 24, 26)))): d.ellipse([cx - r * q, cy - r * q, cx + r * q, cy + r * q], fill=col)
    return im.resize(SHEET, Image.LANCZOS)
if __name__ == '__main__': draw().save(os.path.dirname(os.path.abspath(__file__)) + '/art/parts-guide.png')
