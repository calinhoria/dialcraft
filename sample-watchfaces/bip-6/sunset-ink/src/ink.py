"""Ink boxes of the live layers (x0 x1 y0 y1, device px) as measured in the editor, read from the saved project. python3 src/ink.py"""
import json, glob, os
FACE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
p = glob.glob(FACE + '/project/*.wfproj.json')[0]
d = json.load(open(p)); m = d.get('inkMeasure') or {}
for k, v in m.items(): print('%-12s x %3d-%3d  y %3d-%3d   (%3d x %3d)   centre %.1f, %.1f' % (k, v[0], v[1], v[2], v[3], v[1] - v[0], v[3] - v[2], (v[0] + v[1]) / 2, (v[2] + v[3]) / 2))
