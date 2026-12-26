"""Chart only existing shoe islands. Unit is 1/954 of nominal height."""
from pathlib import Path
from subprocess import run
import numpy as np
from scipy.sparse import coo_matrix,csgraph

def apply(parts,textures,who,dest):
 run(['node',str(Path(__file__).with_suffix('.cjs')),who,str(dest)],check=True)
 if 'Shoes.png' not in textures:textures.append('Shoes.png')
 for part in parts:
  name=part['name']
  if name not in {'Santa.Heels','Santa.Ribbons','Santa.Clasps'}:continue
  p,f=part['p'],part['f']
  # Join coincident UV seam samples only for classifying existing connected pieces.
  _,idx=np.unique(p.round(3),axis=0,return_inverse=True)
  idx=idx.reshape(-1);j=idx[f]
  n,labels=csgraph.connected_components(coo_matrix((np.ones(j.size),(j.ravel(),np.roll(j,1,axis=1).ravel())),shape=(idx.max()+1,)*2),directed=False)
  uv=np.zeros((len(p),2))
  for i in range(n):
   ids=np.flatnonzero(labels[idx]==i)
   a,y,z=p[ids].T;x=abs(a)
   if name=='Santa.Heels':
    chart='shoe' if y.min()<-25 or np.ptp(y)>55 else 'buckle' if x.min()>65 else 'strap'
   elif y.mean()<-16:
    # Toe puffs and bows are in the same PMX material. A small GPT bow tail
    # was also exported as a clasp. Use the same toe chart for both sides.
    chart='puff' if z.max()>40 and who!='GPT' else 'bow'
   else:chart='buckle' if x.min()>65 else 'strap'
   if chart=='shoe':
    u=.5+(y+.047193*(x-58))/160
    v=(88-z-.012619*(x-58))/160
   elif chart=='bow':
    # GPT's toe ornament is one fused island. Chart the fur via its elevation.
    u=.75+(x-57+.032479*y)/106
    v=.675-(z-32+.30739*(y+44))/207
   elif chart=='puff':
    u=.25+(x-56+.055839*y)/105
    v=.9-(z-38+.21351*(y+36))/194
   elif chart=='buckle':
    u=.25+(y-11+.28183*(x-75))/140
    v=.675-(z-63+.21317*(y-11)+.08733*(x-75))/195
   else:
    u=.75+(x-58+.077134*(y-12))/156
    v=.9-(z-63+.37247*(y-10))/245
   uv[ids]=np.c_[u,v]
  assert np.isfinite(uv).all() and uv.min()>.002 and uv.max()<.998,(name,uv.min(0),uv.max(0))
  part['uv']=uv
  part['tex']=textures.index('Shoes.png')
