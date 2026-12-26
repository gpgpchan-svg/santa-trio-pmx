"""Fit the inner garment on the working PMX. No global scale, no writes to original meshes."""
from surface import *
from borders import cut
from panel_check import fit_panel
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix,csgraph
def sliced(p,f,lo,hi):
 g=np.zeros(len(p),int)
 for h in (lo,hi):
  if h is None:continue
  p,f,g=cut(p,f,g,p[:,2]-h,np.ones(len(f),bool))
 z=p[f][:,:,2].mean(1)
 f=f[(z>(lo if lo is not None else -1e4))&(z<(hi if hi is not None else 1e4))]
 ids,ix=np.unique(f,return_inverse=True)
 return p[ids],ix.reshape(-1,3)
def edge(f):
 a=np.stack([f.ravel(),np.roll(f,-1,axis=1).ravel()],1)
 e,i,n=np.unique(np.sort(a,axis=1),axis=0,return_index=True,return_counts=True)
 return a[i[n==1]]
def subset(p,f):
 ids,i=np.unique(f,return_inverse=True)
 return p[ids],i.reshape(f.shape)
def join(a,b):
 # Both rings are counterclockwise in the XY plane. Walk the two rings independently.
 i=j=0;n=len(a);m=len(b);f=[]
 while i<n or j<m:
  p=a[i%n][1];q=b[j%m][1]
  r=a[(i+1)%n][0]+2*np.pi*((i+1)//n) if i<n else np.inf
  t=b[(j+1)%m][0]+2*np.pi*((j+1)//m) if j<m else np.inf
  if r<=t:f.append([p,a[(i+1)%n][1],q]);i+=1
  else:f.append([p,b[(j+1)%m][1],q]);j+=1
 return np.array(f)
def gem_bridge(old,z,report):
 # The original Tripo sheet is sealed across both legs above the socks.
 # Only keep the two genuine thigh loops below the fused area.
 L,H=435.31,467.53
 a,aa=sliced(old['p'],old['f'],None,L)
 b,bb=sliced(z['p0'],z['f0'],H,620.51)
 b=fit_panel(b)
 P=np.vstack([a,b]);F=[aa,bb+len(a)]
 def trace(which,height,side):
  e=edge(which)
  k=(np.abs(P[e,2]-height).max(1)<1.e-4)&(P[e,0].mean(1)*side>0)
  idx,count=np.unique(e[k],return_counts=True)
  assert np.all(count==2) and len(idx)>18,(height,side,len(idx),count.min(),count.max())
  center=(P[idx].max(0)+P[idx].min(0))*.5
  phi=np.mod(np.arctan2(P[idx,1]-center[1],P[idx,0]-center[0]),np.pi*2)
  ring=sorted(zip(phi,idx))
  ordered=np.array([x[1] for x in ring])
  assert set(tuple(sorted(x)) for x in e[k])==set(tuple(sorted(x)) for x in zip(ordered,np.roll(ordered,1)))
  return ring
 for sign in [-1,1]:
  A=trace(F[0],L,sign);B=trace(F[1],H,sign)
  t=np.linspace(0,np.pi*2,72,endpoint=False)
  def sample(loop):
   ph,ids=zip(*loop)
   return np.stack([np.interp(t,ph,P[list(ids),i],period=np.pi*2) for i in range(3)],axis=1)
  p,q=sample(A),sample(B)
  last=A
  for f in [.18,.38,.61,.82]:
   u=p*(1.-f)+q*f
   u[:,1]=p[:,1]+(q[:,1]-p[:,1])*(f*.45+smooth(f)*.55)
   u[:,0]+=.62*np.cos(t)*np.sin(f*np.pi)
   new=list(zip(t,np.arange(len(P),len(P)+len(t))))
   P=np.vstack([P,u]);F.append(join(last,new));last=new
  F.append(join(last,B))
  report['bridge_'+str(sign)]=[len(A),len(B)]
 F=np.vstack(F)
 open_e=edge(F)
 inside=(P[open_e,2].mean(1)>423)&(P[open_e,2].mean(1)<619)
 report['open_bridge_edges']=int(inside.sum())
 assert not inside.any(),len(open_e[inside])
 report['replace_height']=[L,H];report['source_contour']=len(old['f'])
 old.update(p=P,f=F,n=normals(P,F),uv=tex(P,4),w=legs(P))
 # An isolated fold at the back of the fused island shouldn't move with the skirt.
 for part in parts:
  if part['name'] not in ('Santa.Fur','Santa.Skirt'):continue
  p=part['p'];f=part['f'];x,y,h=p[f].mean(1).T;r=np.hypot(x,(y-11)*1.18)
  bad=(h>518)&(h<549)&(r<89)
  if not bad.any():continue
  report['skirt_detached_internal_triangles']=int(bad.sum())
  keep,remap=np.unique(f[~bad],return_inverse=True)
  for key in ['p','n','uv','w']:part[key]=part[key][keep]
  for key in part['morph']:part['morph'][key]=part['morph'][key][keep]
  part['f']=remap.reshape(-1,3)
def refine(p,f):
 a,b,c=f.T
 all_edges=np.sort(np.vstack([np.c_[a,b],np.c_[b,c],np.c_[c,a]]),axis=1)
 e,ix=np.unique(all_edges,axis=0,return_inverse=True)
 i,j,k=(ix+len(p)).reshape(3,-1)
 return np.vstack([p,p[e].mean(1)]),np.vstack([np.c_[a,i,k],np.c_[i,b,j],np.c_[k,j,c],np.c_[i,j,k]])
def clo_fit(old,base,skin,z,report):
 # Cut the garment on a temporary subdivision of the original fitted body. Keep the body itself.
 p=old['p'];f=old['f']
 p,f=refine(p,f);p,f=refine(p,f)
 g=np.zeros(len(p),int)
 def shape(p,upper):
  x,y,h=p.T
  return h-(583.+.064*(y+35)+.022*abs(x) if upper else 466.+.68*np.sqrt(x*x+8))
 for upper in [True,False]:
  p,f,g=cut(p,f,g,shape(p,upper),np.ones(len(f),bool))
 c=p[f].mean(1);mask=(shape(c,True)<0)&(shape(c,False)>0)
 n=normals(p,f)
 # Smooth only the offset directions. No shrink wrap of the body.
 a=f.ravel();b=np.roll(f,1,axis=1).ravel()
 adj=coo_matrix((np.ones(len(a)),(a,b)),shape=(len(p),len(p))).tocsr()
 for _ in range(4):
  n=2*n+adj@n;n/=np.maximum(1.e-8,np.linalg.norm(n,axis=1)[:,None])
 # Give the inside the same sampling and weights as the outside. No existing
 # point on the body is moved. Every inserted point is on its original triangle.
 report['preserved_surface_delta_units']=float(cKDTree(p).query(old['p'])[0].max())
 old.update(p=p,f=f,n=n,uv=tex(p,4),w=legs(p))
 ids,remap=np.unique(f[mask],return_inverse=True);f=remap.reshape(-1,3);p=p[ids];n=n[ids]
 edges=edge(f);u,v=edges.T
 assert np.all(np.unique(edges,return_counts=True)[1]==2)
 nc,lab=csgraph.connected_components(coo_matrix((np.ones(len(u)),(np.searchsorted(np.unique(edges),u),np.searchsorted(np.unique(edges),v))),shape=(len(u),len(u))),directed=False)
 report['tailored_boundary_loops']=nc;assert nc==3,nc
 band=np.minimum(abs(shape(p,True)),abs(shape(p,False)))
 # Small hem roll, independently closed inner and outer faces, matching skinning on both sides.
 t=1.68+.44*np.exp(-((band-1.18)/1.7)**2)
 outer=p+t[:,None]*n;inner=p+.6*n
 j=len(p)
 F=np.vstack([f,f[:,::-1]+j,np.c_[v,u,u+j],np.c_[v,u+j,v+j]])
 P=np.vstack([outer,inner])
 # Retain the existing ribbon meshes as whole parts. Reposition only in depth.
 bow,bo=subset(z['p4'],z['f4'][(z['f4']>=4062).all(1)])
 x,y,h=outer.T;front=y[(abs(x)<7)&(abs(h-577)<4)&(y<0)]
 bow[:,1]+=np.min(front)-bow[:,1].max()+.46
 F=np.vstack([F,bo+len(P)]);P=np.vstack([P,bow])
 assert not len(edge(F))
 restore=p+.21*n
 skin.update(p=restore,f=f,uv=tex(restore,4),n=n,w=legs(p))
 w=legs(p);w=np.vstack([w,w,legs(bow)])
 idx=cKDTree(z['p4']).query(P,k=5)[1];d=z['d4'][idx].mean(axis=1)
 d[2*j:]=z['d4'][4062:]
 base.update(p=P,f=F,n=normals(P,F),uv=tex(P,7),w=w,morph={'BarLowerPanelFold':d})
 report.update(new_vertices=len(P),new_triangles=len(F),closed_panel_boundary_edges=len(edge(F)),min_allowance_mm=float(t.min()*1700/954))
def apply():
 if who=='GPT':return
 z=np.load(PROJECT/'GPT/body/raw/geo.npz')
 a={v['name']:v for v in parts}
 old=a['Santa.Thigh'];base=a['BarLowerPanel:Base'];skin=a['BarLowerPanel:Skin']
 report={'name':who}
 if who=='Gem':gem_bridge(old,z,report)
 else:clo_fit(old,base,skin,z,report)
 Path('qa/'+who+'-fit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
