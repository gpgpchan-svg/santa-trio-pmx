"""Cut the original hat triangles at two garment borders. Existing points and faces' supporting planes are fixed."""
import numpy as np
from borders import cut
def edge(p,gem):
 x,y,z=p.T
 if gem:
  crown=966.5-.291*np.maximum(y-8,0)-.0027*(x+1)**2-.075*x
  # Do not whiten the dangling end with the pompom.
  return np.maximum(z-crown,x-51.0+.30*(929-z))
 crown=967.0-.263*np.maximum(y-4,0)-.002*(x+1)**2-.052*x
 return z-crown
def area(p,f):
 a,b,c=p[f].transpose(1,0,2)
 return np.sum(np.linalg.norm(np.cross(a-b,a-c),axis=1))*.5
def headcut(h,gem):
 before=h['vert'];n=len(before);p=before;g=h['g'];f=h['f']
 target=17 if gem else 1
 for offset in ([0.] if gem else [16.,0.]):
  p,f,g=cut(p,f,g,edge(p,gem)+offset,g[f[:,0]]==target)
 assert np.array_equal(p[:n],before)
 assert p[n:,2].min()>895 and (g[n:]==target).all()
 assert abs(area(p,f)-area(before,h['f']))<.00001
 raw=np.vstack((h['raw'],p[n:]))
 free=np.r_[h['free'],np.zeros(len(p)-n,dtype=bool)]
 phi=edge(p,gem)[f].mean(axis=1)
 hat=g[f[:,0]]==target
 if not gem:hat&=phi>=-16.-1e-6
 return p,f,g,raw,free,hat,phi
