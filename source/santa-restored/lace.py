"""Map intact garment shells onto one mirrored, seamless 1K embroidered chart."""
from pathlib import Path
from subprocess import run
import numpy as np
from scipy.spatial import cKDTree

def distance(p,ab):
 # Perpendicular distance to the actual cut edge, including irregular samples.
 a,b=ab[:,0],ab[:,1]
 ix=cKDTree((a+b)*.5).query(p,k=12)[1]
 v=(b-a)[ix];delta=p[:,None,:]-a[ix]
 f=np.clip((delta*v).sum(-1)/np.maximum((v*v).sum(-1),1e-14),0.,1.)
 return np.linalg.norm(delta-f[...,None]*v,axis=-1).min(1)

def wrap(p):
 x,y,z=p.T
 # The angle advances along elliptical sections, with a soft centre below the hip.
 d=np.clip((520-z)/45,0,1)
 a=np.arctan2(np.hypot(x,d*18),1.46*(10-y))
 return (a+.092*np.sin(2*a))/np.pi

def apply(parts,textures,who,dest):
 run(['node',str(Path(__file__).with_name('lace.cjs')),who,str(dest)],check=True)
 tex=len(textures);textures.append('Lace.png')
 for part in parts:
  if part['name'] not in ('BarLowerPanel:Base','BarLowerPanel:Fold'):continue
  p=part['p'];x,y,z=p.T
  u=wrap(p)
  if part['name'].endswith(':Base'):
   n=(len(p)-810)//2
   assert n in (2031,3564),n
   f=part['f'];f=f[(f<n).all(1)]
   edges,count=np.unique(np.sort(np.c_[f.ravel(),np.roll(f,1,axis=1).ravel()],axis=1),axis=0,return_counts=True)
   rim=edges[count==1];is_top=p[rim,2].mean(1)>562
   a,b=[distance(p[:n],p[sub]) for sub in (rim[is_top],rim[~is_top])]
   # Preserve real trim widths near both contours, ease excess length into velvet.
   d=np.minimum(21,.38*(a+b))
   h=np.clip((a-d)/(a+b-2*d),0,1)
   v0=np.where(a<d,a,np.where(b<d,90-b,d+(90-2*d)*h))
   v=np.r_[v0,v0+.21,np.zeros(810)]
   # Each leg gets a separate elliptical phase, mirrored front-to-back.
   # Transfer phases only over the plain velvet between the two trims.
   leg=np.arctan2(np.hypot(10-y[:2*n],1.6),1.15*(50-abs(x[:2*n])))/np.pi
   blend=np.clip((v[:2*n]-26)/38,0,1)
   u[:2*n]+=blend*blend*(3-2*blend)*(leg-u[:2*n])
   # Existing centre bow uses an independent satin-pile swatch in the plain field.
   v[2*n:]=44+.45*(z[2*n:]-574)+.31*(y[2*n:]+49)
   u[2*n:]=.5+x[2*n:]/177
  else:
   v=3+(z-z.min())*2
  # A deterministic subpixel bias preserves valid areas along collinear hems.
  t=np.arange(len(p))
  part['uv']=np.c_[.03+.94*u,.05+.01*v]+.000016*np.c_[np.sin(t*1.91),np.cos(t*2.17)]
  assert part['uv'].min()>0 and part['uv'].max()<1
  part['tex']=tex
  part['velvet']=True
