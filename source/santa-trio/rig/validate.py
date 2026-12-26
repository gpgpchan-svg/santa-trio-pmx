"""Read back the exported PMX without importing its writer. Strictly for the R1 profile."""
from pathlib import Path
import hashlib,json,struct,sys
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
class Data:
 def __init__(self,path):self.raw=path.read_bytes();self.i=0
 def read(self,fmt):
  f=struct.Struct('<'+fmt)
  v=f.unpack_from(self.raw,self.i);self.i+=f.size
  return v
 def n(self):
  v=self.read('i')[0];assert 0<=v<50_000_000;return v
 def string(self):
  n=self.n();self.i+=n;return self.raw[self.i-n:self.i].decode()
 def name(self):a=self.string();self.string();return a
def audit(folder):
 path,=folder.glob('*.pmx')
 a=Data(path);r,n=a.read,a.n
 assert r('4sf9B')==(b'PMX ',2.,8,1,0,4,4,4,4,4,4)
 name=a.name();a.name()
 count=n();assert 0<count<=120000
 raw=np.empty((count,9));weight=np.zeros((count,4));bones=np.zeros((count,4),dtype=int)
 for i in range(count):
  v=r('8fB');raw[i,:8]=v[:8]
  if v[8]==0:bones[i,0]=n();weight[i,0]=1
  elif v[8]==1:
   x,y,w=r('iif');bones[i,:2]=[x,y];weight[i,:2]=[w,1-w]
  else:
   assert v[8]==2
   fields=r('4i4f');weight[i]=fields[4:];bones[i]=fields[:4]
  raw[i,8]=r('f')[0]
 assert np.isfinite(raw).all() and np.isfinite(weight).all()
 err=abs(weight.sum(1)-1).max();assert err<=1e-4 and weight.min()>=0
 p=raw[:,:3];normal=raw[:,3:6];uv=raw[:,6:8]
 assert uv.min()>=0 and uv.max()<=1
 N=n();assert N%3==0
 f=np.frombuffer(a.raw,dtype='<u4',count=N,offset=a.i).reshape(-1,3);a.i+=4*N
 assert f.max()<count and np.unique(f).size==count
 d=p[f[:,1:]]-p[f[:,:1]]
 area=np.linalg.norm(np.cross(d[:,0],d[:,1]),axis=1)/2
 t=uv[f[:,1:]]-uv[f[:,:1]]
 uvarea=np.abs(t[:,0,0]*t[:,1,1]-t[:,0,1]*t[:,1,0])*.5
 edges=np.sort(np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1)
 h=np.unique(edges[:,0].astype('i8')*count+edges[:,1],return_counts=True)[1]
 tex={}
 for i in range(n()):
  fn=a.string();assert Path(fn).name==fn and fn.endswith('.png')
  file=folder/fn
  with Image.open(file) as im:assert im.size==(1024,1024);im.verify()
  tex[fn]=hashlib.sha256(file.read_bytes()).hexdigest()
 mats={};ptr=0
 for i in range(n()):
  label=a.name();r('11f');data=r('B5fiiBBB');assert data[6]<len(tex) and data[6]>=0 and data[-2]==1
  a.string();size=n();assert size%3==0 and label not in mats
  end=ptr+size//3
  mats[label]={'triangles':end-ptr,'zero_area':int((area[ptr:end]==0).sum()),'zero_uv':int((uvarea[ptr:end]==0).sum())}
  ptr=end
 assert ptr==len(f)
 nb=n();bn=[];ik=0;pos=[]
 assert bones.min()>=0 and bones.max()<nb
 for i in range(nb):
  bn.append(a.name());pos.append(r('3f'));par,layer,flag=r('iiH');assert -1<=par<i and not flag&1
  r('3f')
  if flag&0x300:assert 0<=r('if')[0]<nb
  if flag&32:
   ik+=1;assert 0<=r('iif')[0]<nb
   for j in range(n()):
    ref,limit=r('iB');assert 0<=ref<nb
    if limit:r('6f')
 assert len(set(bn))==nb and np.isfinite(pos).all() and ik==4
 weighted=np.bincount(bones[weight>1e-5],minlength=nb)
 active={b:int(cnt) for b,cnt in zip(bn,weighted)}
 nm=n();mo={}
 for i in range(nm):
  key=a.name();panel,kind=r('BB');assert kind in [1,8]
  num=n();assert num>0;mo[key]=num
  for j in range(num):
   ref,*v=r('i3f' if kind==1 else 'iB28f');assert 0<=ref<(count if kind==1 else len(mats)) and np.isfinite(v).all()
 assert set(['まばたき','困る',*'あいうえお','BarSkirtFold','BarLowerPanelFold','BarUpperPanelFold','BarLowerTint'])<=set(mo)
 for _ in range(n()):
  a.name();r('B')
  for j in range(n()):
   kind,ref=r('Bi');assert kind in (0,1) and 0<=ref<(nm if kind else nb)
 bodies=[]
 for i in range(n()):
  label=a.name();ref,group,mask,shape=r('iBHB');data=r('14fB')
  assert 0<=ref<nb and 0<=group<16 and shape==0 and np.isfinite(data).all() and data[0]>0
  assert mask==[0,16,32,0,2,4][group]
  if data[-1]:assert active[bn[ref]]>0 and data[9]>0
  bodies.append((label,group,mask,np.array(data[3:6]),data[0]))
 inter=[]
 for label,g,mask,q,rad in bodies:
  for b,g2,mask2,q2,rad2 in bodies:
   if g<g2 and mask&(1<<g2) and mask2&(1<<g) and np.linalg.norm(q-q2)<rad+rad2:inter.append([label,b,round(float((rad+rad2-np.linalg.norm(q-q2))*80),3)])
 nj=n()
 for i in range(nj):
  key=a.name();kind,x,y=r('Bii');assert kind==0 and 0<=x<len(bodies) and 0<=y<len(bodies) and x!=y
  assert np.isfinite(r('24f')).all()
 assert a.i==len(a.raw) and nj==28 and len(bodies)==41
 eye=weighted[[bn.index(k+'目') for k in '左右']]
 fingers=[(b,n) for b,n in active.items() if '指' in b]
 assert min(eye)>0 and len(fingers)==30 and min(v for k,v in fingers)>0
 info=dict(file=path.name,name=name,sha256=hashlib.sha256(a.raw).hexdigest(),vertices=count,triangles=len(f),materials=len(mats),textures=tex,bones=nb,ik=ik,morphs=mo,rigid_bodies=len(bodies),joints=nj,weight_error=float(err),normal_unit_error=float(abs(np.linalg.norm(normal,axis=1)-1).max()),influences=[int(x) for x in np.bincount((weight>0).sum(1),minlength=5)],eye_vertices=eye.tolist(),finger_min=min(v for k,v in fingers),active_pairs_start_penetration_mm=inter,zero_area=int((area==0).sum()),min_area=float(area.min()),zero_uv=int((uvarea==0).sum()),uv_bounds=[float(uv.min()),float(uv.max())],unwelded_boundary_edges=int((h==1).sum()),nonmanifold_index_edges=int((h>2).sum()),materials_to_check={k:v for k,v in mats.items() if v['zero_area'] or v['zero_uv']},unweighted_bones=[k for k in active if not active[k]])
 # Round-trip the resting head and ponytail landmarks from the serialized PMX.
 from scipy.spatial import cKDTree
 head=np.load(ROOT/folder.name/'assembly/head.npz')
 v=head['vert'];g=head['g'];used=np.unique(head['f'])
 ids=cKDTree(p).query(v[used][:,[0,2,1]]*170/8/954)[1]
 restored=np.zeros_like(v);restored[used]=p[ids][:,[0,2,1]]*80.
 info['rest_head_error_mm']=float(np.max(np.linalg.norm(restored[used]-v[used]*1700/954,axis=1)))
 assert info['rest_head_error_mm']<.001
 if folder.name=='Gem':
  q=json.loads((ROOT/'Gem/head/qa/hair-length.json').read_text())
  mask=np.isin(g[used],q['ponytail_islands'])
  def center(z):return .5*(z.min()+z.max())
  eye=float(np.mean([center(restored[used[g[used]==j],2]) for j in (8,39)]))
  lengths=[float(eye-restored[used[mask&(sign*v[used,0]>0)],2].min()) for sign in (-1,1)]
  info['iris_proxy_to_tip_mm']=lengths
  info['extension_vs_first_drawing_mm']=[x-q['initial_reference_mm'] for x in lengths]
  assert max(abs(x-50) for x in info['extension_vs_first_drawing_mm'])<.001
 return info
if __name__=='__main__':
 result={}
 for who in ('Gem','GPT','Clo'):
  row=result[who]=audit(ROOT/'rig/output'/who)
  print(who,{k:v for k,v in row.items() if k in ('vertices','weight_error','normal_unit_error','zero_area','zero_uv','finger_min','active_pairs_start_penetration_mm','unweighted_bones','nonmanifold_index_edges')})
 out=ROOT/'rig/qa/pmx-check.json';out.parent.mkdir(exist_ok=True,parents=True)
 out.write_text(json.dumps(result,ensure_ascii=False,indent=2))
 assert all(x['zero_area']==0 and x['zero_uv']==0 and x['nonmanifold_index_edges']==0 and x['normal_unit_error']<1e-4 and not x['active_pairs_start_penetration_mm'] for x in result.values())
