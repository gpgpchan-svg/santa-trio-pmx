"""Bake a rigid arm pose into an optional *derived* GPT bind pose in model space."""
from skeleton import B,who
import numpy as np
def apply(parts):
 assert who=='GPT'
 keys=list(B)
 before={n:v[1].copy() for n,v in B.items()}
 # Bone/hand descendants pivot around the arm, lace around the existing helper.
 for sign,side in ((1,'左'),(-1,'右')):
  a=np.deg2rad(37*sign)
  c,s=np.cos(a),np.sin(a)
  r=np.array([[c,0,-s],[0,1,0],[s,0,c]])
  def family(x):
   while x is not None:
    if x==side+'腕':return True
    x=B[x][0]
   return False
  chain=[n for n in keys if family(n)]
  for name in chain:
   B[name]=(B[name][0],(before[name]-before[side+'腕'])@r+before[side+'腕'])
  for anchor,names in [(side+'腕',chain),(side+'襟補助',[side+'襟補助'])]:
   center=before[anchor]
   cols=[keys.index(n) for n in names]
   for part in parts:
    w=part['w'][:,cols].sum(axis=1,keepdims=True)
    if not np.any(w):continue
    p,n=part['p'],part['n']
    part['p']=p+w*((p-center)@r+center-p)
    n=n+w*(n@r-n)
    part['n']=n/np.maximum(1e-16,np.linalg.norm(n,axis=1,keepdims=True))
    for k,d in part['morph'].items():part['morph'][k]=d+w*(d@r-d)
 for label,(pa,pt) in B.items():
  if pa is None:continue
  assert abs(np.linalg.norm(pt-B[pa][1])-np.linalg.norm(before[label]-before[pa]))<1.e-8,label
