"big.py x y x2 y2 zoom: a part of build/look.png enlarged"
import sys; from PIL import Image; a = list(map(int, sys.argv[1:])); im = Image.open('build/look.png').crop(a[:4]); im.resize((im.width * a[4], im.height * a[4]), 0).save('build/big.png')
