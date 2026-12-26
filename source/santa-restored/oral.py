"""Procedural lip split plus independent PMX mouth surfaces. Coordinates in rest-head space."""
import numpy as np
from smile import smooth,lip_delta
sounds=dict(zip('あいうえお',zip([.065,.19,-.26,.09,-.16],[7.6,2.62,3.37,5.1,6.8],[.34,.43,.37,.39,.34])))
def interior(who,parts,add,grid,boneweights,textures):
 part=next(a for a in parts if a['name']=='Santa.Skin.Native')
 # Keep the embedded Tripo oral insert in the file, but avoid drawing its painted face twice.
 for q in parts:
  if q['name']=='Santa.Face':
   assert np.all(np.abs(q['p'][:,0]+1.05)<16.) and q['p'][:,2].max()<854.
   q['name']='Santa.OriginalOralInsert'
   q['opacity']=0.
 from lipcurve import emit
 center=emit(who,parts,add,grid,boneweights,textures)
 tex=textures.index('Ocular.png')
 def patch(name,level,fn,rows=10,columns=29):
  t,u=np.meshgrid(np.linspace(0,1,rows),np.linspace(-1,1,columns),indexing='ij')
  u=u.ravel();t=t.ravel()
  def state(k=None):
   factor,height,top=sounds[k] if k else (0,0,.34)
   x,y,z=fn(u,t,k,factor,height,top)
   return np.c_[x-1.05,y,z+center]
  p=state();m={k:state(k)-p for k in sounds}
  m['にこり']=lip_delta(p,center)*[.68,.0,.53]
  uv=np.c_[270+229*u,level+128*t]/1024
  # normals point toward the camera
  f=grid(rows,columns)
  a,b,c=p[f].transpose(1,0,2)
  if np.cross(b-a,c-a)[:,1].mean()>0:f=f[:,::-1]
  add('Santa.'+name,p,f,boneweights(p,'頭'),14,uv,tex,m)
 def vault(u,t,k,w,o,r):
  # A curved, recessed background. Its curled-up perimeter hides the far cheek at an oblique angle.
  x=12.4*u*(1+.32*w);z=12.6*(.395-t)
  y=-12.8-6.1*(1-(1-u*u)*(1-(2*t-1)**2))+.035*x*x
  return x,y,z
 def upper(u,t,k,w,o,r):
  x=8.7*u*(1+.24*w);bottom={None:1.0,'あ':1.06,'い':.12,'う':1.25,'え':.67,'お':1.93}[k]
  z=bottom+.66*u*u+3.6*(1.-t)
  return x,-21.47+.040*x*x+.61*(1.-t)**2,z
 def tongue(u,t,k,w,o,r):
  x=7.35*u*(1+.30*w)
  front={None:-1.16,'あ':-1.23,'い':-1.1,'う':-1.2,'え':-1.20,'お':-1.77}[k]
  z=front-1.96*u*u-4.45*t+.27*np.exp(-((u-.28)/.35)**2)+.27*np.exp(-((u+.28)/.35)**2)
  return x,-19.35+.038*x*x-1.62*np.sin(t*np.pi),z
 def lower(u,t,k,w,o,r):
  x=7.25*u*(1+.22*w)
  z=-.88-o*.56+.42*u*u-2.24*t
  return x,-20.9+.040*x*x+.36*t,z
 patch('Mouth',367,vault,17,33)

 patch('UpperTeeth',526,upper,6,29)
 patch('Tongue',688,tongue,13,29)
 patch('LowerTeeth',850,lower,5,25)
