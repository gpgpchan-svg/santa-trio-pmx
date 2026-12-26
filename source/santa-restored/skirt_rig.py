"""30 sectors × 4 rows. Spacing is 9 degrees in front and 18 degrees behind. Collision units in 954ths of the nominal height."""
import json,os
from pathlib import Path
import numpy as np
from skeleton import B,J,RB,hip,sk,who,dynamic,smooth
def prepare(parts,writer):
 count=120
 sectors=count//4
 orig=list(B)
 drop=[key for key in orig if key.startswith('スカート')]
 assert len(drop)==16 and all(obj[0].startswith('スカート') for obj in RB[25:])
 for k in drop:del B[k]
 del J[12:];del RB[25:]
 leg_z=470.
 for rb in RB:
  if rb[0].endswith('大腿'):
   rb[2]=[49.*np.sign(rb[2][0]),(-2. if who=='GPT' else 11.),leg_z]
   rb[3]=40.
 from skeleton import rigid
 for sign,k in [(1,'左'),(-1,'右')]:
  for label,height,radius in [('中',417.,42.),('末',362.,41.)]:
   rigid(k+'腿支点'+label,k+'足',[49.*sign,(-3. if who=='GPT' else 10.),height],radius,4)
 # Independent angular pivots react to a thigh without amplifying root motion down the chain.
 # Neutral centres are directly below their pivots: gravity cannot open the skirt at rest.
 rows=[(632 if who=="GPT" else 626,62,42,-3,24,12,.24,.13,.10,9.3),
       (597,91,70, 6,24,11,.25,.22,.16,7.8),
       (552,124,114,10,69,14,.24,.91,.42,3.3),
       (532,128,102,14,76,24,.21,.94,.40,2.5)]
 def bone(i,j):return 'Skirt_%02d_%d'%(i,j+1)
 azimuth=np.deg2rad(np.r_[np.arange(4.5,90.,9.),np.arange(99.,270.,18.),np.arange(274.5,360.,9.)])
 assert len(azimuth)==sectors
 for i,a in enumerate(azimuth):
  for j,(z,rx,ry,y0,L,radius,mass,pitch,roll,spring) in enumerate(rows):
   pivot=[rx*np.sin(a),y0-ry*np.cos(a),z]
   # Front simulation bodies reach the whole leg from hip to just before the knee.
   col=min(i,sectors-1-i)
   if col<8 and j>0:
    pivot=[[29,36,42,48,54,60,65,71][col]*np.sign(np.sin(a)),-70.+(0 if who=='GPT' else 13.),[0,608.,611.,612.][j]]
    if col>=4 and j<=2:pivot[2]+=10
    L=[0,85,88,89][j]+(10 if col>=4 and j<=2 else 0)
    radius=[0,13,13,13][j]
    pitch=1.09;roll=.03;spring=3.
   center=pivot.copy();center[2]-=L

   dynamic(bone(i,j),hip,pivot,center,radius,1,mass,sk,[pitch,0.,roll],spring)
   # Hybrid (PMX type 2) surface pivots follow the local waistband.
   # Keep the contact centroids under the constraint in the rest pose.
   if col<8 and j>0:
    support=B[bone(i,j)][1]
    # Skin the cloth along a shared fabric hinge, keeping each rigid body's contact independent.
    gain=[1.,1.,1.,1.,.98,.87,.62,.36][col]
    plane=(-57 if who=='GPT' else -51)+[0,1,4,10,17,22,26,28][col]
    height=[606,606,605,605,606,615,620,622][col]
    support[1]=[0.,-12.,-24.,-31.][j]*(1-gain)+plane*gain
    support[2]=[0.,557.,505.,466.][j]*(1-gain)+height*gain
 assert len(RB)==29+count and len(J)==12+count
 current=list(B);writer.bn[:]=current
 keep=[i for i,n in enumerate(orig) if n not in drop]
 for p in parts:
  w=p['w']
  active=w[:,[orig.index(n) for n in drop]].sum(axis=1)
  W=np.zeros((len(w),len(B)));W[:,:len(keep)]=w[:,keep]
  if p['name'] in ('Santa.Skirt','Santa.Fur'):
   x,y,z=p['p'].T;ids=np.arange(len(x))
   t=np.interp(z[ids],[455,503,565,592,611],[2.24,1.93,1.35,1.,0.])
   center=np.interp(z[ids],[465.,505.,557.,600.],[13.,12.,6.,-3.])
   angle=np.arctan2(x[ids],(center*smooth((y[ids]+24)/40.)-y[ids])*1.26)%(2*np.pi)
   a=np.interp(angle,np.r_[azimuth[-1]-2*np.pi,azimuth,azimuth[0]+2*np.pi],np.arange(-1,sectors+1))%sectors
   i=np.floor(a).astype(int);j=np.floor(t).astype(int)
   W[ids]=0.
   base=current.index(bone(0,0))
   soft=smooth(((635.09 if who=="GPT" else 627.)-z[ids])/10.)
   W[ids,current.index(hip)]=1.-soft
   for di,wa in [(0,1-a+i),(1,a-i)]:
    for dj,wj in [(0,1-t+j),(1,t-j)]:
     W[ids,base+((i+di)%sectors)*4+np.minimum(3,j+dj)]+=soft*wa*wj
   W[W<1.e-8]=0.
   W/=W.sum(1,keepdims=True)
  assert np.max((W>1.e-7).sum(1))<=4
  p['w']=W
 data={'azimuth_deg':np.rad2deg(azimuth).round(2).tolist(),'rows':rows,'skirt':count,'sectors':sectors,'leg_radius':40,'leg_z':leg_z,'bodies':len(RB),'joints':len(J),'bones':len(B),'configuration':RB}
 Path('qa/'+who+'-skirt.json').write_text(json.dumps(data,ensure_ascii=False,indent=1))
