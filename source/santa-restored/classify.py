"""Identify the native Tripo surfaces. No translated points, fake wings or camera overlays."""
import numpy as np, json
from pathlib import Path
from survey import segment
def params(name):return json.loads((Path(__file__).parent/'curves.json').read_text())[name]
def curves(name,a):
 r=params(name)
 return [np.interp(a,r['a'],r[key]) for key in ('hi','lo','rim')]
def split(p,f,g,w):
 seg=segment(p,f,g,w);q=p[f].mean(1)
 x,y,z=q.T;a=np.abs(x+1.05)
 t=p[f];n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);n/=np.linalg.norm(n,axis=1)[:,None]
 gg=g[f[:,0]]
 hi,lo,rim=curves(w,a)
 main=(seg==0)
 brow=np.isin(gg,{'Gem':[19,50],'GPT':[13],'Clo':[10,47]}[w])
 if w=='GPT':
  from scipy.spatial import cKDTree
  check=q.copy();check[:,0]=-check[:,0]-2.10
  brow|=(seg==4)&(cKDTree(q[brow]).query(check)[0]<1.88)&(np.ptp(t[:,:,2],axis=1)<4.5)
 lower=np.isin(gg,{'GPT':[10,11,12,18,63,64,65,66],'Gem':[1,2,7,10,11,12,40,41,42,46,47,48],'Clo':[11,12,49,50]}[w])
 eye=np.isin(gg,{'GPT':[15,62],'Gem':[8,39],'Clo':[8,9,45,46]}[w])
 upper=np.isin(gg,{'Gem':[3,4,43,44],'GPT':[],'Clo':[3,44,48]}[w])
 from topology import islands
 if w!='Clo':
  for side in [-1,1]:
   sel=main&((x+1.05)*side>7)&(z>862)&(z<888)
   groups=islands(p,f,sel,45 if w=='GPT' else 40)
   if w=='Gem':
    eye|=(groups==3)
    upper|=np.isin(groups,[1,4,5])|((groups==2)&(a>33.5))
   else:
    upper|=(groups==1)|((groups>1)&(a>15)&(z>877.5)&(a>34.4))|((groups>2)&(a>14)&(z>879.4)&(y<-18.4))
 if w=='Clo':
  # A tiny circular pupil highlight touches the orbital skin in the input geometry.
  eye|=main&(x>16.0)&(x<17.6)&(y<-18)&(y>-18.53)&(z>876.8)&(z<878.2)
 if w=='Gem':
  # The undercut of the integral lower eyelid shares the main lamp-shaped eye socket.
  inner=upper&(z<.5*(hi+lo))&(a<34)&(z<lo+1.8)
  upper[inner]=False
  lower|=inner
 # Visible fringe pieces reach below the eyes. Preserve each connected sheet.
 strands=(seg>0)|np.isin(gg,{'GPT':[14,16,67],'Gem':[9,20,21,45,51],'Clo':[]}[w])
 strands &= ~brow
 skin=main&~(eye|upper|brow)
 return dict(brow=brow,lower=lower,eye=eye,upper=upper,strands=strands,skin=skin),seg
if __name__=='__main__':
 from survey import raster,data
 from PIL import Image
 for w in ('GPT','Gem','Clo'):
  p,f,g=data(w);m,seg=split(p,f,g,w)
  ids=np.where(np.logical_or.reduce([v for k,v in m.items() if k!='strands']))[0]
  pal=np.zeros((len(f),3))
  print(w)
  for (k,sel),c in zip(m.items(), [[132,91,94],[155,68,88],[155,210,255],[54,18,48],[142,117,178],[255,200,195]]):
   pal[sel]=c;print(k,sel.sum(),end=' ')
  print()
  i,d,b=raster(p,f[ids],left=-47,top=899,w=92,h=39,scale=11)
  rgb=pal[ids[i]];rgb[i<0]=[207,224,221];rgb[b.min(2)<.021]*=.89
  Image.fromarray(rgb.astype('uint8')).save(w+'-class.png')
