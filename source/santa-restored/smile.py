"""PMX shapes for the names resolved by ConversationPresentation. No offsets at weight zero."""
import numpy as np
from classify import params,curves
def smooth(a):
 t=np.clip(a,0.,1.)
 return t*t*(3-2*t)
def lip_delta(p,z0):
 x,y,z=p.T;u=x+1.05;a=np.abs(u)
 # Same displacement from the face to the inset, also when additive vowels move the jaw.
 weight=smooth((19.-a)/9.)*smooth((13.-np.abs(z-z0))/9.)*smooth((-y-10.)/8.)
 d=np.minimum(1.13,a*a/80.)
 lift=(3.12*d-.21)*weight
 return np.c_[.19*u*weight,.32*d*weight,lift]
def express(w,p,g,m,upper,lower,skin,brows,support,ball):
 x,y,z=p.T;a=abs(x+1.05)
 hi,lo,rim=curves(w,a)
 cfg=params(w);center=cfg['iris'][0]
 end={'GPT':33.3,'Gem':33.,'Clo':35.1}[w]
 gap=np.maximum(hi-lo,0.)
 gate=smooth((a-cfg['a'][0]+1.15)/6.)*smooth((end+1.8-a)/7.)
 crown=np.exp(-((a-center)/7.3)**2)
 rise=gap*(.49+.29*crown)*gate
 q=np.zeros_like(p)
 strip=(skin|lower)&~upper&~support&~ball&~brows&(z<lo+np.maximum(1.55,gap*.49))&(z>lo-15)
 soft=smooth((z-lo+15)/12)
 q[strip,2]=(rise*soft)[strip]
 q[strip,1]=(-.21*rise*soft)[strip]
 # A small outward sweep of each cheek follows the raised rim.
 cheek=skin&~brows&~ball&(z<lo-1.4)&(z>lo-23.)&(a>8.)&(a<42.)
 cheek_amt=np.exp(-((a-25)/10)**2-((z-lo+10)/7)**2)
 q[cheek,1]-=.6*cheek_amt[cheek]
 q[cheek,2]+=.8*cheek_amt[cheek]
 loose=lower&(g!=0) if w=='Gem' else lower
 for label in np.unique(g[loose]):
  mask=loose&(g==label)
  anchor=np.argmax(np.where(mask,z-lo,-np.inf))
  q[mask,2]=rise[anchor]
  q[mask,1]=-.21*rise[anchor]
 # Normal expressions occupy 0.16 to 0.48 of this shape. Keep an opening at the limit.
 wing=smooth((a-20.)/15)
 dz=-1.8*wing+.28*crown
 q[upper,2]=dz[upper]
 q[upper,1]=(-.4*gate)[upper]
 q[support,2]=(dz*smooth((893-z)/np.maximum(4.,893-rim-2.7)))[support]
 m['笑い']=q
 m['眉上']=np.c_[a*0.,a*0.,brows*(1.9+1.55*crown)]
 m['にこり']=lip_delta(p,841. if w=='Gem' else 842.14)
