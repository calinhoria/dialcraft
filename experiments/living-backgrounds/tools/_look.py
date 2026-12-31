import sys; sys.path.insert(0,'tools'); from movies import *
o=Image.new('RGB',(4*324,2*386))
for j,(n,C) in enumerate(MOVIES.items()):
    c=C()
    for i,(t,b) in enumerate([(0,0),(.3,0),(.5,1),(.7,2)]): o.paste(Image.fromarray(np.clip(c.frame(t,b),0,255).astype('uint8')).resize((324,386)),(i*324,j*386))
o.save('build/movies.png')
