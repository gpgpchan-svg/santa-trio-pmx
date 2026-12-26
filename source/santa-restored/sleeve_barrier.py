import numpy as np
from scipy.spatial import cKDTree
from scipy.optimize import minimize
from scipy.spatial.transform import Rotation
def intersections(p,f,adj):
 tri=p[f];lo=tri.min(1);hi=tri.max(1);c=(lo+hi)/2;R=np.linalg.norm(hi-lo,axis=1)*.5
 # Bin by face radius to avoid a single large triangle setting every search radius.
 L=[];K=[]
 for a in [-1,2,4,8,16,32,64,128]:
  ix=np.flatnonzero((R>a)&(R<=(2 if a==-1 else 2*a)))
  if not len(ix):continue
  hits=cKDTree(c[ix]).query_ball_point(c,R+R[ix].max())
  l=np.repeat(np.arange(len(f)),[len(v) for v in hits]);k=ix[np.concatenate(hits).astype(int)]
  keep=(l<k)&(hi[l]>=lo[k]).all(1)&(lo[l]<=hi[k]).all(1)
  L.extend(l[keep]);K.extend(k[keep])
 l,k=np.asarray(L,int),np.asarray(K,int)
 keep=~(adj[l,:,None]==adj[k,None,:]).any((1,2));l=l[keep];k=k[keep]
 def hit(A,D):
  a,b,c=D.transpose(1,0,2);e=b-a;h=c-a;normal=np.cross(e,h)
  t=A-a[:,None];v=(t*normal[:,None]).sum(2);v2=np.roll(v,-1,axis=1)
  pt=t+(np.roll(t,-1,axis=1)-t)*(v/(v-v2+1e-24))[:,:,None]
  q=(normal*normal).sum(1)[:,None]
  x=(np.cross(pt,h[:,None])*normal[:,None]).sum(2)
  y=(np.cross(e[:,None],pt)*normal[:,None]).sum(2)
  return ((v*v2<0)&(x>q*1e-6)&(y>q*1e-6)&(x+y<q*.999999)).any(1)
 ix=hit(tri[l],tri[k])|hit(tri[k],tri[l])
 return set(zip(l[ix].tolist(),k[ix].tolist()))
def sat(x):
 # Signed separation on triangle normals and all cross-edge axes.
 a,b=x[:,:3],x[:,3:];A=np.roll(a,-1,axis=1)-a;D=np.roll(b,-1,axis=1)-b
 axes=np.concatenate([np.cross(A[:,0],A[:,1])[:,None],np.cross(D[:,0],D[:,1])[:,None],np.cross(A[:,:,None,:],D[:,None,:,:]).reshape(-1,9,3)],axis=1)
 norm=np.linalg.norm(axes,axis=2,keepdims=True)
 axes/=np.maximum(1.e-10,norm)
 q=axes@x.transpose(0,2,1);r,t=q[:,:,:3],q[:,:,3:]
 sep=np.c_[r.min(2)-t.max(2),t.min(2)-r.max(2)]
 return sep
def refine(p,F,target,root,active,sign,r,labels):
 # Correct only previously separate same-group faces that have intersected
 # following deformation. All coordinates remain immutable.
 x,y,z=p.T;region=(sign*x>46)&(sign*x<158)&(y>672)&(y<815)&(z>-23)
 keep=region[F].all(axis=1)
 ids,T=np.unique(F[keep],return_inverse=True);T=T.reshape(-1,3)
 P=p[ids];L=labels[keep];X=P-root
 orig=target[ids].copy();q=orig.copy()
 rest=intersections(P,T,T)
 samples=[]
 for pitch,yaw,roll in [(0,0,-.281),(0,0,-.562),(.42,.12,-.8),(.68,.12,-.8)]:
  R=Rotation.from_euler('YXZ',[yaw*sign,pitch,roll*sign])
  M=Rotation.from_rotvec(R.as_rotvec()*r).apply(X)-X
  samples.append(np.stack([M/r,(R.apply(X)-X-M)/(1-r)]))
 motion=np.stack(samples)
 def skin(V,t):
  return np.minimum(t,r)[...,None]*V[...,0,:]+np.maximum(0,t-r)[...,None]*V[...,1,:]
 cases=set()
 for epoch in range(3):
  n=0
  for m,v in enumerate(motion):
   Q=P+skin(v.transpose(1,0,2),q)
   fresh=[(m,i,j) for i,j in intersections(Q,T,T)-rest if L[i]==L[j]]
   n+=len(fresh);cases.update(fresh)
  print('collisions',sign,epoch,n,flush=True)
  if not n:break
  m,a,b=np.array(sorted(cases)).T;J=np.c_[T[a],T[b]]
  ref=sat(P[J]);valid=ref>=-1.e-7
  valid[~valid.any(1)]=True
  margin=np.clip(.35*ref.max(1),.0005,.012)
  vertices,idx=np.unique(J,return_inverse=True);idx=idx.reshape(J.shape)
  v0=P[J];V=motion.transpose(0,2,1,3)[m[:,None],J]
  def cost(t):
   def sep(Q):return np.where(valid,sat(Q),-100).max(1)
   u=t[idx];Q=v0+skin(V,u);dist=sep(Q);bad=np.minimum(0.,dist-margin)
   deriv=np.where((u<=r)[...,None],V[:,:,0],V[:,:,1])
   grad=np.zeros_like(t)
   for j in range(6):
    E=Q.copy();E[:,j]+=1.e-6*deriv[:,j]
    np.add.at(grad,idx[:,j],2*bad*(sep(E)-dist)*1e6)
   delta=t-orig[vertices]
   return bad@bad+.03*(delta@delta),grad+.06*delta
  bnd=.045*active[ids[vertices]]
  bounds=list(zip(np.maximum(0,orig[vertices]-bnd),np.minimum(1,orig[vertices]+bnd)))
  q[vertices]=minimize(cost,q[vertices],jac=True,method='L-BFGS-B',bounds=bounds,options={'maxiter':38,'ftol':1.e-11}).x
 result=target.copy();result[ids]=q
 return result
