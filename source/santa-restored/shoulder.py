"""Clavicular pair and upper arm twist distribution, maintaining original arm reach."""
import numpy as np
from skeleton import B,APPEND,smooth,weights_limit,who
ratio={};axis={}
def apply(parts):
 old=list(B);adapt={}
 for name,(pa,pos) in B.items():
  s=name[:1]
  if s not in '左右':
   adapt[name]=(pa,pos);continue
  if name==s+'肩':
   pt=pos.copy()
   pt[0]*=.36
   adapt[s+'肩P']=(pa,pt.copy())
   adapt[name]=(s+'肩P',pt)
   continue
  if name==s+'腕':
   adapt[s+'肩C']=(s+'肩',pos.copy())
   APPEND[s+'肩C']=s+'肩P';ratio[s+'肩C']=-1.
   adapt[name]=(s+'肩C',pos)
   # Preserve the local elbow vector used by winterArms while constraining
   # the twist to the longitudinal upper-arm axis.
   vec=B[s+'ひじ'][1]-pos
   twist=s+'腕捩'
   adapt[twist]=(name,pos.copy());axis[twist]=vec/np.linalg.norm(vec)
   for i in [1,2,3]:
    k=twist+str(i)
    adapt[k]=(name,pos+vec*i*.25)
    APPEND[k]=twist;ratio[k]=i*.25
   continue
  if name==s+'ひじ':pa=s+'腕捩'
  if name==s+'襟補助':
   if who!='GPT':pos=B[s+'腕'][1].copy()
   ratio[name]=.25 if who=='GPT' else .46
   pa=s+'肩C'
  adapt[name]=(pa,pos)
 B.clear();B.update(adapt)
 names=list(B);idx=names.index
 remap=[idx(k) for k in old]
 for part in parts:
  p=part['p'];x,y,z=p.T
  Q=np.zeros((len(p),len(B)));Q[:,remap]=part['w']
  if not ((abs(x)>20)&(z>620)).any():part['w']=Q;continue
  for s,sign in [('左',1.),('右',-1.)]:
   arm=s+'腕';origin=B[arm][1];end=B[s+'ひじ'][1]
   u=x*sign;d=end-origin
   along=(p-origin)@d/(d@d)
   if part['name'] in ('Santa.Form','Santa.Fixed.Yoke','Santa.Sleeves','Santa.Fixed.Collar','Santa.Fixed.Bodice','BarLapPillowCover:Velvet_Bodice','BarLapPillowCover:Velvet_Collar','BarLapPillowCover:Skin:Neckline','BarLapPillowSkin'):
    # Transfer local upper spine weight, with a smooth cutoff before the neck and chest.
    cap=smooth((u-19)/57)*smooth((124-u)/35)*smooth((z-702)/48)*smooth((816-z)/26)*smooth((y+26)/31)
    moved=.58*cap*Q[:,idx('上半身2')]
    Q[:,idx('上半身2')]-=moved;Q[:,idx(s+'肩')]+=moved
    a=Q[:,idx(arm)].copy()
    if who!='GPT':
     # Advance the inside sleeve along the humerus, blending into its clavicle support.
     blend=smooth((u-48)/21)*smooth((147-u)/16)*smooth((z-671)/39)*smooth((y+25)/39)
     blend*=smooth((origin[2]+39-z)/45)*.85
     torso=Q[:,idx('上半身2')]+Q[:,idx(s+'肩')]
     target=smooth((u-59)/72)*smooth((y+29)/32)
     delta=(target*(a+torso)-a)*blend
     for k in ('上半身2',s+'肩'):
      Q[:,idx(k)]-=delta*Q[:,idx(k)]/np.maximum(torso,1.e-9)
     Q[:,idx(arm)]+=delta
     Q[:,idx(s+'肩')]+=np.where(torso<1.e-9,-delta,0.)
     a=Q[:,idx(arm)].copy()
    # Local rotation sharing around the armpit. Never drag the chest with the upper arm.
    if who!='GPT':
     bridge=4*a*(1-a)*smooth((u-46)/25)*smooth((y+18)/21)
     share=np.minimum(bridge*.17,np.minimum(a,Q[:,idx(s+'肩')]+Q[:,idx('上半身2')])*1.55)
     share*=smooth((z-664)/42)
     Q[:,idx(arm)]-=share*.46;Q[:,idx(s+'襟補助')]+=share
     torso=Q[:,idx('上半身2')]+Q[:,idx(s+'肩')]
     for k in ('上半身2',s+'肩'):
      Q[:,idx(k)]*=1-.54*share/np.maximum(torso,1.e-8)
    # Progressive 1/4, 1/2, 3/4 and full twist following the original arm.
    a=Q[:,idx(arm)].copy();Q[:,idx(arm)]=0.
    t=np.clip((along-.32)/.61,0.,1.)*4
    for j,k in enumerate([arm]+[arm+'捩'+l for l in ('1','2','3','')]):
     Q[:,idx(k)]+=a*np.maximum(0.,1.-abs(t-j))
  part['w']=weights_limit(Q)
