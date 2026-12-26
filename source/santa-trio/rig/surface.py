"""PMX material splitter. Draw UVs on rest coordinates and keep all seams weighted alike."""
from weights import *
parts=[];textures=['Atelier.png','Silk.png',who+'.png']
if who=='Gem':textures.append('GemFringe.png')
def normals(p,f):
 n=np.zeros_like(p,dtype=float)
 face=np.cross(p[f[:,1]]-p[f[:,0]],p[f[:,2]]-p[f[:,0]])
 for i in range(3):np.add.at(n,f[:,i],face)
 n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-10)
 n[~n.any(axis=1)]=[0,0,1]
 return n
def tex(p,k):
 x,y,z=p.T
 # Repeated detail uses the same swatch in a tiled material atlas.
 a=.5+.43*np.sin((x+.39*y)*.015+.81*np.sin(z*.021));b=.5+.43*np.cos((z-.29*y)*.017)
 if k in [4,5]:a=.45+.32*np.sin(.068*x+.009*y);b=.45+.31*np.cos(.057*z)
 if k==1:a=.5+.445*np.sin(.041*x+.025*y);b=.5+.445*np.cos(.068*z-.012*y)
 if k==0:a=.56+.20*np.sin(.017*x+.004*y);b=.38+.14*np.sin(.014*z-.003*y)
 return np.column_stack([(k%4+a)/4,(k//4+b)/4])
def add(name,p,f,w,k=4,uv=None,texid=0,morph=None,n=None,opacity=1,tint=None,sel=None):
 if sel is not None:f=f[sel]
 if not len(f):return
 if n is None:n=normals(p,f)
 ids,iq=np.unique(f.ravel(),return_inverse=True)
 if uv is None:coord=tex(p[ids],k)
 else:coord=uv[ids]
 part=dict(name=name,p=p[ids],f=iq.reshape(f.shape),n=n[ids],w=w[ids],tex=texid,uv=coord,morph={key:v[ids] for key,v in (morph or {}).items()},opacity=opacity)
 if tint is not None:part['tint']=tint
 parts.append(part)
def grid(n,m):
 a=np.arange(n*m).reshape(n,m)[:-1,:-1].reshape(-1)
 return np.concatenate([np.column_stack([a,a+1,a+m]),np.column_stack([a+1,a+1+m,a+m])],0)
