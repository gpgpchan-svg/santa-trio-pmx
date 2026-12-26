import numpy as np
from pathlib import Path
src=Path(__file__).resolve().parent.parent/'santa-trio'
def data(w):
 d=np.load(src/w/'assembly/head.npz')
 return d['vert'],d['f'],d['g']
if __name__=='__main__':
 for w in ['GPT','Gem','Clo']:
  p,f,g=data(w)
  x,y,z=p.T
  print(w,len(p),len(f))
  m=(abs(x)<60)&(y<0)&(z>843)&(z<934)
  for i in np.unique(g[m]):
   q=p[g==i]
   if len(q)<20:continue
   print(i,len(q),m[g==i].sum(),q.min(0).round(1),q.max(0).round(1))
import ctypes as ct
def raster(p,f,left=-55,top=935,w=110,h=90,scale=9,yaw=0):
 r=ct.CDLL(str(Path(__file__).resolve().parent/'raster.so'))
 x,y,z=p.T
 a=yaw*np.pi/180
 v=np.ascontiguousarray(np.column_stack([(x*np.cos(a)+y*np.sin(a)-left)*scale,(top-z)*scale,y*np.cos(a)-x*np.sin(a)]),dtype='float64')
 f=np.ascontiguousarray(f,dtype=np.int32)
 W=int(w*scale);H=int(h*scale)
 idx=np.full((H,W),-1,np.int32);depth=np.full((H,W),1e3);bary=np.zeros((H,W,3))
 def c(v):return ct.c_void_p(v.ctypes.data)
 r.render(W,H,c(v),c(f),len(f),c(idx),c(depth),c(bary))
 return idx,depth,bary
def connected(p,f,sel):
 import scipy.sparse as sp
 q=f[sel]
 u,v=q.ravel(),np.roll(q,1,axis=1).ravel()
 m=sp.csgraph.connected_components(sp.coo_matrix((np.ones(len(u)),(u,v)),shape=(len(p),len(p))),directed=False)[1]
 c=np.bincount(m[q[:,0]])
 labels=np.full(len(f),-1)
 labels[sel]=np.argsort(np.argsort(-c))[m[q[:,0]]]
 return labels
def segment(p,f,g,w):
 x,y,z=p[f].mean(1).T
 m=(g[f[:,0]]=={'GPT':2,'Clo':1,'Gem':0}[w]) & (abs(x+1)<46)&(y<3)&(z>848)&(z<914)
 return connected(p,f,m)
def diag(w):
 from PIL import Image
 p,f,g=data(w)
 labels=segment(p,f,g,w)
 c=p[f].mean(1)
 print(w)
 for i in range(25):
  t=c[labels==i]
  if len(t)<=4:break
  print(i,len(t),t.min(0).round(1),t.max(0).round(1))
 idx,d,b=raster(p,f,left=-49,top=915,w=98,h=65,scale=8)
 rng=np.random.default_rng(394)
 colors=rng.uniform(60,240,(2000,3))
 tab=np.where(labels<0,1000+g[f[:,0]],labels)
 img=colors[tab[idx]]*(.83+.004*(-d))[:,:,None]
 img[b.min(2)<.032]*=.5
 img[idx<0]=0
 Image.fromarray(img.clip(0,255).astype('uint8')).save(w+'-labels.png')
if __name__=='__main__':
 for w in ['GPT','Gem','Clo']:diag(w)
