from pathlib import Path
import numpy as np,sys
here=Path(__file__).resolve().parent;root=here.parent
from scipy.spatial import cKDTree
def behind(p,f,points):
 tri=p[f];v=tri[:,:,[0,2]];uv=points[:,[0,2]]
 mid=v.mean(1);furthest=np.linalg.norm(v-mid[:,None,:],axis=2).max()
 pairs=cKDTree(uv).sparse_distance_matrix(cKDTree(mid),furthest+.001,output_type='coo_matrix')
 i=pairs.row;j=pairs.col
 a,b,c=v[j].transpose(1,0,2)
 def cross(U,V):return U[:,0]*V[:,1]-U[:,1]*V[:,0]
 A=cross(b-a,c-a);x=uv[i]-a
 good=np.abs(A)>1e-9;A[~good]=1
 t=cross(x,c-a)/A;u=cross(b-a,x)/A
 mask=good&(t>=0)&(u>=0)&(t+u<=1)
 y=tri[j,:,1];Y=y[:,0]*(1-u-t)+y[:,1]*t+y[:,2]*u
 result=np.full(len(points),-np.inf)
 np.maximum.at(result,i[mask],Y[mask])
 return result
def roof(who):
 s=np.load(root/who/'assembly/body.npz')
 p=s['vert'];f=s['f'];g=s['g'];c=p[f].mean(1)
 f=f[(g[f[:,0]]==(0 if who=='Gem' else 10))&(c[:,2]>474)&(c[:,2]<630)&(c[:,1]>0)]
 return p,f
if __name__=='__main__':
 for who in ['Gem','Clo']:
  p,f=roof(who);d=np.load(root/'GPT/body/raw/geo.npz')
  for i in (4,5,6):
   pts=d['p'+str(i)]
   subset=pts[(pts[:,1]>20)&(pts[:,2]>518)]
   r=behind(p,f,subset)
   z=subset[:,1]-r;bad=(z>-.2)&np.isfinite(z)
   print(who,i,len(subset),'miss',(~np.isfinite(z)).sum(),'near',bad.sum(),'max',max(z[np.isfinite(z)]))
   if bad.any():print('range',subset[bad].min(0).round(2),subset[bad].max(0).round(2))
def fit_panel(p):
 """Only a small patch of the accessory moves. Do not touch either leg or dress."""
 x,y,z=p.T
 smooth=lambda t:np.clip(t,0,1)**2*(3-2*np.clip(t,0,1))
 depth=5.3*smooth((z-530)/25)*smooth((y-9)/19)*smooth((23-abs(x-55-(595-z)*.46))/17)
 v=p.copy();v[:,1]-=depth
 return v
def profile():
 import json
 d=np.load(root/'GPT/body/raw/geo.npz')
 rows=[]
 for who in ['Gem','Clo']:
  p,f=roof(who)
  for i in (4,5,6):
   pts=d['p'+str(i)];tri=d['f'+str(i)]
   a=fit_panel(pts) if who=='Gem' else pts
   record=dict(who=who,layer=i,shifted=int((a!=pts).any(axis=1).sum()),max_mm=float(np.max(abs(a-pts))*1700/954))
   for key,v in [('before',pts),('after',a)]:
    # Original vertices, shared edge midpoints and barycentres, sampled over the rear contact zone.
    ed=np.unique(np.sort(np.vstack([tri[:,[0,1]],tri[:,[1,2]],tri[:,[2,0]]]),axis=1),axis=0)
    tests=np.vstack([v,v[ed].mean(1),v[tri].mean(1)])
    if key=='before':mask=(tests[:,1]>20)&(tests[:,2]>518)
    sel=tests[mask]
    residual=[]
    for block in np.array_split(sel,10):residual.extend(block[:,1]-behind(p,f,block))
    residual=np.array(residual)
    assert np.isfinite(residual).all()
    record[key]=dict(samples=len(sel),outside=int((residual>0).sum()),max_mm=float(np.max(residual)*1700/954))
   print(record,flush=True)
   rows.append(record)
 (here/'panels.json').write_text(json.dumps(rows,indent=2))
