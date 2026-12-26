"""Independently recover the indexed triangles in the finished PMX; keep raw, assembly and output comparisons separate."""
from pathlib import Path
from itertools import permutations
from collections import Counter
import numpy as np
from scipy.spatial import cKDTree
import json,os,sys
here=Path(__file__).resolve().parent;os.chdir(here)
root=Path(os.getenv('SANTA_R1',here.parent/'santa-trio')).resolve()
sys.path[:0]=[str(root/'rig'),str(root/'polish')]
from trims import headcut
from verify_rig import Data,audit
scale=170/8/954
mm=1700/954
def parse(folder):
 a=Data(next(folder.glob('*.pmx')))
 r,n=a.read,a.n
 assert r('4sf9B')==(b'PMX ',2.,8,1,0,4,4,4,4,4,4)
 a.name();a.name()
 raw=[];start=[]
 for _ in range(n()):
  start.append(a.i);v=r('8fB');raw.append(v[:8]);a.i+=[4,12,32][v[8]]+4
 start.append(a.i)
 v=np.array(raw)[:,[0,2,1]]/scale
 N=n();F=np.frombuffer(a.raw,dtype='<u4',count=N,offset=a.i).reshape(-1,3)[:,::-1];a.i+=N*4
 tex=[a.string() for _ in range(n())]
 materials={};i=0
 for _ in range(n()):
  name=a.name();r('11f');texture=r('B5fiiBBB')[6];a.string();j=i+n()//3
  materials[name]=F[i:j];i=j
 k=int(materials['Santa.Neck'].max())+1
 return v,materials,(a.raw[start[0]:start[k]],F[:sum(len(f) for f in list(materials.values())[:list(materials).index('Santa.Neck')+1])].tobytes())
def measure(w):
 folder=here/'output'/w
 a=audit(folder);assert a['vertices']<=120000 and a['rest_head_error_mm']<.001
 assert sum(a[k] for k in ('zero_area','zero_uv','nonmanifold_index_edges'))==0
 h=np.load(root/w/'assembly/head.npz')
 p,raw,f,g=[h[k] for k in ('vert','raw','f','g')]
 original_count=len(p)
 if w!='GPT':p,f,g,raw,_,_,_=headcut(h,w=='Gem')
 v,m,body=parse(folder)
 old=root/'polish/output'/w
 out={'sha256':a['sha256'],'vertices':len(v),'layers':{}}
 if old.exists():
  ref=parse(old)[2]
  out['body_through_neck_byte_equal_vertices_indices']=[a==b for a,b in zip(body,ref)]
 tree=cKDTree(p[f].mean(1));matched=[]
 keys={'Upper':'upper','Lower':'lower','Bangs':'strands','Brow':'brow','Eye':'eye'}
 sem=json.loads((here/'qa'/(w+'-semantics.json')).read_text())
 from seam import verify
 lp=out['lip_patch']=json.loads((here/'qa'/(w+'-lips.json')).read_text())
 assert lp['raw_skin_tri']==sem['skin'] and lp['curve_samples']==96 and lp['neutral_seam_error']<.0001 and lp['weld_error']<.0001
 assert len(m['Santa.LipSource'])==lp['preserved_hidden'] and len(m['Santa.Skin.Native'])==lp['trimmed_skin_tri']
 out['pmx_seams']=verify(folder,lp)
 for key,tag in keys.items():
  faces=m['Santa.'+key+'.Native']
  pts=v[faces]
  d,ii=tree.query(pts.mean(1))
  err=np.linalg.norm(pts-p[f[ii]],axis=2)
  actual=float(err.max()*mm)
  diff=float(np.linalg.norm(pts-raw[f[ii]],axis=2).max()*mm)
  out['layers'][key]=dict(triangles=len(faces),source_triangles=len(np.unique(ii)),hat_subtriangles=int((f[ii].max(1)>=original_count).sum()),error_assembly_mm=actual,error_raw_mm=diff)
  assert len(faces)==len(np.unique(ii))==sem[tag],(w,key,len(faces),len(np.unique(ii)),sem[tag])
  assert actual<.001,(w,key,actual)
  if key in ('Upper','Lower','Eye','Brow'):assert diff<.001
  matched.extend(ii)
 assert len(set(matched))==len(matched)
 assert not any(('Lash' in key or 'Liner' in key or 'Eyelid' in key) for key in m)
 x,y,z=raw.T;roi=(z>=848)&(z<=933)&(np.abs(x)<46)&(y<1)
 out['forehead_roi']={'count':int(roi.sum()),'raw_to_assembly_mm':float(np.linalg.norm((raw-p)[roi],axis=1).max()*mm)}
 out['ocular_components']={}
 for ig in {'GPT':[15,62],'Gem':[8,39],'Clo':[8,9,45,46]}[w]:
  faces=f[g[f[:,0]]==ig];q=raw[np.unique(faces)]
  edges=np.sort(np.concatenate([faces[:,[0,1]],faces[:,[1,2]],faces[:,[2,0]]]),axis=1)
  boundary=(np.unique(edges,axis=0,return_counts=True)[1]==1).sum()
  e=q-q.mean(0);normal=np.linalg.svd(e,full_matrices=False)[2][-1]
  out['ocular_components'][str(ig)]=dict(vertices=len(q),faces=len(faces),open_edges=int(boundary),span_xyz_mm=(np.ptp(q,axis=0)*mm).round(3).tolist(),off_plane_extent_mm=round(float(np.ptp(e@normal)*mm),3))
  assert boundary>0
 return out
if __name__=='__main__':
 out={}
 for w in ['GPT','Gem','Clo']:
  o=out[w]=measure(w)
  print(w,o.get('body_through_neck_byte_equal_vertices_indices'),o['forehead_roi'],o['layers']['Upper'],o['layers']['Bangs'])
 Path('qa/source-delta.json').write_text(json.dumps(out,indent=2))
