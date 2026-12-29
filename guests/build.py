"""Two Tripo P1 parts into a single light PMX. Head geometry is rigid and unchanged."""
import xatlas,sys,os,subprocess
from measure import *
from transfer import transfer,save,pack,txt,parse,json,hashlib
from scipy.spatial.transform import Rotation
os.chdir(Path(__file__).resolve().parent)
ids=['mannequin','gold-sweep','silver-suit','round-glasses','black-jacket']
def norm(n):
 return n/np.maximum(1e-10,np.linalg.norm(n,axis=1)[:,None])
def normals(p,f,n):
 bad=np.linalg.norm(n,axis=1)<.1
 if bad.any():
  mesh=tm.Trimesh(p,f,process=False)
  n[bad]=mesh.vertex_normals[bad]
  for k in np.where(np.linalg.norm(n,axis=1)<.1)[0]:
   n[k]=mesh.face_normals[(f==k).any(1)][0]
 return norm(n)
def materials(parts):
 buf=pack('i',1)+txt('face.png')+pack('i',len(parts))
 for name,count in parts:
  buf+=txt(name)+txt(name)+pack('4f3ff3fB4ff',1,1,1,1,0,0,0,1,.48,.48,.48,0x0f,0,0,0,1,0)+pack('bbBBb',0,-1,0,1,0)+txt('')+pack('i',count*3)
 return buf
def section(p,x):
 q=p[(abs(abs(p[:,0])-x)<.20)&(p[:,1]>11.2)]
 return np.r_[x,center(q)[1:]]
def fit_sleeves(p,n,d):
 # Minimal rest angle about the shoulder, no independent axis/limb scaling.
 joints=np.abs(np.array([d['bones'][k]['xyz'] for k in (5,10,15)]))
 shoulder=joints[0]
 orig=np.array([section(p,x) for x in joints[1:,0]])
 ray=orig[:,:2]-shoulder[:2]
 dest=joints[1:,:2]-shoulder[:2]
 angle=np.arctan2(np.sum(ray[:,0]*dest[:,1]-dest[:,0]*ray[:,1]),np.sum(ray*dest))
 angle=float(np.clip(angle,-.135,.135))
 a=(np.abs(p[:,0])-1.98)/1.25;t=np.clip(a,0,1);t=t*t*(3-2*t)
 ax=t*angle*np.sign(p[:,0]);pivot=np.tile(shoulder,(len(p),1));pivot[:,0]*=np.sign(p[:,0])
 R=Rotation.from_rotvec(np.c_[ax*0,ax*0,ax]);pos=R.apply(p-pivot)+pivot
 actual=np.array([section(pos,x) for x in joints[1:,0]])
 return pos,R.apply(n),dict(armDegrees=round(np.degrees(angle),4),elbowWristBefore=np.linalg.norm(orig-joints[1:],axis=1).tolist(),elbowWristAfter=np.linalg.norm(actual-joints[1:],axis=1).tolist())
def join(id):
 h,hf,hn=read(id+'-head');b,bf,bn=read(id+'-body')
 # The public build needs only Jensen's published skeleton and per-vertex bindings.
 ref=parse(Path('../models/Jensen/body.pmx').read_bytes())
 donor_dir=os.environ.get('PMX_DONOR_DIR')
 table=Path('bindings')/(id+'.npz')
 if donor_dir:
  d=parse((Path(donor_dir)/(id+'.pmx')).read_bytes())
  assert d['rawBones']==ref['rawBones'] and d['tail']==ref['tail']
  top=d['p'][:,1].max()
 else:
  d=ref
  with np.load(table,allow_pickle=False) as binding:
   d['head']=binding['header'].tobytes()
   top=binding['top'][()]
   w=binding['weights']
   assert str(binding['bone_sha'])==hashlib.sha256(d['rawBones']).hexdigest()
   assert str(binding['mesh_sha'])==hashlib.sha256(Path('raw/'+id+'-body.glb').read_bytes()).hexdigest()
   assert w.shape==(len(b),len(d['bones']))
 n1=normals(h,hf,hn);n2=normals(b,bf,bn)
 # Keep a set of undeformed projection coordinates separate from the PMX mesh.
 raw=np.vstack((h,b));rawnorm=np.vstack((n1,n2))
 nb=19.1
 body=b*nb
 bp,bnorm,fit=fit_sleeves(body,n2,d)
 neck=center(bp[bp[:,1]>nb-.39])
 hy=nb-.49
 hs=float(top-hy)
 # Fit only the receiving neck tip into the hollow at the nape, using the stock collar.
 lift,dz,offset={
  'mannequin':(.69,.26,.20),'silver-suit':(.34,.18,.24),
  'gold-sweep':(.30,.18,.25),'round-glasses':(.36,.16,.25),'black-jacket':(.36,.17,.19)
 }[id]
 shift=np.array([neck[0],hy,neck[2]-offset])
 throat=body[:,1]-.235*(body[:,2]-neck[2])
 cap=np.clip((throat-18.56)/.36,0,1)
 cap=cap*cap*(3-2*cap)
 bp[:,0]-=(bp[:,0]-neck[0])*.14*cap
 bp[:,1]+=lift*cap
 bp[:,2]-=dz*cap
 fit.update(neckTipLift=lift,neckTipForward=dz,neckTipVertices=int((cap>0).sum()))
 bnorm[cap>0]=normals(bp,bf,tm.Trimesh(bp,bf,process=False).vertex_normals.copy())[cap>0]
 hp=h*hs+shift
 p=np.vstack((hp,bp));n=np.vstack((n1,bnorm))
 f=np.vstack((hf,bf+len(h))).astype(np.uint32)
 assert abs(np.ptp(hp[:,0])/np.ptp(h[:,0])-hs)<1.e-6
 assert np.isfinite(p).all() and np.all(np.linalg.norm(n,axis=1)>.95)
 if donor_dir:
  w,_=transfer(d,bp)
  table.parent.mkdir(exist_ok=True)
  np.savez_compressed(table,weights=w,top=top,header=np.frombuffer(d['head'],dtype='u1'),
                      bone_sha=hashlib.sha256(d['rawBones']).hexdigest(),
                      mesh_sha=hashlib.sha256(Path('raw/'+id+'-body.glb').read_bytes()).hexdigest())
 for s,st,leg in [(-1,4,63),(1,31,69)]:
  sel=bp[:,0]*s>2.85
  w[sel,:st]=0;w[sel,st+27:]=0
  w[sel&(w.sum(1)<1.e-6),st+11]=1
  sel=(bp[:,0]*s>0)&(bp[:,1]<10.20)
  w[sel,:leg]=0;w[sel,leg+4:]=0
  w[sel&(w.sum(1)<1.e-6),leg]=1
 necktip=bp[:,1]>18.27
 t=np.clip((bp[necktip,1]-18.30)/.74,0,1)
 w[necktip]=0;w[necktip,58]=1-t;w[necktip,59]=t
 w/=w.sum(1)[:,None]
 wh=np.zeros((len(h),73));wh[:,59]=1
 w=np.vstack([wh,w])
 # Give the independent head more texture density, never change the geometry for this.
 atlas=xatlas.Atlas();v=p.copy();v[:len(h)]=h*(hs*2.67)+[0,24,0]
 atlas.add_mesh(v.astype('f'),f)
 packopt=xatlas.PackOptions();packopt.resolution=1024;packopt.padding=3;packopt.bilinear=True
 cho=xatlas.ChartOptions();cho.max_iterations=2
 atlas.generate(chart_options=cho,pack_options=packopt)
 vm,F,uv=atlas[0]
 assert np.array_equal(vm[F],f)
 assert np.isfinite(uv).all() and uv.min()>=0 and uv.max()<=1
 def wind(v,F,n):
  a,b,c=v[F].transpose(1,0,2);return np.median(np.einsum('ij,ij->i',np.cross(b-a,c-a),n[F].mean(1)))
 if wind(p[vm],F,n[vm])*wind(d['p'],d['f'],d['attr'][:,:3])<0:F=F[:,::-1]
 out=Path('build')/id;out.mkdir(exist_ok=True,parents=True)
 # Rebuilds can keep the approved texture layout even when xatlas packs differently.
 layout={}
 if os.environ.get('PMX_REUSE_UV')=='1':
  previous=parse((out/'body.pmx').read_bytes())
  bridge=json.loads(Path('verification.json').read_bytes())[id]['neckBridge']
  layout['releaseUV']=dict(faces=previous['f'][:-bridge['addedFaces']].tolist(),
                          attr=previous['attr'].tolist(),rect=bridge['uvRect'])
 report=save(out/'body.pmx',d,p[vm],np.c_[n[vm],uv],F,w[vm],materials([('Head',len(hf)),('Body',len(bf))]))
 got=parse((out/'body.pmx').read_bytes())
 assert got['bones']==d['bones'] and got['tex']==['face.png'] and got['weights'][vm<len(h),59].min()>.99999
 assert np.allclose(got['p'],p[vm],atol=1.e-5)
 report.update(fit,materials=got['materials'],height=float(np.ptp(p[:,1])),inputFaces=[len(hf),len(bf)],inputVertices=[len(h),len(b)],rawGLBsha256=[hashlib.sha256(Path('raw/'+id+'-'+s+'.glb').read_bytes()).hexdigest() for s in ['head','body']],neckCenter=neck.tolist(),headTranslation=shift.tolist(),headHeight=hs,bodyHeight=nb,uvCoverageEstimate=atlas.utilization,uvCharts=atlas.chart_count,uvSeamCopies=len(vm)-len(p))
 cache=Path('cache');cache.mkdir(exist_ok=True)
 (cache/(id+'.json')).write_text(json.dumps(dict(**layout,p=raw[vm].tolist(),n=rawnorm[vm].tolist(),f=F.tolist(),uv=uv.tolist(),g=(vm>=len(h)).astype(int).tolist())))
 (cache/(id+'-qa.json')).write_text(json.dumps(report,indent=2))
 print(id,len(f),len(vm),fit,flush=True)
if __name__=='__main__':
 for id in sys.argv[1:] or ids:join(id)
