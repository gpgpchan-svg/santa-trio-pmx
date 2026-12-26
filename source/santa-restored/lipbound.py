import numpy as np
from scipy.sparse import coo_matrix,csgraph
def plane(p,w):
 q=p-np.array([-1.05,0.,841.0 if w=='Gem' else 842.14])
 x,y,z=q.T
 return ((x/14.8)**2+(z/10.55)**2+1.e-7)**.5-1.
def loops(p,f,w):
 phi=plane(p,w);sf=f[(phi[f].min(1)<0)&(phi[f].max(1)>0)]
 k=[]
 for tri in sf:
  ps=[]
  for i,j in zip(tri,np.roll(tri,-1)):
   if phi[i]*phi[j]<0:ps.append(tuple(sorted([int(i),int(j)])))
  k.append(ps)
 pairs=list({tuple(s) for row in k for s in row});ix={q:i for i,q in enumerate(pairs)}
 ab=np.array([[ix[a],ix[b]] for a,b in k])
 n,g=csgraph.connected_components(coo_matrix((np.ones(len(k)),ab.T),shape=(len(ix),len(ix))),directed=False)
 i,j=np.array(pairs).T;t=phi[i]/(phi[i]-phi[j])
 y=p[i]+(p[j]-p[i])*t[:,None]
 return [(y[g==k],np.array(pairs)[g==k]) for k in range(n)]
if __name__=='__main__':
 from audit_final import *
 from classify import split
 from regions import large
 from side_fix import extend
 for w in ['GPT','Gem','Clo']:
  h=np.load(root/w/'assembly/head.npz');p,raw,f,g=[h[k] for k in ('vert','raw','f','g')]
  if w!='GPT':p,f,g,raw,_,_,_=headcut(h,w=='Gem')
  z=large(raw,f,g,w,936,63,13 if w=='Gem' else 23,805)
  ss=extend(raw,f,z,g[f[:,0]]=={'Gem':0,'Clo':1,'GPT':2}[w])
  for q,e in loops(p,f[ss],w):
   if q[:,1].min()>10:continue
   print(w,len(q),q.min(0).round(2),q.max(0).round(2),'y',q[:,1].mean().round(2))
