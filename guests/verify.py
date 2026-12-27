"""Validate model pairs, export a static two-node GLB and run the per-file budget checks."""
from pathlib import Path
import os,sys,zipfile,json,hashlib,struct
from donor import parse,np
import trimesh as tm
from measure import read
from scipy.spatial import cKDTree
from PIL import Image
os.chdir(Path(__file__).resolve().parent)
cast={'mannequin':'샘 올트먼','gold-sweep':'도널드 트럼프','silver-suit':'빌 클린턴','round-glasses':'빌 게이츠','black-jacket':'일론 머스크'}
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def staticglb(a,tex,out):
 # glTF uses a reflection of the PMX coordinate system, +Z forward. All parts share one PNG.
 p=(a['p']*[1,1,-1]/a['p'][:,1].max()).astype('<f4')
 n=(a['attr'][:,:3]*[1,1,-1]).astype('<f4')
 uv=a['attr'][:,3:].astype('<f4')
 data=bytearray();views=[];accessors=[];meshes=[];nodes=[]
 def write(buf,target=None):
  view=dict(buffer=0,byteOffset=len(data),byteLength=len(buf))
  if target:view['target']=target
  views.append(view);data.extend(buf);data.extend(bytes(-len(data)%4))
  return len(views)-1
 def array(q,ty):
  index=q.dtype==np.uint16
  acc=dict(bufferView=write(q.tobytes(),34963 if index else 34962),componentType=5123 if index else 5126,count=len(q),type=ty)
  if not index:acc.update(min=q.min(0).tolist(),max=q.max(0).tolist())
  accessors.append(acc);return len(accessors)-1
 start=0
 for name,_,__,count in a['materials']:
  f=a['f'][start:start+count].copy();start+=count
  v=p[f];m=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0])
  if np.median((m*n[f].mean(1)).sum(1))<0:f=f[:,::-1]
  inds,inv=np.unique(f.ravel(),return_inverse=True)
  attr=dict(POSITION=array(p[inds],'VEC3'),NORMAL=array(n[inds],'VEC3'),TEXCOORD_0=array(uv[inds],'VEC2'))
  prim=dict(attributes=attr,indices=array(inv.astype('<u2'),'SCALAR'),material=0)
  nodes.append(dict(name=name,mesh=len(meshes)));meshes.append(dict(name=name,primitives=[prim]))
 texview=write(tex)
 meta=dict(asset=dict(version='2.0',generator='Talking Bar / independent Tripo P1 pair'),scene=0,scenes=[dict(nodes=[0,1])],nodes=nodes,meshes=meshes,bufferViews=views,buffers=[dict(byteLength=len(data))],accessors=accessors,images=[dict(bufferView=texview,mimeType='image/png')],textures=[dict(source=0)],materials=[dict(name='1K',doubleSided=True,pbrMetallicRoughness=dict(baseColorTexture=dict(index=0),metallicFactor=0,roughnessFactor=.88))])
 b=json.dumps(meta,separators=(',',':')).encode();b+=b' '*(-len(b)%4)
 out.write_bytes(struct.pack('<4s4I',b'glTF',2,len(b)+len(data)+28,len(b),0x4e4f534a)+b+struct.pack('<II',len(data),0x004e4942)+data)
 scene=tm.load_scene(out,process=False)
 assert len(scene.geometry)==2 and sum(len(v.faces)for v in scene.geometry.values())==len(a['f'])
 assert len(out.read_bytes())<1000000
def neck_qa(view):
 # Measure the central vertical band in the static alpha channel at the chin/neck height.
 with Image.open(view) as pic:
  w,h=pic.size;alpha=np.asarray(pic.getchannel('A'))
  y0=int(h*(.5+(19.88-19.42)/5.30));y1=int(h*(.5+(19.88-18.25)/5.30))
  return int(min((alpha[y0:y1,int(.30*w):int(.70*w)]>128).sum(1)))
def verify(id):
 root=Path('build')/id;pm=root/'body.pmx';tx=root/'face.png'
 d=parse(Path('../models/Jensen/body.pmx').read_bytes());a=parse(pm.read_bytes())
 r=json.load(open('cache/'+id+'-baked.json'));env=json.load(open('preview/'+id+'/engine.json'))
 assert a['rawBones']==d['rawBones'] and a['tail']==d['tail'] and len(a['bones'])==73
 assert a['tex']==['face.png'] and [m[0] for m in a['materials']]==['Head','Body']
 assert a['f'].max()<len(a['p']) and len(a['f'])<=9000
 assert all(np.isfinite(a[k]).all() for k in ('p','attr','weights'))
 assert np.max(abs(np.linalg.norm(a['attr'][:,:3],axis=1)-1))<1e-4
 assert 0<=a['attr'][:,3:].min() and a['attr'][:,3:].max()<=1
 assert np.max(abs(a['weights'].sum(1)-1))<1.e-6 and a['weights'].min()>-1.e-6
 from check_rig import audit_join
 bridge=r['neckBridge']
 assert r['triangles']==sum(r['inputFaces'])-bridge['removedCapFaces']+bridge['addedFaces']
 assert audit_join(a,bridge['addedFaces'])==dict(patchOpenEdges=0,seamWeightMismatch=0.)
 assert r['unweighted']==r['skippedUV']==0
 assert max(r['elbowWristAfter'])<.35
 pts=a['p'][a['f']]
 ar=np.linalg.norm(np.cross(pts[:,1]-pts[:,0],pts[:,2]-pts[:,0]),axis=1)
 r['zeroAreaTriangles']=int((ar<1.e-9).sum())
 assert r['zeroAreaTriangles']==0
 assert Image.open(tx).size==(1024,1024)
 assert r['totalBytes']==pm.stat().st_size+tx.stat().st_size<1000000
 assert env['sharedSkeleton']==[True,True] and env['skeletons']==[73] and env['triangles']==[0]+[m[3] for m in a['materials']] and sum(env['vertices'])==len(a['p'])
 assert all(t['ready'] for t in env['textures']) and any(t['size']=={'width':1024,'height':1024} for t in env['textures'])
 original=read(id+'-head')[0]*r['headHeight']+r['headTranslation']
 got=a['p'][np.unique(a['f'][:r['inputFaces'][0]])]
 H=float(max(cKDTree(got).query(original)[0].max(),cKDTree(original).query(got)[0].max()))
 assert H<.00001
 neck={view:neck_qa(Path('preview')/id/(view+'.png')) for view in ['head','quarter','side']}
 assert min(neck.values())>40
 glb=Path('colored')/(id+'.glb');staticglb(a,tx.read_bytes(),glb)
 r.update(name=cast[id],headSimilarityError=H,neckCentralMinOpaquePixels=neck,GLBbytes=glb.stat().st_size,hashPMX=sha(pm),hashPNG=sha(tx),hashGLB=sha(glb),engine=env)
 return r
if __name__=='__main__':
 Path('colored').mkdir(exist_ok=True)
 report={}
 manifest=json.load(open('manifest.json'))
 assert len(manifest)==10
 for part,metadata in manifest.items():
  assert sha('sheets/'+part+'.png')==metadata['source']
  for side,t in metadata['views'].items():assert sha('inputs/'+part+'/'+side+'.png')==t['sha']
 for actor in sys.argv[1:] or cast:
  r=verify(actor);report[actor]=r;print(actor,r['totalBytes'],r['GLBbytes'],r['neckCentralMinOpaquePixels'],r['headSimilarityError'])
 if len(report)==5:Path('verification.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
