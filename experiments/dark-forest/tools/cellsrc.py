"""The approved picture, cut into the four places: cell(i) -> (206 k, 176 k, 3) in points of the cell, known(i) -> where the picture shows the scene."""
import numpy as np, os; from PIL import Image; from paper import mask, CW, CH
SRC = '../../previews/rectangle-ideas/21-dark-forest-lightning.png'; BOX = [(76, 419, 62, 651), (461, 1012, 45, 663), (55, 538, 766, 1391), (546, 1025, 764, 1394)]
IM = Image.open(SRC).convert('RGB')
def cell(i, k=4):
    a, b, c, d = BOX[i]; w = 104 if i == 0 else 160; x0 = (CW - w) / 2; sx, sy = (b - a) / w, (d - c) / 196
    return np.asarray(IM.transform((CW * k, CH * k), Image.AFFINE, (sx / k, 0, a - x0 * sx, 0, sy / k, c - 5 * sy), Image.BICUBIC)).astype('float32') / 255
