"""Raise the lower lid, share the blink travel, and keep the detached lower lashes attached."""
import numpy as np
from classify import params,curves
def assist(w,p,g,a,upper,lower,skin,support,ball,blink):
 cfg=params(w);a0=cfg['a'][0]
 hi,lo,rim=curves(w,a)
 def smooth(x):
  q=np.clip(x,0.,1.)
  return q*q*(3-2*q)
 z=p[:,2]
 end={'GPT':33.3,'Gem':33.,'Clo':35.1}[w]
 D=np.maximum(0,hi-lo)
 center=cfg['iris'][0]
 amt={'GPT':.255,'Gem':.25,'Clo':.255}[w]
 gate=smooth((a-a0+.3)/5.7)*smooth((end+.7-a)/5.3)
 lift=amt*D*gate*(1-.12*np.minimum(1,((a-center)/11)**2))
 low=(lower|skin)&~upper&~support&~ball&(z<lo+np.maximum(1.55,D*.49))&(z>lo-12)
 soft=smooth((z-lo+12)/10)
 blink[low,2]=(lift*soft)[low]
 blink[low,1]=(-.25*lift*soft)[low]
 # Anchoring by the nearest root keeps isolated lower lashes at their original angle.
 loose=lower&(g!=0) if w=='Gem' else lower
 for label in np.unique(g[loose]):
  mask=loose&(g==label)
  anchor=np.argmax(np.where(mask,z-lo,-np.inf))
  blink[mask,2]=lift[anchor]
  blink[mask,1]=-.25*lift[anchor]
 # Equal shift of both contact lines relative to the old seam. Do not push the brow.
 delta=lift-.11*D*gate
 blink[upper,2]+=delta[upper]
 fall=smooth((893.-z)/np.maximum(4.,893-rim-2.7))
 blink[support,2]+=(delta*fall)[support]
 # The blue iris disk is in front of a fixed white patch. Retraction into it cuts out the pupil.
 if w=='Gem':blink[ball,1]=.13
 # Bring down the temporal wing only during a blink. Keep the piece attached at the hinge.
 if w!='Clo':
  hinge=smooth((a-25.75)/9.2)
  drop=(3.30 if w=='GPT' else 2.45)*hinge
  blink[upper,2]-=drop[upper]
  blink[upper,1]-=.30*hinge[upper]
  blink[support,2]-=(drop*fall*.72)[support]
 return blink

def tilt(w,p,a,upper,blink):
 """Bend only the free distal zone, about an X axis following the lid's original curve."""
 hi,lo,rim=curves(w,a)
 depth={
 'GPT':[22.7,22.1,21.8,20.3,18.4,16.2,13.4,11.0],
 'Gem':[23.2,23.1,22.25,20.1,17.95,15.8,13.8,11.],
 'Clo':[21.2,20.9,20.35,19.4,18.2,16.8,14.4,11.2]}[w]
 def ease(t):
  k=np.clip(t,0.,1.)
  return k*k*(3-2*k)
 # The endpoints are rest and closed. PMX interpolates those endpoints in 3D.
 deflection={'GPT':103.,'Gem':101.,'Clo':93.}[w]
 pivot_y=-np.interp(a,[17,21,25,29,32,35,39,43],depth)
 root_h={'GPT':1.87,'Gem':2.12,'Clo':2.68}[w]
 y=p[:,1]-pivot_y-.16
 z=p[:,2]-hi-root_h
 ang=np.deg2rad(deflection)
 weight=ease((a-16.)/5.)*ease((z+.36)/1.19)*ease((1.20-y)/1.80)*ease((41.-a)/4.)
 # Rotate out in front of the cheek, then ventrally. Never pull a tip into the eyelid.
 dy=np.minimum(0.,np.cos(ang)*y-np.sin(ang)*z-y)
 dz=np.minimum(0.,np.sin(ang)*np.maximum(y,-1.25)+np.cos(ang)*z-z)
 extra=ease((a-32.)/11.)
 blink[upper,1]+=(dy*weight-.40*extra-1.32*ease((a-21)/10.))[upper]
 blink[upper,2]+=(dz*weight-{'GPT':3.82,'Gem':2.45,'Clo':2.4}[w]*extra)[upper]

 # Blend the free temporal end over the corner. Keep the root silhouette continuous.
 edge=ease((a-29.)/7.0)
 target={'GPT':873.7,'Gem':869.1,'Clo':873.65}[w]+.052*(a-34.)-.12*np.maximum(0.,a-37.)
 band=target+.52*(p[:,2]-hi-1.3)+.79*dz*weight
 blink[upper,2]=((1-edge)*blink[:,2]+edge*(band-p[:,2]))[upper]
 return blink
