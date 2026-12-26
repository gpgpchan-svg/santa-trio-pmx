"""Build seam islands without changing any 3D point, normal, weight or expression."""
import numpy as np
def uv_area(uv,f):
 q=uv.astype(np.float32).astype(np.float64)[f]*1024.
 x,y=(q[:,1]-q[:,0]).T;a,b=(q[:,2]-q[:,0]).T
 return .5*np.abs(x*b-y*a)
def clean(p):
 f=p['f']
 edges=np.sort(np.stack((f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]),axis=1),axis=2)
 key=(edges[:,:,0].astype('i8')*len(p['p'])+edges[:,:,1]).ravel()
 names,count=np.unique(key,return_counts=True)
 # Preserve Tripo's touching sheets as separate PMX surfaces, not one edge with 3+ neighbours.
 branching=np.isin(key,names[count>2]).reshape(-1,3).any(1)
 area=uv_area(p['uv'],f)
 pole=area==0
 isolate=branching|pole
 if not isolate.any():return
 old=f[isolate].reshape(-1)
 rest=f[~isolate];other,idx=np.unique(rest,return_inverse=True)
 allids=np.r_[other,old]
 separated=np.arange(len(other),len(allids)).reshape(-1,3)
 ind=np.empty_like(f);ind[isolate]=separated;ind[~isolate]=idx.reshape(rest.shape)
 p['f']=ind
 for k in ('p','n','uv','w'):p[k]=p[k][allids]
 for k,v in p['morph'].items():p['morph'][k]=v[allids]
 # Reproject along an edge if its chart collapses edge-on. Only adjust UV perpendicular
 # to that edge within half a texel, retaining the dominant ramp on long thin triangles.
 if pole.any():
  phi=ind[pole]
  a=p['uv'][phi]*1024
  b=a.copy()
  for j in range(len(a)):
   q=a[j]
   sides=np.roll(q,-1,axis=0)-q
   scale=np.linalg.norm(sides,axis=1);i=scale.argmax()
   if scale[i]>.25:
    b[j,(i+2)%3]+=np.array([-sides[i,1],sides[i,0]])/scale[i]*.40
   else:
    b[j]=q.mean(axis=0)+np.array([[-.19,-.14],[.19,-.14],[0,.28]])
  p['uv'][phi]=b/1024
  assert np.all(uv_area(p['uv'],p['f'])>0)
