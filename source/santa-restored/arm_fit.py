"""Sleeve-only elbow distribution. Call immediately after shoulder.apply(parts).
Uses the existing PMX rotation inheritance table and its exact original elbow pivot.
All hand, finger, wrist and elbow transforms, geometry and material assignments stay put.
"""
import numpy as np

def apply(parts):
 from skeleton import B,APPEND,who,weights_limit
 from shoulder import ratio
 before=len(B)
 for side in '左右':
  elbow=side+'ひじ'
  parent,origin=B[elbow]
  for k in (1,2,3):
   name=side+'袖曲'+str(k)
   assert name not in B
   B[name]=(parent,origin.copy())
   APPEND[name]=elbow
   ratio[name]=k*.25
 index=list(B).index
 for part in parts:
  W=part['w']=np.pad(part['w'],((0,0),(0,len(B)-before)))
  if part['name']=='Santa.GlovesTrim' and who=='Clo':
   # This cuff is a loose, separate island. Both other cuffs follow the forearm.
   for side in '左右':
    wrist=index(side+'手首');elbow=index(side+'ひじ')
    W[:,elbow]+=W[:,wrist];W[:,wrist]=0.
  if part['name']!='Santa.Sleeves':continue
  for side in '左右':
   arm=side+'腕';elbow=side+'ひじ';forearm=index(elbow)
   axis=B[side+'手首'][1]-B[arm][1];axis/=np.linalg.norm(axis)
   axial=(part['p']-B[elbow][1])@axis
   half={'GPT':66.,'Gem':67.,'Clo':57.}[who]
   # Keep the pre-existing twist distribution in the rigid upper-arm fraction.
   upper=[index(arm+t) for t in ('','捩1','捩2','捩3','捩')]
   total=W[:,upper].sum(1)+W[:,forearm]
   take=(total>.85)&(abs(axial)<half)
   fraction=np.clip(.5+.5*axial[take]/half,0.,1.)
   U=W[take].copy()
   prev=U[:,upper].sum(1)
   weights=U[:,upper]/np.maximum(prev[:,None],1.e-9)
   weights[prev<1.e-9,-1]=1.
   U[:,upper]=weights*(total[take]*np.maximum(1.-fraction*4.,0.))[:,None]
   for k,i in enumerate([index(side+'袖曲'+str(j)) for j in (1,2,3)]+[forearm],1):
    U[:,i]=total[take]*np.maximum(0.,1.-np.abs(4.*fraction-k))
   W[take]=weights_limit(U)
  assert np.abs(W.sum(1)-1.).max()<1.e-6 and (W>1.e-7).sum(1).max()<=4
