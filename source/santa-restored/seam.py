"""Independent PMX lip checks in millimetres, including additive blends used for speech."""
import numpy as np
from scipy.spatial import cKDTree
from mouths import data

def verify(folder,patch):
 p,f,m,d=data(next(folder.glob('*.pmx')))
 rows={}
 for outer,inner,n in [('Santa.Skin.Native','Santa.Lips',patch['original_boundary_vertices']),('Santa.Lips','Santa.CheeksInner',patch['curve_samples'])]:
  a=m[outer];b=m[inner]
  # A closed mouth has coincident upper and lower lip points. Pair them on
  # the opened vowel, then check the same bijection through every pose.
  opened=p.copy()
  opened[d['あ']['ix']]+=d['あ']['delta']
  delta,ii=cKDTree(opened[a]).query(opened[b])
  k=delta<.0000125
  assert k.sum()==n,(outer,int(k.sum()),n,sorted(delta)[n-1])
  a,b=a[ii[k]],b[k]
  assert len(np.unique(a))==n
  results={}
  poses={'rest':{},**{k:{k:1.} for k in [*'あいうえお','にこり','笑い','まばたき']},'happy':{'にこり':.65,'笑い':.32,'眉上':.12}}
  for k in 'あいうえお':poses[k+'+smile']={k:1.,**poses['happy']}
  for name,blend in poses.items():
   v=p.copy()
   for key,value in blend.items():v[d[key]['ix']]+=d[key]['delta']*value
   e=np.linalg.norm(v[a]-v[b],axis=1)*80.
   results[name]=float(e.max())
  rows[outer+' -> '+inner]={'pairs':n,'max_mm':results}
  assert max(results.values())<.001,rows
 return rows
