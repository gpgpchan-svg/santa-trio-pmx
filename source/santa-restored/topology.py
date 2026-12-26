"""Paint only a fold's native surfaces. Infer eye seams by mesh connectivity and dihedral angle."""
import numpy as np, scipy.sparse as sp
def islands(p,f,mask,limit=55):
 ids=np.where(mask)[0];q=f[ids];v=p[q]
 N=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0]);N/=np.linalg.norm(N,axis=1)[:,None]
 E=np.sort(np.stack([q,np.roll(q,1,axis=1)],2),2).reshape(-1,2)
 k=E[:,0]*np.int64(len(p))+E[:,1];r=np.argsort(k);d=np.where(np.diff(k[r])==0)[0]
 A,B=r[d]//3,r[d+1]//3
 ok=(N[A]*N[B]).sum(1)>np.cos(np.radians(limit))
 u,v=A[ok],B[ok]
 grp=sp.csgraph.connected_components(sp.coo_matrix((np.ones(len(u)),(u,v)),shape=(len(q),len(q))),directed=False)[1]
 cc=np.bincount(grp);out=np.full(len(f),-1);out[ids]=np.argsort(np.argsort(-cc))[grp]
 return out
if __name__=='__main__':
 from survey import *
 from PIL import Image
 for w in ['GPT','Gem']:
  p,f,g=data(w);seg=segment(p,f,g,w)
  x,y,z=p[f].mean(1).T
  keep=(seg==0)&(x>6)&(z>862)&(z<888)
  group=islands(p,f,keep,54)
  for j in range(18):
   v=p[np.unique(f[group==j])]
   if len(v):print(w,j,(group==j).sum(),v.min(0).round(1),v.max(0).round(1))
  ids=np.where(keep)[0];i,d,b=raster(p,f[ids],left=7,top=889,w=42,h=27,scale=16)
  pal=np.random.default_rng(664).uniform(30,250,(2000,3));pal[0]=[250,224,214]
  rgb=pal[group[ids[i]]];rgb[i<0]=50;rgb[b.min(2)<.027]*=.80
  Image.fromarray(rgb.astype('uint8')).save(w+'-folds.png')
