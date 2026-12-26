"""Distribute shoulder rotation using the measured sitting, lowering and reaching angles. No position edits."""
import numpy as np
from scipy.spatial.transform import Rotation
from scipy.optimize import minimize
def solve(p,f,arm,root,active,sign,ratio,isclo,angles):
 # Calibration in native PMX coordinates. Optimise a single arm response per
 # welded rest vertex. Penalise edge distortion, area loss and large changes.
 x,y,z=p.T;side=sign*x
 smooth=lambda a: np.clip(a,0.,1.)**2*(3-2*np.clip(a,0.,1.))
 region=smooth((side-49)/25)*smooth((149-side)/30)*smooth((y-674)/40)*smooth((809-y)/19)*smooth((z+20)/24)
 ids=np.flatnonzero((region>.001)&active)
 if not len(ids):return arm
 m=region[ids];t0=arm[ids].copy()
 mask=np.zeros(len(p),bool);mask[ids]=True
 T=f[mask[f].any(1)]
 used,T=np.unique(T,return_inverse=True);T=T.reshape(-1,3)
 ix=np.searchsorted(used,ids)
 a,b,c=T.T
 e,f2=np.unique(np.sort(np.stack((T,np.roll(T,-1,axis=1)),2).reshape(-1,2),1),axis=0).T
 P=p[used];X=P-root
 # Include neighboring but disconnected surfaces for layered fur.
 if sign in (-1,1) and isclo:
  from scipy.spatial import cKDTree
  xx=cKDTree(P).query_pairs(5,output_type='ndarray')
  xx=xx[np.abs(arm[used][xx[:,0]]-arm[used][xx[:,1]])<.14]
  e=np.r_[e,xx[:,0]];f2=np.r_[f2,xx[:,1]]
 D=np.linalg.norm(P[e]-P[f2],axis=1)
 N=np.cross(P[b]-P[a],P[c]-P[a])
 A=np.linalg.norm(N,axis=1)
 aw=np.clip(A/5,.2,1.75)
 def param(t):return np.where(t<=ratio,t/ratio,(t-ratio)/(1-ratio))
 data=[]
 for ang,wt in angles:
  R=Rotation.from_euler('YXZ',[ang[1]*sign,ang[0],ang[2]*sign])
  h=Rotation.from_rotvec(R.as_rotvec()*ratio)
  mid=h.apply(X);end=R.apply(X)
  data.append((mid-X,end-mid,wt))
 def cost(u):
  t=arm[used].copy();t[ix]=u;pr=param(t)[:,None]
  v=u-t0
  # Spatially tapered regularisation confines changes to the shoulder.
  k=.95/np.maximum(m,.02)**2
  loss=np.dot(k,v*v);du=2*k*v
  for first,second,wt in data:
   vec=np.where((t<=ratio)[:,None],first,second)
   q=P+pr*vec+first*(t>ratio)[:,None]
   d=q[e]-q[f2];L=np.maximum(np.linalg.norm(d,axis=1),1.e-6)
   err=(L-D)/np.maximum(1.7,D)
   E=d*(err/(L*np.maximum(1.7,D)))[:,None]
   U=q[b]-q[a];V=q[c]-q[a];normal=np.cross(U,V)
   B=np.maximum(np.linalg.norm(normal,axis=1),1.e-6)
   dif=(B-A)/np.maximum(.35,A)
   fac=.45
   loss+=wt*(np.dot(err,err)+fac*np.dot(aw,dif*dif))
   g=normal*(dif*aw*fac/(B*np.maximum(.35,A)))[:,None]
   hb=np.cross(V,g);hc=np.cross(g,U)
   indices=np.r_[e,f2,a,b,c];grad=np.vstack((E,-E,-hb-hc,hb,hc))
   dx=np.stack([np.bincount(indices,weights=g1,minlength=len(P)) for g1 in grad.T],1)
   du+=2*wt*(dx[ix]*vec[ix]).sum(1)/np.where(u<=ratio,ratio,1-ratio)
  return loss,du
 res=minimize(cost,t0,jac=True,bounds=list(zip(np.maximum(0,t0-.35*m),np.minimum(1,t0+.35*m))),method='L-BFGS-B',options={'maxiter':120,'ftol':1.e-10})
 result=arm.copy();result[ids]=res.x
 print('fit',len(ids),res.nit,round(np.max(abs(result-arm)),3))
 return result
NAMES=['Santa.Form','Santa.Fixed.Yoke','Santa.Fixed.Collar','Santa.Sleeves','Santa.Fixed.Bodice','BarLapPillowCover:Velvet_Bodice','BarLapPillowCover:Velvet_Collar','BarLapPillowCover:Skin:Neckline','BarLapPillowSkin']
def apply(parts):
 from skeleton import B,weights_limit,who
 from shoulder import ratio
 group=[d for d in parts if d['name'] in NAMES]
 pts=np.vstack([d['p'][:,[0,2,1]] for d in group]);W=np.vstack([d['w'] for d in group]);off=np.cumsum([0]+[len(d['w']) for d in group])
 p,idx,rev=np.unique(pts.round(4),axis=0,return_index=True,return_inverse=True);rev=rev.ravel()
 T=rev[np.vstack([d['f']+o for d,o in zip(group,off) if d['name']!='BarLapPillowSkin'])]
 seen=np.bincount(T.ravel(),minlength=len(p))>0
 for s,sign in [('左',1),('右',-1)]:
  ix=list(B).index;arm=ix(s+'腕');helper=ix(s+'襟補助');other=ix('上半身2');sh=ix(s+'肩')
  r=ratio[s+'襟補助']
  total=W[:,[arm,helper,other,sh]].sum(1)
  unit=np.maximum(1e-10,total)
  t=(W[:,arm]+r*W[:,helper])/unit
  v=np.clip(t[idx],0,1)
  root=B[s+'腕'][1][[0,2,1]]
  if who=='GPT':continue
  target=solve(p,T,v,root,(total[idx]>.995)&seen,sign,r,who=='Clo',[((0,0,-.55),1.),((.42,.12,-.8),1.),((.68,.12,-.8),.8),((0,0,.53),.36)])
  if who=='Clo':
   from sleeve_barrier import refine
   labels=np.concatenate([np.full(len(d['f']), 'fur' if 'Collar' in d['name'] else 'body' if 'Bodice' in d['name'] else d['name']) for d in group if d['name']!='BarLapPillowSkin'])
   target=refine(p,T,target,root,(total[idx]>.995)&seen,sign,r,labels)
  mask=(abs(target[rev]-t)>1e-8)&(total>.995)&(abs(target[rev]-v[rev])>1.e-8)
  u=target[rev[mask]]
  skin=W[mask,other]+W[mask,sh]
  base=np.where(skin>1.e-7,W[mask,sh]/np.maximum(skin,1e-9),1.)
  W[mask,arm]=np.maximum(0,(u-r)/(1-r))*total[mask]
  W[mask,helper]=np.minimum(u/r,(1-u)/(1-r))*total[mask]
  W[mask,other]=(1-base)*np.maximum(0,1-u/r)*total[mask]
  W[mask,sh]=base*np.maximum(0,1-u/r)*total[mask]
 for part,i,j in zip(group,off,off[1:]):part['w']=weights_limit(W[i:j]*.61+part['w']*.39 if who=='Clo' else W[i:j])
