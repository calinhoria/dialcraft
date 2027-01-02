"""sheet.py -> build/look.png: the pictures of pack.py"""
import numpy as np, cv2; z=np.load('build/pics.npz'); g=cv2.resize(cv2.imread('art/garden.png'),(184,216))*.8
f=lambda a:(a[...,2::-1]*(a[...,3:]/255.)+g*(1-a[...,3:]/255.)); C='01234567'
r1=np.concatenate([f(z[f'{h}_{c}']) for h,c in zip(('pink','yellow','white','violet','orange','red','blue','rose'),C)],1); r2=np.concatenate([np.repeat((np.maximum(z[f'line_{c}'],z[f'dots_{c}'])*255)[...,None],3,2) for c in C],1); p=np.zeros((44,r1.shape[1],3))
for i,h in enumerate(('pink','yellow','white','violet')):
    for k in range(8): a=z[f'petal_{h}_{k}']; x=(i*8+k)*40; p[8:30,x:x+22]=a[...,2::-1]*(a[...,3:]/255.)
cv2.imwrite('build/look.png',np.concatenate([r1,r2,p]))
