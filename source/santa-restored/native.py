from surface import *
from classify import split,params,curves
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d
from pathlib import Path
here=Path(__file__).resolve().parent
def morph_native(p,f,m,M,w):
 u,y,z=p.T;x=u+1.05;a=np.abs(x)
 hi,lo,rim=curves(who,a)
 def vertices(key):
  b=np.zeros(len(p),bool);b[f[m[key]]]=True;return b
 upper=vertices('upper')&(z>lo+.43*(hi-lo)-.34);lower=vertices('lower');eye=vertices('eye');brows=vertices('brow');skin=vertices('skin')
 # Move the real upper lid and the skin it is continuous with. Keep the bangs stationary.
 M['困る']=np.c_[a*0,a*0,brows*(2.8-(a-8)*.155)]
 blink=np.zeros_like(p)
 cr=params(who);cx,cz,rx,rz=cr['iris']
 # Original orbital points sit behind the rim. The weighted iris follows the bar's aimEyes.
 isorb=np.isin(g_global[f[:,0]],{'Gem':[8,39],'GPT':[15,62],'Clo':[8,9,45,46]}[who])
 ball=np.zeros(len(p),bool);ball[f[isorb]]=True
 if who=='Clo':ball|=eye
 for side,k in [(1,'左'),(-1,'右')]:
  gain=(x*side>0)*ball*(.89 if who=='Gem' else .83)
  row(w,'頭',-gain);row(w,k+'目',gain)
 # Lid contact follows native lower rim, no global shear. Wing attachment stays at the corner.
 D=np.maximum(0,hi-lo)
 pad=smooth((a-cr['a'][0]+.2)/5.2)*smooth((36-a)/4.4)
 target=lo-.64*pad+np.minimum(1.12,.13*D)
 dz=(target-hi)-.94*pad
 support=skin&~upper&(a>6)&(a<38)&(z>lo+np.maximum(.15,.51*D))&(z<892)&~brows
 t=smooth((z-lo)/np.maximum(.7,D*.66))*smooth((893-z)/np.maximum(4.,893-rim-2.7))
 retreat=(z-hi).clip(0,5)*.22
 blink[support,2]=((dz-(1.2 if who=="Clo" else .0)*pad)*t)[support]
 blink[support,1]=(-2.24*pad*t)[support]
 blink[upper,2]=(dz-retreat*pad)[upper]
 blink[upper,1]=(-2.24*pad)[upper]
 base=(skin|lower)&~upper&~support&(z<lo+1.55)&(z>lo-7.2)
 blink[base,2]=(.11*D*smooth((z-lo+7.2)/6))[base]
 blink[ball]=[0.,2.45,0.]
 # Settle raised corners at blink, with the lateral tip moving as a lock.
 ext=smooth((a-25.5)/11.)
 outer=upper&(a>25.5)&(who=='Clo')
 for side in (-1,1):
  k=outer&(x*side>0)
  # Preserve the root vertex while the rest of each tip follows a continuous closing arc.
  drop=2.1 if who!='Clo' else 3.35
  u=np.clip(a[k]-27,0,18)
  query=(867.4 if who=='Gem' else 871.4 if who=='GPT' else 872.0)+u*.205
  rise=np.maximum(0,z[k]-hi[k])*.82+np.minimum(.0,z[k]-hi[k])*.55
  ynew=query+rise+np.maximum(0.,a[k]-36)*.12
  blink[k,2]=(1-ext[k])*blink[k,2]+ext[k]*(ynew-z[k])
  blink[k,1]-=ext[k]*.64

 from lid import assist,tilt
 blink=assist(who,p,g_global,a,upper,lower,skin,support,ball,blink)

 from smile import express
 express(who,p,g_global,M,upper,lower,skin,brows,support,ball)
 M['まばたき']=blink
 return M
def assign(p,raw,f,g,w,M,n,done,addmat,uv,hair):
 global g_global
 g_global=g
 m,seg=split(raw,f,g,who);h=raw[:,2];a=np.abs(raw[:,0]+1.05)
 M=morph_native(p,f,m,M,w)
 def plate(label,key,u,v,tint=None):
  chart=np.clip(np.stack([u,v],1)/1024,.009,.991)
  addmat(label,m[key],4,textures.index('Ocular.png'),chart,tint)
 plate('Brow.Native','brow',590+8.75*a,886-(h-891)*9.)
 from lid import tilt
 vmask=np.zeros(len(p),bool);vmask[f[m['upper']]]=True
 B0=M['まばたき']
 M['まばたき']=tilt(who,p,a,vmask,B0.copy())
 plate('Upper.Native','upper',572+9*a,np.clip((928-h)*10,350,641))
 shifted=M['まばたき']-B0
 M['まばたき']=B0.copy()
 # Match the skin along the wing root, except for separate, free spikes.
 k=vmask&(a>27)&(p[:,1]>-18.)&(a<39)
 M['まばたき'][k,2]+=.76*shifted[k,2]
 plate('Lower.Native','lower',590+8.4*a,710+(h-871)*3.3)
 eye_u=512+(raw[:,0]+1.05)*11
 eye_v=(890-h)*11
 if who=='Gem':
  # The continuous surface under the two free iris disks is sclera only.
  # Remap the existing boundary to the limbus without moving a single point.
  eye_u=np.where(g==0,16+(a-6)*2.50,eye_u)
  for group in (8,39):
   tri=f[g[f[:,0]]==group]
   edges=np.vstack([tri[:,[0,1]],tri[:,[1,2]],tri[:,[2,0]]])
   edges,num=np.unique(np.sort(edges,axis=1),axis=0,return_counts=True)
   edge_id=np.unique(edges[num==1])
   X,Z,R,H=params(who)['iris']
   s=1 if group==39 else -1
   dx=(a[edge_id]-X)/R;dz=(h[edge_id]-Z)/H
   factor=.991/np.hypot(dx,dz)
   eye_u[edge_id]=512+11*s*(X+dx*R*factor)
   eye_v[edge_id]=11*(890-Z-dz*H*factor)
 plate('Eye.Native','eye',eye_u,np.clip(eye_v,10,322))
 from regions import large
 zones=large(raw,f,g,who,936,63,13 if who=='Gem' else 23,805)
 from side_fix import extend
 skin=extend(raw,f,zones,g[f[:,0]]=={'Gem':0,'Clo':1,'GPT':2}[who])
 m['skin']=skin&~(m['upper']|m['eye']|m['lower']|m['brow'])
 faceUV=np.c_[512+(raw[:,0]+1.05)*9,(931-h)*9]
 # At full blink the skin behind the roots must touch the rising lower eyelid,
 # also when viewed from 35 degrees. This is applied to Skin only, after lashes.
 dz=M['まばたき'][:,2]
 upper_seal=smooth((-dz-.15)/1.6)*smooth((889.-p[:,2])/8.)*smooth((a-10.)/8.)*smooth((36.-a)/5.)
 M['まばたき'][:,2]-=.6*upper_seal
 addmat('Skin.Native',m['skin'],4,textures.index('Dermis.png'),np.clip(faceUV/1024,.009,.991))
 # Real material boundary between the bangs and the forehead, no rectangular cut in the skin.
 from hairgeo import unwrap
 from subprocess import run
 import shutil
 stage=here/'work'/who
 m['strands']|=zones>=1
 m['strands'] &= ~done
 # Retain the band and the hat trim at the upper root.
 shape=stage/'chart.npz'
 if not shape.exists() or os.getenv('NEW_UV'):
  unwrap(raw,f,m['strands'],who,uv)
  run(['node','locks.cjs',who],check=True)
 chart=np.load(shape)
 ids=chart['source'];tri=chart['faces']
 assert np.array_equal(f[m['strands']],ids[tri])
 textures.append('Fringe.png')
 shutil.copyfile(stage/'Fringe.png',here/'output'/who/'Fringe.png')
 add('Santa.Bangs.Native',p[ids],tri,w[ids],4,chart['uv'],textures.index('Fringe.png'),{k:v[ids] for k,v in M.items()},n[ids])
 done|=m['strands']
 report={k:int(v.sum()) for k,v in m.items()}
 report.update(max_raw_to_R1C_wide_hair_chart_units=float(abs(raw[np.unique(f[m['strands']])]-p[np.unique(f[m['strands']])]).max()),max_raw_to_R1C_upper_eye_units=float(abs(raw[np.unique(f[m['upper']|m['eye']])]-p[np.unique(f[m['upper']|m['eye']])]).max()))
 (here/'qa'/(who+'-semantics.json')).write_text(json.dumps(report,indent=2))
