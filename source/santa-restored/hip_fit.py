"""Optional depth-aware hip dressing. Preserves positions, pivots, seam strips and upper-body rig.
Two append rotation bones need an inheritance ratio of .5 in the PMX writer.
"""
import numpy as np
def smooth(t):
 t=np.clip(t,0,1)
 return t*t*(3-2*t)
def field(p,pivot,knee,original,who):
 x,d,z=p.T
 length=pivot[2]-knee[2]
 back=smooth((d-pivot[1]+.13*length)/(.30*length))
 gate=smooth((z-436)/35)*smooth((609-z)/33)
 # Explicitly limit the front blend's peak spatial derivative for a 90-degree chair pose.
 # The original GPT front was already free of transverse panel crossings at that pose.
 w=original.copy()
 if who!='GPT':
  t=z-pivot[2]+.03*length
  r=78.
  a=2*r-81.
  center=np.clip(.5-abs(t)/(2*r),0,.5)
  outside=np.maximum(81-abs(t),0)**2/(4*(81-a)*r)
  target=.5+np.sign(t)*(np.where(abs(t)<a,center,outside)-.5)
  f=smooth((z-430)/30)*smooth((609-z)/24)
  w+=(target-w)*f*(1-back)
 # Partial rotational correction over the rear joint avoids the pinching of a 50:50 LBS mix.
 # End before the left/right blend. The two helpers therefore never consume competing slots.
 # A smaller front correction preserves the contact groove while limiting area compression.
 front=1.45 if who=='GPT' else 1.90
 h=w*(1-w)*(3.3*back+front*(1-back))*gate*smooth((abs(x)-22)/11)
 h=np.minimum(1.96*np.minimum(w,1-w),h)
 return w-.5*h,h
def apply(parts,who):
 from skeleton import B,APPEND
 for side in '左右':
  key=side+'股補助';src=side+'足'
  assert key not in B
  B[key]=('下半身',B[src][1].copy())
  APPEND[key]=src
 names=list(B)
 l,r,pel=[names.index(n) for n in ('左足','右足','下半身')]
 for part in parts:
  W=part['w']=np.pad(part['w'],((0,0),(0,2)))
  if part['name'] not in ('Santa.Form','Santa.Thigh','BarLowerPanel:Base','BarLowerPanel:Skin'):continue
  points=part['p']
  old=W[:,l]+W[:,r]
  use=(points[:,2]>430)&(points[:,2]<609)&(W[:,pel]+old>.9999999)
  if not use.any():continue
  p=points[use]
  wl,extra=field(p,B['左足'][1],B['左ひざ'][1],old[use],who)
  ch=smooth(.5+p[:,0]/44)
  if who=='GPT':
   ch=np.divide(W[use,l],old[use],out=ch,where=old[use]>1e-8)
   # In the wider asymmetric GPT seam the helper only replaces its own leg.
   # The dominant leg changes where helper amplitude and its derivatives vanish.
   choose=(ch>.5).astype(float)
   w=old[use]
   extra=np.minimum(extra,1.96*w*np.maximum(ch,1.-ch))
   wl=w-.5*extra
   ch=np.divide(w*ch-.5*extra*choose,wl,out=ch,where=wl>1e-8)
  else: choose=ch
  W[use,l]=wl*ch;W[use,r]=wl*(1-ch);W[use,pel]=1-wl-extra
  W[use,-2]=extra*choose;W[use,-1]=extra*(1-choose)
  assert (W>1.e-7).sum(1).max()<=4
  W[W<1.e-8]=0
  W/=W.sum(1,keepdims=True)
