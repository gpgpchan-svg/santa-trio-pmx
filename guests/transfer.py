"""Static PMX 2.0 rebinding. Body vertices must be in donor coordinates, y-up, facing -Z."""
from donor import parse,struct,np,Path
from scipy.spatial import cKDTree
import json,hashlib
from collections import Counter

def pack(fmt,*args):return struct.pack('<'+fmt,*args)
def txt(s):
 t=s.encode('utf-16-le');return pack('i',len(t))+t
def single_material(name,n):
 # No specular or shadows baked from engine. One local color atlas.
 return (pack('i',1)+txt(name)+pack('i',1)+txt('衣装')+txt('Guest')+
  pack('4f3ff3fB4ff',1,1,1,1,0,0,0,1,.48,.48,.48,0x0f,0,0,0,1,0)+
  pack('bbBBb',0,-1,0,1,0)+txt('')+pack('i',n*3))
def save(dst,d,p,attr,f,w,materials):
 assert len(p)<65536 and len(p)==len(w)==len(attr) and f.min()>=0 and f.max()<len(p)
 assert np.isfinite(np.c_[p,attr,w]).all() and np.min(w)>=-1e-6 and np.allclose(w.sum(1),1,atol=1e-6)
 assert len(d['bones'])==73 and d['tail'][:4]==bytes(4)
 out=bytearray(d['head']+pack('i',len(p)))
 for pos,a,r in zip(p,attr,w):
  out+=pack('8f',*pos,*a)
  nz=np.argsort(-r,kind='stable')[:4]; nz=nz[r[nz]>1e-5]
  vals=r[nz]/r[nz].sum()
  if len(nz)==1:out+=pack('Bb',0,*nz)
  elif len(nz)==2:out+=pack('Bbbf',1,*nz,vals[0])
  else:out+=pack('B4b4f',2,*np.pad(nz,(0,4-len(nz))),*np.pad(vals,(0,4-len(nz))))
  out+=pack('f',1)
 out+=pack('i',f.size)+f.astype('<u2').tobytes()+materials+d['rawBones']+d['tail']
 r=parse(out)
 assert r['rawBones']==d['rawBones'] and r['tail']==d['tail'] and np.array_equal(r['f'],f)
 dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(out)
 return dict(vertices=len(p),triangles=len(f),pmxBytes=len(out),bones=len(r['bones']),bonesIdentical=True,boneSHA256=hashlib.sha256(r['rawBones']).hexdigest(),weightMaxSumError=float(np.max(abs(r['weights'].sum(1)-1))),positiveBones=int((r['weights'].sum(0)>1e-4).sum()),weightTypes=dict(Counter(r['types'])),unweighted=int((r['weights'].sum(1)<.01).sum()))
def transfer(d,p,query=None,exact=False):
 # Candidate triangles from nearby vertices and centroids. Interpolate on their surfaces.
 import trimesh
 src=d['p'];f=d['f'].astype(int);tri=src[f];query=p if query is None else query
 valid=np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)>1e-8
 f=f[valid];tri=tri[valid]
 ct=cKDTree(tri.mean(1));vt=cKDTree(src)
 dist,ix=vt.query(query)
 near=[[] for _ in src]
 for i,face in enumerate(f):
  for j in face:near[j].append(i)
 w=np.zeros((len(p),len(d['bones'])))
 dis=np.zeros(len(p))
 for start in range(0,len(p),128):
  q=query[start:start+128];ind=ct.query(q,k=24)[1]
  cand=[list(set(ii.tolist()+near[v])) for ii,v in zip(ind,ix[start:start+len(q)])]
  k=max(map(len,cand));ind=np.array([t+[t[0]]*(k-len(t)) for t in cand])
  close=trimesh.triangles.closest_point(tri[ind].reshape(-1,3,3),np.repeat(q,k,axis=0)).reshape(len(q),k,3)
  row=np.arange(len(q));col=np.argmin(np.sum((close-q[:,None])**2,axis=2),axis=1)
  pt=close[row,col];a=ind[row,col];lam=trimesh.triangles.points_to_barycentric(tri[a],pt)
  lam=np.clip(lam,0,1);lam/=lam.sum(1,keepdims=True)
  w[start:start+len(q)]=np.einsum('ij,ijk->ik',lam,d['weights'][f[a]])
  dis[start:start+len(q)]=np.linalg.norm(pt-q,axis=1)
 if exact:
  same=dist<1e-6;w[same]=d['weights'][ix[same]]
 return w,dis
