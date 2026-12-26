"""GPT front collar underside. Match the neckline backing to the existing red velvet.
Apply immediately after upper.yoke(), before hip_fit(). Source skin remains untouched.
"""
import numpy as np

def apply(parts,textures,who):
 if who!='GPT':return
 d=next(x for x in parts if x['name']=='BarLapPillowCover:Skin:Neckline')
 yoke=next(x for x in parts if x['name']=='Santa.Fixed.Yoke')
 c=next(x for x in parts if x['name']=='BarLapPillowCover:Velvet_Bodice')
 assert not d['morph'] and not yoke['morph']
 # Separate stitch allowance against sliver gaps. It is attached to the removable
 # neckline, with the exact same weighting as the concealed surface behind it.
 x,y,z=yoke['p'].T
 inside=(z<729+np.minimum(abs(x)*.46,16))&(z>702)&(abs(x)<40)&(y<0)
 f=yoke['f'];f=f[inside[f].all(1)]
 ids,ff=np.unique(f,return_inverse=True)
 d['f']=np.vstack([d['f'],ff.reshape(-1,3)+len(d['p'])])
 for k in ('n','p','w'):d[k]=np.vstack([d[k],yoke[k][ids]])
 d['p'][-len(ids):,1]-=.135
 x,y,z=d['p'].T
 u=(.5+.68*np.arctan2(x,(6-y)*1.25)/(2*np.pi)-.32)/.36
 v=(.509+.232*(766-z)/146-.51)/.19
 d['uv']=np.c_[u,v]
 assert d['uv'].min()>.001 and d['uv'].max()<.999
 d['tex']=c['tex']
 d['velvet']=True
