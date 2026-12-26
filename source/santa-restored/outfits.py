"""Preserve the legacy mesh switch and supply the velocity morph on its own isolated UV island."""
import numpy as np
from scipy.spatial import cKDTree
def apply(part,who,top,texid):
 x,y,z=part['p'].T
 f=part['f']
 if top:
  # Keep the velocity correction local to the front, and fixed at every stitched edge.
  # Main movement still comes from the two rigid bodies, with the same weights on the cover.
  a,h={'GPT':(39,713),'Gem':(35,718),'Clo':(39,715)}[who]
  p=part['p'];u,e=np.unique(np.sort(np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[0,2]]]),axis=1),axis=0,return_counts=True)
  rim=p[np.unique(u[e==1])]
  edge=np.clip(cKDTree(rim).query(p)[0]/8,0,1) if len(rim) else np.ones(len(p))
  strength=np.maximum(0,1-((np.abs(x)-a)/21)**2-((z-h)/23)**2)**3
  strength*=edge**2*(3-2*edge)*np.clip((-y-25)/20,0,1)
  # The delta at full velocity is under 4 mm at 170 cm. Motion stops when the cover is restored.
  dv=np.zeros_like(p);dv[:,1]=.84*strength;dv[:,2]=-2.02*strength
  assert strength.max()>.1 and (not len(rim) or np.max(abs(dv[np.unique(u[e==1])]))<1e-8)
  part['morph']['BarOutfitSkinMotion']=dv
 # Keep maps on the front sheets only. Never interpolate across the border of a marking
 # when the triangle spans the depth of the body. Back UVs live entirely in the blank gutter.
 front=(y[f].mean(1)<(0 if top else 11))
 uf=.5+x/(285. if top else 236.)
 vf=(.018+(770-z)/300) if top else (.565+(605-z)/348)
 if top:vf=np.where(vf<.012,.012+.00008*(z-770),vf)
 uv=np.c_[np.clip(uf,.036,.964),vf]
 alt=np.c_[.006+.019*(.5+.49*np.sin(x*.013+z*.007)),vf]
 ids,remap=np.unique(f+(~front)[:,None]*len(x),return_inverse=True)
 part['uv']=np.vstack([uv,alt])[ids]
 part['tex']=texid
 part['f']=remap.reshape(f.shape)
 back=int((ids>=len(x)).sum())
 ids%=len(x)
 for k in ('p','w','n'):part[k]=part[k][ids]
 for k in part['morph']:part['morph'][k]=part['morph'][k][ids]
 assert part['opacity']==0.
 return {'before':len(x),'after':len(ids),'back':back,'start_alpha':0.,'velocity_vertices':int((strength>1e-4).sum()) if top else 0}
