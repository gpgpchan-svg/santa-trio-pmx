def extend(p,f,before,base):
 """Propagate skin and hair labels along the shell, never across thin air to ears and side locks."""
 import numpy as np,scipy.sparse as sp
 x,y,z=p[f].mean(1).T
 region=base&(y<55)&(z>790)&(z<932)
 q=f[region]
 ids=np.unique(q)
 s,t=q.ravel(),np.roll(q,1,axis=1).ravel()
 length=np.linalg.norm(p[s]-p[t],axis=1)
 graph=sp.coo_matrix((length,(s,t)),shape=(len(p),len(p))).tocsr()
 graph=graph.maximum(graph.T)
 def dist(inside):
  return sp.csgraph.dijkstra(graph,indices=np.unique(f[inside]),directed=False,min_only=True,limit=42)[f].mean(1)
 front=dist(before==0);hair=dist(before>0)
 return (before==0)|(region&(before<0)&(front<hair)&(front<28.)&(y<43)&(z>820))
