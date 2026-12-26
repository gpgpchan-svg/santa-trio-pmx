"""The winter dress opens at the front only. Names follow the two original game helpers.
Coordinates in the body's own 954-unit frame, +z up, -y towards camera.
"""
from pathlib import Path
import json
import numpy as np
from scipy.sparse import coo_matrix,diags
from scipy.spatial import cKDTree
from scipy.interpolate import PchipInterpolator
from surface import weights_limit,smooth,normals
from borders import cut

# (bust centre height, transverse centre, outer transition, restored fur height)
params={'GPT':(713.,39.,76.,779.),'Gem':(718.,35.,74.,774.),'Clo':(715.,39.,80.,771.)}
def line(p,who):
 h,a,side,hi=params[who]
 x,y,z=p.T
 u=np.abs(x)
 # The two lower lobes meet above the centre. The outer portion rejoins each shoulder.
 v=PchipInterpolator([0.,a*.36,a,a+12.,side-10.,side,side+8.,128.],
  [h-12,h-16,h-24,h-20,h+11.,h+47,hi,hi+5])(u.clip(0.,128.))
 lift=smooth((y+25.)/24)*smooth((u-43.)/21.)
 v=v+lift*(hi-v)
 v+=smooth((z-733.)/28)*smooth((u-35.)/25)*4
 width=19.+16*smooth((u-52)/26)+6*lift
 # Gentle nap irregularity on the white trim. No distortion of the head or original body.
 wv=.7*np.sin(1.43*x)+.47*np.sin(.53*x+.4*y)+.26*np.cos(2.51*x)
 return (z-v+wv)/width
def take(d,sel,name=None):
 a=d.copy()
 ids,remap=np.unique(d['f'][sel],return_inverse=True)
 a.update(f=remap.reshape(-1,3),name=name or d['name'])
 for k in ['w','p','n','uv']:a[k]=d[k][ids]
 a['morph']={k:v[ids] for k,v in d['morph'].items()}
 return a
def rings(f):
 e,c=np.unique(np.sort(np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1),axis=0,return_counts=True)
 return np.unique(e[c==1]),e
def fair(p,f,n,who):
 rim,e=rings(f)
 if who!='Gem':return p,n
 x,y,z=p.T
 joint=smooth((z-708.-np.minimum(abs(x)*.58,17))/7.)
 inner=(1.-smooth((abs(x)-65.)/15.))
 zone=joint*inner
 zone[rim[(abs(x[rim])>9)|(z[rim]>741)|(z[rim]<713)]]=0
 adj=coo_matrix((np.ones(len(e)),e.T),shape=(len(x),len(x))).tocsr()
 adj=adj+adj.T
 lap=diags(1./np.maximum(np.asarray(adj.sum(1)).ravel(),1.))@adj
 # The original Gem and Clo inputs fused the fluffy collar to the torso.
 # Solve only for the exposed underlayer; boundary and garment positions stay exact.
 q=p.copy()
 for j in range(400):
  q+=.65*zone[:,None]*(lap@q-q)
 # Refit the portion hidden by fused trim between the surviving upper and lower edges.
 # Measured cross sections at the underlayer. Blend only the missing part of the arch.
 frames=np.array([715.,722.,732.,742.,752.,762.,772.])
 samples=np.array([[-50,-49,-42,-33,-25,-17,-9],
                   [-56,-56,-50,-40,-27,-16,-7],
                   [-60,-60,-55,-45,-32,-17,-5],
                   [-56,-57,-52,-40,-26,-12,-1],
                   [-46,-48,-43,-30,-16,-7,1],
                   [-32,-36,-29,-22,-12,-5,1]])
 depth=PchipInterpolator(frames,samples,axis=1)(np.clip(q[:,2],715,772))
 yhat=np.array([np.interp(abs(row[0]),[0,15,36,52,62,69],depth[:,i]) for i,row in enumerate(q)])
 front=smooth((-q[:,1]+3.)/21.)
 alpha=zone*front*(1.-smooth((abs(q[:,0])-59)/12))
 q[:,1]+=(yhat-q[:,1])*alpha
 # Relax the recalculated transition, without moving the original skin border.
 for j in range(6):q+=.17*zone[:,None]*(lap@q-q)
 ns=normals(q,f)
 for j in range(18):ns=ns*.5+.5*(lap@ns)
 k=smooth(zone/.25)[:,None]
 ns=n*(1.-k)+k*ns
 ns/=np.maximum(np.linalg.norm(ns,axis=1)[:,None],1.e-12)
 return q,ns
def sew(data,who,tex):
 # Join shared edge positions before smoothing the underlying surface.
 p=np.vstack([d['p'] for d in data]);n=np.vstack([d['n'] for d in data])
 w=np.vstack([d['w'] for d in data])
 f=np.vstack([d['f']+b for d,b in zip(data,np.cumsum([0]+[len(d['p']) for d in data]))])
 _,ii,remap=np.unique(p.round(7),axis=0,return_index=True,return_inverse=True)
 p=p[ii];n=n[ii];w=w[ii];f=remap[f]
 if who=='Clo':
  # On this original the trim is a second, floating shell above the underlying torso.
  from scipy.sparse.csgraph import connected_components
  nc,k=connected_components(coo_matrix((np.ones(3*len(f)),(f.ravel(),np.roll(f,-1,1).ravel())),shape=(len(p),len(p))),directed=False)
  assert nc==2
  ids,ff=np.unique(f[k[f[:,0]]==k[np.argmin(p[:,2])]],return_inverse=True)
  p=p[ids];w=w[ids];n=n[ids];f=ff.reshape(-1,3)
 rim,_=rings(f)
 p,n=fair(p,f,n,who)
 original=p.copy()
 h,a,side,hi=params[who]
 x,y,z=p.T
 velocity=np.zeros_like(p)
 edge=smooth(cKDTree(p[rim]).query(p)[0]/8)
 fac=np.maximum(0,1-((np.abs(x)-a)/21)**2-((z-h)/23)**2)**3*edge*smooth((-y-25)/20)
 velocity[:,1]=.84*fac;velocity[:,2]=-2.02*fac
 level=line(p,who)
 # Carry weights and the velocity morph through every cut. Clipping is local
 # to the replacement sheet, so a base-state vertex never changes.
 v=np.c_[p,n,velocity,level,w]
 for lev in (-1.,-.8,-.52,-.23,0.,.14):
  v,f,_=cut(v,f,np.zeros(len(v),int),v[:,9]-lev,np.ones(len(f),bool))
 p=v[:,:3].copy();old_n=v[:,3:6].copy();d=v[:,6:9];t=v[:,9]
 w=weights_limit(v[:,10:].copy())
 x,y,z=p.T
 # Roll the white trim outward and gather the velvet just below it.
 contact=smooth(cKDTree(original[rim]).query(p)[0]/5.)
 cap=np.sin(np.clip(-t,0,1)*np.pi)
 puff=contact*cap**.5*(4.85+.5*np.cos(.57*x)+.45*np.sin(.57*y-.41*z))
 crease=contact*np.exp(-((t+1.23)/.19)**2)*1.35
 ext=(puff+crease)
 p+=ext[:,None]*old_n
 direction=normals(p,f)
 k=np.clip((.20-t)*5.,0.,1.)*np.clip((t+1.48)*4.,0.,1.)*contact
 for j in range(2):
  _,adj=rings(f)
  mat=coo_matrix((np.ones(len(adj)),adj.T),shape=(len(v),len(v))).tocsr();mat=mat+mat.T
  lap=diags(1./np.maximum(np.asarray(mat.sum(1)).ravel(),1.))@mat
  direction+=.39*(lap@direction-direction)
 n=old_n*(1.-k[:,None])+k[:,None]*direction
 n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1.e-12)
 # Three separate UV islands in the one BarLapPillowSkin slot.
 x,y,z=v[:,:3].T
 skin=np.c_[.5+x/285.,np.maximum(.012+.00008*(z-770),.018+(770-z)/300.)]
 red=np.c_[.5+.68*np.arctan2(x,(6-y)*1.25)/(2*np.pi),.56+.210*np.tanh((-t-1)*.82)]
 trim=np.c_[.5+x/220.,.805-.172*np.clip(t,-1,0)+.000074*y]
 tc=t[f].mean(1)
 tag=np.where(tc>=0,0,np.where(tc< -1,1,2))
 ids,ix=np.unique(f+tag[:,None]*len(x),return_inverse=True)
 uv=np.vstack((skin,red,trim))[ids];ids%=len(x)
 ans=dict(name='BarLapPillowSkin',p=p[ids],w=w[ids],f=ix.reshape(-1,3),n=n[ids],uv=uv,
   tex=tex,opacity=0.,morph={'BarOutfitSkinMotion':d[ids]})
 return ans,dict(faces=np.bincount(tag,minlength=3).tolist(),rim=len(rim),peak_fur=float(puff.max()),edge_shift=float(np.linalg.norm(p[rim]-original[rim],axis=1).max()))
def apply(parts,textures,who):
 tex=len(textures);textures.append('Folded.png')
 split={};group=[];out=[]
 source=next(d for d in parts if d['name']=='BarLapPillowSkin')
 for d in parts:
  key=d['name']
  if key=='BarLapPillowSkin':continue
  if not key.endswith(('Velvet_Bodice','Velvet_Collar')):
   out.append(d);continue
  collar=key.endswith('Collar')
  f=d['f'];p=d['p'];x,y,z=p[f].mean(1).T
  # Whole triangles are moved between *materials*, never across the garment.
  keep=(abs(x)<(params[who][2]+6))&(y<(-5. if not collar else -3.))&(z>665.)
  if collar and who=='GPT':
   keep=(np.abs(x)<65.)&(y<1.)
  if not collar:keep&=(line(p,who)[f].max(1)>-1.48)
  assert keep.any() and (~keep).any()
  suffix='Collar' if collar else 'Bodice'
  out.append(take(d,~keep,'Santa.Fixed.'+suffix))
  swap=take(d,keep);out.append(swap)
  split[suffix]=[int(keep.sum()),int(len(keep))]
  if who=='GPT':
   if not collar:
    assert len(source['f'])==len(f)
    upper=take(source,keep)
    # Bring the red portion of the lining to the exact edge of the fitted shell.
    num=np.unique(upper['f'],return_index=True)[1]
    skin=upper['p'];cover=swap['p'][swap['f'].ravel()[num]]
    assert np.max(np.linalg.norm(cover-skin,axis=1))<7
    h,a,side,_=params[who]
    t=line(skin,who)
    e=smooth(-t*1.4)*smooth((skin[:,2]-740)*-.1)
    rr,_=rings(upper['f'])
    e[rr[skin[rr,2]<720]]=1
    upper['p']=skin+(cover-skin)*e[:,None]
    group.append(upper)
  else:group.append(swap)
 patch,report=sew(group,who,tex)
 out.insert(next(i for i,a in enumerate(out) if a['name']=='BarLapPillowCover:Velvet_Bodice')+1,patch)
 parts[:]=out
 Path('qa/'+who+'-front.json').write_text(json.dumps(dict(split=split,**report),indent=2))

def yoke(parts,textures):
 # The same shading field continues above and below the opening.
 # Only the uncovered upper-front facets need a second set of texture coordinates.
 for obj in list(parts):
  if obj['name'] not in ('Santa.Form','BarLapPillowCover:Skin:Neckline'):continue
  if obj['name']=='Santa.Form':
   x,y,z=obj['p'][obj['f']].mean(1).T
   mask=(z>690)&(z<783)&(y<3)&(abs(x)<68)
   assert mask.any() and not mask.all()
   idx=parts.index(obj)
   skin=take(obj,mask,'Santa.Fixed.Yoke')
   parts[idx:idx+1]=[take(obj,~mask),skin]
  else:skin=obj
  x,y,z=skin['p'].T
  skin['tex']=textures.index('Alternate.png')
  skin['uv']=np.c_[.5+x/285.,np.maximum(.012+.00008*(z-770),.018+(770-z)/300.)]
