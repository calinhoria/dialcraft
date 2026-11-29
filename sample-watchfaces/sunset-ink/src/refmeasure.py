"""Ink boxes of the reference (device px, 390x450 crop of the reference) per region. python3 src/refmeasure.py"""
from PIL import Image
import numpy as np, os
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
ref=np.array(Image.open(ROOT+'/sheets/reference.png').convert('RGB')).astype(int)
S=390/965.0
def reg(x0,y0,x1,y1): # full-image coords -> device
    return tuple(int(round(v)) for v in ((x0-110)*S,(y0-76)*S,(x1-110)*S,(y1-76)*S))
R={'date':(440,285,800,360),'hibiscus':(400,205,810,305),'hour':(235,400,540,640),'minute':(640,400,960,650),'colon':(500,500,640,650),
'rose L':(150,505,560,745),'rose R':(650,490,1050,745),'thermo':(205,805,285,900),'temp':(185,902,345,960),'swashL':(165,955,375,1015),
'batt':(880,835,1005,892),'bat%':(870,900,1010,958),'swashR':(820,955,1025,1015),'feet':(380,1015,470,1075),'steps':(340,1080,490,1140),'swashS':(320,1140,490,1190),
'div1':(500,1030,525,1110),'heart':(695,1015,775,1075),'hr':(690,1080,775,1140),'swashH':(670,1140,830,1190),'div2':(630,1030,655,1110)}
def mask(a):
    lum=a.mean(2); return (lum<75)|((a[:,:,1]<60)&(a[:,:,0]>150))|((a[:,:,1]>a[:,:,0]+10))   # dark ink, red ink, green fill
if __name__=='__main__':
    m=mask(ref)
    for k,(a,b,c,d) in R.items():
        x0,y0,x1,y1=reg(a,b,c,d); sub=m[y0:y1,x0:x1]; ys,xs=np.where(sub)
        if len(xs)==0: print(k,'-'); continue
        print('%-9s x %3d-%3d y %3d-%3d  (%3dx%3d)'%(k,xs.min()+x0,xs.max()+x0+1,ys.min()+y0,ys.max()+y0+1,xs.max()-xs.min()+1,ys.max()-ys.min()+1))
