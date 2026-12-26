"""Optional chair pose weighting. Preserve all geometry/UVs. Two PMX rotation grants require ratio .5."""
import numpy as np
def smooth(x):
 a=x.clip(0.,1.)
 return a*a*(3.-2.*a)
def factors(p,knee,thigh,front=.294,back=.311,peak=.875,roll=.060):
 # Body coordinates use z-up and +y back. Scaling by vertical thigh length allows both rigs.
 L=thigh[2]-knee[2]
 depth=(p[:,1]-knee[1])/L
 z=(p[:,2]-knee[2])/L
 r=front+(back-front)*smooth(.5+depth/.2)
 inside=r-roll;outside=r+roll
 d=abs(z)
 tail=(outside-d).clip(min=0)**2/(8.*r*roll)
 w=.5-np.sign(z)*np.where(d<inside,d/(2*r),.5-tail)
 # Two contiguous arcs. Round the handoff at the middle using a quadratic cap.
 x=abs(2.*w-1.)
 h=np.where(x<2*(1.-peak),peak-x*x/(4*(1.-peak)),1.-x)
 gate=smooth((.426-d)/.045)
 return np.stack([1.-w-.5*h,w-.5*h,h],axis=1),gate
def apply(parts):
 from skeleton import B,APPEND
 for side in '左右':
  name=side+'膝補助';src=side+'ひざ'
  assert name not in B
  B[name]=(side+'足',B[src][1].copy())
  APPEND[name]=src
 keys=list(B)
 for part in parts:
  W=part['w']=np.pad(part['w'],((0,0),(0,2)))
  if part['name']!='Santa.Stockings':continue
  p=part['p']
  for sign,s in [(1,'左'),(-1,'右')]:
   ids=[keys.index(s+k) for k in ('足','ひざ','膝補助')]
   v,gate=factors(p,B[s+'ひざ'][1],B[s+'足'][1])
   i=np.flatnonzero((gate>0)&(p[:,0]*sign>0))
   W[i]*=1.-gate[i,None]
   W[np.ix_(i,ids)]+=gate[i,None]*v[i]
  W[W<1.e-7]=0.
  W/=W.sum(1,keepdims=True)
  assert (W>0).sum(1).max()<=4
