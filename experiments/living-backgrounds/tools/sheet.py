from PIL import Image
import os
o=Image.new('RGB',(4*324,3*386))
for j,n in enumerate(['fire','lava','blob']):
    d=open(f'build/{n}-shots.rgb','rb').read(); k=len(d)//311040
    for z,i in enumerate(range(0,k,2)): 
        if z<4: o.paste(Image.frombytes('RGB',(432,240),d[i*311040:(i+1)*311040]).resize((432,514),0).resize((324,386)),(z*324,j*386))
o.save('build/shots.png'); a=Image.new('RGB',(864,514))
for i,n in enumerate(['snow','rain']): a.paste(Image.open(f'art/{n}.png').convert('RGB').resize((432,514)),(i*432,0))
a.save('build/art.png')
