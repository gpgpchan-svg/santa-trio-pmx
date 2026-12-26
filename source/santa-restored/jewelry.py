"""Map the original Tripo islands. Normal charts for convex curved surfaces,
local planar charts for gemstone inlays. No change to silhouettes or pivots."""
from pathlib import Path
import numpy as np,json,subprocess
from scipy.sparse import coo_matrix,csgraph

def apply(parts,textures,who,dest):
 ix=len(textures);textures.append('Jewels.png')
 jewels={}
 for o in parts:
  key=o['name'].split('.')[-1]
  if key not in ('Gold','Pearls','Cord','Pendant','Emblem','RibbonBack'):continue
  if key=='Pendant' and who=='GPT':continue
  p=o['p'];x,y,z=p.T;f=o['f'];n=o['n']
  adj=coo_matrix((np.ones(f.size),(f.ravel(),np.roll(f,1,1).ravel())),shape=(len(x),len(x)))
  count,labels=csgraph.connected_components(adj,directed=False)
  sizes=np.bincount(labels[f[:,0]],minlength=count)
  rank=np.argsort(-sizes)
  uv=np.zeros((len(x),2))
  def chart(ids,swatch,coord=None):
   if not len(ids):return
   q=n[ids][:,[0,2]].copy() if coord is None else coord
   q[:,1]*=-1
   # UV guard band between differently coloured pieces
   uv[ids]=(np.array([swatch%3,swatch//3])+.5+.464*q.clip(-1,1))/3
  def enamel(label,swatch,angle):
   ids=np.flatnonzero(labels==label)
   u=x[ids]*np.cos(angle)+y[ids]*np.sin(angle)
   v=z[ids]
   q=np.c_[u-u.min(),v-v.min()];q=2*q/np.maximum(np.ptp(q,axis=0),.1)-1
   chart(ids,swatch,q)
   a=f[labels[f[:,0]]==label]
   jewels[swatch]=(3*uv[a]-[swatch%3,swatch//3]).round(6).tolist()
  for i,j in enumerate(rank):
   ids=np.flatnonzero(labels==j)
   if key=='Cord':
    chart(ids,1 if who=='GPT' and i==0 else 0)
    if who=='Clo':
     bottom=ids[z[ids]<769]
     chart(bottom,2)
   elif key=='Pearls':chart(ids,1)
   elif key=='Gold':chart(ids,0)
   elif key=='RibbonBack':chart(ids,3)
   elif key=='Pendant':
    if who=='Gem':enamel(j,6,0.)
    else:chart(ids,2)
   elif key=='Emblem':
    if who=='Gem':
     if i==0:enamel(j,7,.75)
     else:chart(ids,3)
    else:
     if i in [0,4,5,7]:chart(ids,4)
     elif i in [1,2,6]:chart(ids,5)
     else:chart(ids,0)
  if key=='Cord' and who=='Clo':
   # Only the two lower petals had been grouped with the gold chain.
   idx=(z[f].min(1)<768)&(abs(x[f]).max(1)<17)
   use,ff=np.unique(f+idx[:,None]*len(x),return_inverse=True)
   chart(np.arange(len(x)),0);texture=uv.copy();chart(np.arange(len(x)),2)
   uv=np.vstack((texture,uv))[use]
   o['f']=ff.reshape(-1,3)
   for k in ('p','w','n'):o[k]=o[k][use%len(x)]
   for k in o['morph']:o['morph'][k]=o['morph'][k][use%len(x)]
  t=np.arange(len(uv));uv+=.000021*np.c_[np.sin(t*1.7),np.cos(t*2.43)]
  assert uv.min()>0 and uv.max()<1
  o['uv']=uv;o['tex']=ix;o['metal']=True
 subprocess.run(['node','jewelry.cjs',str(dest)],input=json.dumps(jewels),text=True,check=True)
