"""Cylindrical UV for velvet and independent UV charts on default-hidden alternate parts."""
from pathlib import Path
from subprocess import run
from skeleton import who,B
import numpy as np
import json
def apply(parts,textures,dest):
 run(['node','material.cjs',who,str(dest)],check=True)
 index=len(textures);textures+=['Velvet.png','Alternate.png']
 profile={}
 for part in parts:
  name=part['name'].replace('Cover:Native_', 'Cover:Velvet_')
  x,y,z=part['p'].T
  if name in ('BarLapPillowSkin','BarLowerPanel:Skin'):
   top=name=='BarLapPillowSkin'
   from outfits import apply as swapped
   profile[name]=swapped(part,who,top,index+1)
   continue
  if name not in ['Santa.Skirt','Santa.Sleeves','BarLapPillowCover:Velvet_Bodice']:continue
  if name=='Santa.Skirt':
   a=np.arctan2(x,(12-y)*1.235)
   v=.022+.442*np.clip((639-z)/166,0.,1.)
  elif name=='Santa.Sleeves':
   sh=B['左腕'][1];el=B['左ひじ'][1];wr=B['左手首'][1]
   u=wr-sh;d=np.c_[abs(x),y,z]-sh
   along=(d@u)/(u@u)
   height=d[:,2]-along*u[2]
   a=np.arctan2(height,30-y)
   v=.79+.193*np.clip((along+.23)/1.35,0.,1.)
  else:
   a=np.arctan2(x,(6-y)*1.25)
   v=.509+.232*np.clip((766-z)/146,0.,1.)
  u=.5+.68*a/(np.pi*2)
  # Split only the chart seam, including its morph deltas and normals. All points stay fixed.
  f=part['f'].copy();ids=np.arange(len(x))
  seam=np.ptp(u[f],axis=1)>.34
  pos=seam[:,None]&(u[f]<.5)
  chosen,inv=np.unique(f[pos],return_inverse=True)
  f[pos]=len(x)+inv
  used,remap=np.unique(f,return_inverse=True)
  part['f']=remap.reshape(f.shape)
  ids=np.r_[ids,chosen][used]
  for k in ('p','w','n'):part[k]=part[k][ids]
  for k in part['morph']:part['morph'][k]=part['morph'][k][ids]
  uv=np.c_[np.r_[u,u[chosen]+.68][used],v[ids]]
  # Small endcaps are orthogonal to the wrap. Keep them inside a soft border.
  part['uv']=np.clip(uv,.005,.995)
  part['tex']=index
  part['velvet']=True
  profile[name]=[len(x),int(len(chosen))]
 Path('qa/'+who+'-fabric.json').write_text(json.dumps(profile,ensure_ascii=False,indent=1))
