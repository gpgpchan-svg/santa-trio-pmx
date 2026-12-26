"""Make UV islands for the actual fringe, keeping vertices and faces unchanged.
No projection from the eyes onto the locks. The vertex field uses horizontal
sections of connected locks, a multisample sky visibility term and strand direction."""
import sys,os
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here/'localdeps'))
import numpy as np
from scipy.ndimage import distance_transform_edt
from survey import raster
from regions import large
def flow(p,ff):
 import scipy.sparse as sp
 q,ix=np.unique(ff.ravel(),return_inverse=True)
 f=ix.reshape(-1,3)
 v=p[q];x,y,z=v.T
 # Graph of vertices of the same lock, with no spatial shortcut to the lock behind.
 s,t=f.ravel(),np.roll(f,1,axis=1).ravel()
 graph=sp.coo_matrix((np.ones(len(s)),(s,t)),shape=(len(q),len(q))).tocsr()
 graph=graph.maximum(graph.T)
 geo=graph.copy();r,c=geo.nonzero();geo.data[:]=np.linalg.norm(v[r]-v[c],axis=1)
 D=sp.csgraph.dijkstra(geo,directed=False,limit=41)
 A=np.exp(-(D/13)**2-((z[:,None]-z)/5.8)**2)
 # Coordinate of the strand axis, relaxed over the length, bounded to the lock.
 h=(A@x)/A.sum(1)
 center=x-h
 az=np.arctan2(x+1.05,36-y)
 coord=.49*center+az*24+.15*x
 # With a lightly blurred normal response the specular band follows the volume.
 n=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])
 n/=np.maximum(1e-7,np.linalg.norm(n,axis=1))[:,None]
 N=np.zeros_like(v)
 for i in range(3):np.add.at(N,f[:,i],n)
 N/=np.maximum(1e-7,np.linalg.norm(N,axis=1))[:,None]
 G=sp.diags(1/(graph.sum(1).A1+1e-4))@graph
 for i in range(2):
  N=.55*N+.45*(G@N)
  N/=np.maximum(1e-7,np.linalg.norm(N,axis=1))[:,None]
 E=np.abs(N[:,0]*np.sin(az)-N[:,1]*np.cos(az))
 # Self-shadow under each forward lock from multiple local depth buffers.
 ao=np.zeros(len(v));vis=np.zeros_like(ao);count=0
 for a in [-58,-39,-16,0,16,39,58]:
  for pitch in (-18,9,34):
   ang=np.radians(a);theta=np.radians(pitch)
   dv=v-[0,0,891];xx,yy,zz=dv.T
   X=xx*np.cos(ang)+yy*np.sin(ang);Y=-xx*np.sin(ang)+yy*np.cos(ang)
   Z=zz*np.cos(theta)+Y*np.sin(theta);Y=Y*np.cos(theta)-zz*np.sin(theta)
   proj=np.c_[X,Y,Z];i,d,_=raster(proj,f,left=-92,top=104,w=184,h=216,scale=4)
   dep=Y-d[np.clip(np.rint((104-Z)*4).astype(int),0,d.shape[0]-1),np.clip(np.rint((X+92)*4).astype(int),0,d.shape[1]-1)]
   ao+=np.clip((dep-.38)/1.65,0,1);count+=1
 A=ao/count
 for k in range(2):A=.5*A+.5*(G@A)
 O=np.zeros((len(p),3));O[q]=np.c_[coord,E,A]
 return O
def unwrap(p,f,m,name,painted):
 import xatlas
 ids,idx=np.unique(f[m],return_inverse=True);local=idx.reshape(-1,3)
 a=xatlas.Atlas();a.add_mesh(p[ids].astype('f4'),local.astype('u4'))
 opt=xatlas.PackOptions();opt.padding=6;opt.resolution=1024;opt.bilinear=True
 chart=xatlas.ChartOptions();chart.max_iterations=2
 a.generate(chart,opt)
 V,F,U=a[0];assert a.atlas_count==1
 source=ids[V];assert np.array_equal(source[F],f[m])
 U=.014+.972*U.astype(float)
 print(name,'fringe charts',a.chart_count,len(source),len(F),flush=True)
 uv=np.c_[U[:,0]*1024-.5,np.zeros(len(U)),.5-U[:,1]*1024]
 I,D,b=raster(uv,F,left=0,top=0,w=1024,h=1024,scale=1)
 mask=I>=0
 # Scene-space attributes, interpolated with the same barycentric coordinates as the PMX.
 surface=flow(p,f[m])
 fields=np.c_[p,surface,painted]
 inside=source[F[I[mask]]]
 attr=np.einsum('ijk,ij->ik',fields[inside],b[mask])
 pull=distance_transform_edt(~mask,return_indices=True,return_distances=False)
 ref=np.zeros(I.shape,np.int32);ref[mask]=np.arange(len(attr))
 buf=attr[ref[tuple(pull)]].astype('<f4')
 dest=here/'work'/name
 buf.tofile(dest/'fringe.bin')
 np.savez(dest/'chart.npz',source=source,faces=F,uv=U,mask=m)
