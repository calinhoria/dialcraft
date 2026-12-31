from PIL import Image, ImageFilter
import numpy as np
A='art/'; O='assets/'
def scene(src,dst):
    im=Image.open(A+src).convert('RGB'); w,h=im.size
    nh=round(w*450/390)
    if nh<=h: im=im.crop((0,0,w,nh))
    im=im.resize((390,450),Image.LANCZOS)
    a=np.asarray(im).astype(float); yy=np.arange(450); sm=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1)); f=1-0.40*sm(130,215,yy)*(1-sm(385,450,yy))
    Image.fromarray((a*f[:,None,None]).clip(0,255).astype('uint8')).save(O+dst,optimize=True)
def keyed(im):
    a=np.asarray(im.convert('RGB')).astype(float); m=a.max(axis=2); a=np.where(m[...,None]>=22,a,0)
    al=np.clip((m-22)*255/(255-22),0,255)
    col=np.where(m[...,None]>0,a*255/np.maximum(m[...,None],1),0)
    return Image.fromarray(np.dstack([col,al]).astype('uint8'),'RGBA')
from collections import deque
def blobs(m,grow):
    """label connected blobs of m>22 after growing them by `grow` px; returns list of (y0,y1,x0,x1,area) in full-res px"""
    f=8; H,W=m.shape; h,w=H//f,W//f
    small=(m[:h*f,:w*f]>22).reshape(h,f,w,f).max(axis=(1,3))
    im=Image.fromarray((small*255).astype('uint8')).filter(ImageFilter.MaxFilter(2*(grow//f)+1))
    g=np.asarray(im)>0; seen=np.zeros_like(g); out=[]
    for y in range(h):
        for x in range(w):
            if g[y,x] and not seen[y,x]:
                q=deque([(y,x)]); seen[y,x]=1; ys=[];xs=[]
                while q:
                    cy,cx=q.popleft(); ys.append(cy); xs.append(cx)
                    for dy,dx in((1,0),(-1,0),(0,1),(0,-1)):
                        ny,nx=cy+dy,cx+dx
                        if 0<=ny<h and 0<=nx<w and g[ny,nx] and not seen[ny,nx]: seen[ny,nx]=1; q.append((ny,nx))
                out.append((min(ys)*f,(max(ys)+1)*f,min(xs)*f,(max(xs)+1)*f,len(ys)))
    return [b for b in out if b[4]>3]
def cells(sheet,cols,rows,names,widths=None,heights=None,grow=40):
    """find each sprite as a connected blob (a fixed grid would slice sprites that cross a cell border)"""
    im=Image.open(A+sheet).convert('RGB'); m=np.asarray(im).max(axis=2)
    for g in (grow,32,24,16,8):
        bl=blobs(m,g)
        if len(bl)==len(names): break
    assert len(bl)==len(names),(sheet,len(bl),len(names)); print(sheet,'grow',g,end=' | ')
    cen=[((b[0]+b[1])/2,(b[2]+b[3])/2,b) for b in bl]
    cen.sort(key=lambda c:c[0]); order=[]; per=len(names)//rows
    for r in range(rows): order+=sorted(cen[r*per:(r+1)*per],key=lambda c:c[1])
    for nm,(_,_,b) in zip(names,order):
        y0,y1,x0,x1=b[0],b[1],b[2],b[3]
        sub=np.asarray(im)[y0:y1,x0:x1]; k=keyed(Image.fromarray(sub))
        k=k.crop(k.getchannel('A').point(lambda v:255 if v>6 else 0).getbbox())
        sc=heights[nm]/k.height if heights and nm in heights else widths[nm]/k.width
        k=k.resize((max(1,round(k.width*sc)),max(1,round(k.height*sc))),Image.LANCZOS)
        k.save(O+nm+'.png',optimize=True); print(nm,k.size,end='; ')
for s in ['sunny','dawn','dusk','night','cloudy','cloudyN','snow','snowN','fog','fogN','storm','stormN']: scene('w-%s.png'%s,s+'.png')
cells('sheet-stars.png',4,3,['sa0','sa1','sa2','sa3','sb0','sb1','sb2','sb3','m0','m1','m2','m3'],
 widths=dict(sa0=7,sa1=14,sa2=24,sa3=40,sb0=7,sb1=14,sb2=24,sb3=40,m0=54,m1=70,m2=92,m3=116))
cells('sheet-clouds.png',3,2,['cl0','cl1','cl2','dk0','dk1','dk2'],widths=dict(cl0=96,cl1=142,cl2=200,dk0=110,dk1=170,dk2=230))
cells('sheet-snow.png',4,3,['fa0','fa1','fa2','fa3','fb0','fb1','fb2','fb3','fc0','fc1','fc2','fc3'],
 widths=dict(fa0=3,fa1=5,fa2=8,fa3=12,fb0=14,fb1=17,fb2=20,fb3=23,fc0=30,fc1=34,fc2=38,fc3=42))
cells('sheet-rain.png',4,3,['r0','r1','r2','r3','q0','q1','q2','q3','p0','p1','p2','p3'],
 widths=dict(p0=30,p1=27,p2=30,p3=33),heights=dict(r0=16,r1=22,r2=30,r3=40,q0=22,q1=30,q2=42,q3=56))
cells('sheet-lightning.png',4,1,['l0','l1','l2','l3'],heights=dict(l0=170,l1=130,l2=230,l3=160))
cells('sheet-fog.png',2,3,['fg0','fg1','fg2','fg3','fg4','fg5'],widths=dict(fg0=350,fg1=330,fg2=340,fg3=360,fg4=300,fg5=360))

from PIL import ImageFilter
# soft, out-of-focus flakes for the mid and near layers (macro crystals look fake on a photograph)
src=Image.open(O+'fa3.png')
for pre,sizes,blur in (('fb',[14,17,20,23],0.6),('fc',[28,32,38,44],1.2)):
    for i,w in enumerate(sizes):
        im=src.resize((w,w),Image.LANCZOS).filter(ImageFilter.GaussianBlur(blur)); im.save(O+'%s%d.png'%(pre,i),optimize=True)
import os
if os.path.exists(A+'sheet-foam.png'):
    cells('sheet-foam.png',4,2,['fm%d'%i for i in range(8)],widths=dict(fm0=30,fm1=40,fm2=52,fm3=64,fm4=76,fm5=46,fm6=58,fm7=70))
import random
def tile(name,pics,count,seed,alpha=1.0,scale=1.0):
    rnd=random.Random(seed); T=Image.new('RGBA',(390,450),(0,0,0,0))
    srcs=[(lambda i:i.resize((max(1,round(i.width*scale)),max(2,round(i.height*scale))),Image.LANCZOS))(Image.open(O+p+'.png')) for p in pics]
    for _ in range(count):
        im=rnd.choice(srcs); x=rnd.randint(-5,385); y=rnd.randint(0,449)
        if alpha<1: im=im.copy(); im.putalpha(im.getchannel('A').point(lambda v:int(v*alpha)))
        for dy in (0,-450):   # wraps vertically so the tile repeats without a seam
            L=Image.new('RGBA',(390,450),(0,0,0,0)); L.paste(im,(x,y+dy)); T=Image.alpha_composite(T,L)
    T.save(O+name+'.png',optimize=True); print(name)
tile('rainf',['r0','r1','r2','r3'],130,3,0.9,0.55)
tile('rainn',['q0','q1','q2','q3'],52,4,1.0,0.5)
tile('snowf',['fa1','fa2','fa3','fa2','fa1','fa0'],110,5)
