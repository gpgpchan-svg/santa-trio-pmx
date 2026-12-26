"""Belt and cast buckle atlas. Only the bottom edge of Clo's bodice is reclassified."""
import numpy as np
from pathlib import Path
from subprocess import run

def clo_strip(parts):
 from borders import cut
 body=next(i for i in parts if i['name']=='Santa.Fixed.Bodice')
 belt=next(i for i in parts if i['name']=='Santa.Belt')
 # Refine exactly at the cut, retaining all old position, weight and shading samples.
 assert not body['morph'] and not belt['morph']
 p=body['p'];f=body['f'];upper=650.16
 v=np.c_[p,body['n'],body['uv'],body['w']]
 a,tri,_=cut(v,f,np.zeros(len(v),int),p[:,2]-upper,np.ones(len(f),bool))
 assert len(a)>len(v)
 new=a[len(v):]
 new[:,3:6]/=np.maximum(np.linalg.norm(new[:,3:6],axis=1,keepdims=True),1e-12)
 assert ((new[:,8:]>1e-7).sum(1)<=4).all()
 at=tri[a[tri,2].mean(1)<upper]
 over=tri[a[tri,2].mean(1)>=upper]
 ids,b=np.unique(at,return_inverse=True)
 ids2,rest=np.unique(over,return_inverse=True)
 assert a[ids,2].max()<upper+.002
 belt['f']=np.vstack([belt['f'],b.reshape(-1,3)+len(belt['p'])])
 body['f']=rest.reshape(-1,3)
 for key,t in zip(('p','n','uv','w'),(a[:,:3],a[:,3:6],a[:,6:8],a[:,8:])):
  body[key]=t[ids2].copy()
  belt[key]=np.vstack([belt[key],t[ids]])

def apply(parts,textures,who,dest):
 if who=='Clo':clo_strip(parts)
 run(['node',str(Path(__file__).with_name('strap.cjs')),who,str(dest)],check=True)
 tex=len(textures);textures.append('Strap.png')
 for part in parts:
  if part['name'] not in ('Santa.Belt','Santa.Waistband','Santa.Buckle'):continue
  x,y,z=part['p'].T
  if part['name']=='Santa.Buckle':
   u=.5+(x+.012*(y+50))/48
   v=.837+(640-z+.011*(y+50))/134
  else:
   # Separate front/back sheets. Both have identical edge finish at the sides.
   f=part['f']
   tag=(y[f].mean(1)>(-5 if who=='GPT' else 4)).astype(int)
   use,remap=np.unique(f+len(x)*tag[:,None],return_inverse=True)
   ids=use%len(x)
   part['f']=remap.reshape(-1,3)
   for k in ('p','w','n'):part[k]=part[k][ids]
   for k in part['morph']:part['morph'][k]=part['morph'][k][ids]
   u=.5+(x[ids]+.001*y[ids])/158
   v=.166+(640-z[ids]+.001*y[ids])/113+.335*(use//len(x))
  t=np.arange(len(u))
  part['uv']=np.c_[u,v]+.000015*np.c_[np.sin(t*.83),np.cos(t*1.57)]
  assert part['uv'].min()>.002 and part['uv'].max()<.998
  part['tex']=tex
