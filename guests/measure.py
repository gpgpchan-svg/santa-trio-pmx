import numpy as np,trimesh as tm
from pathlib import Path
def read(name):
 m=tm.load_scene('raw/'+name+'.glb',process=False).to_geometry()
 p=np.array(m.vertices)*[1,1,-1];p/=p[:,1].max()
 f=m.faces[:,::-1].copy()
 n=m.vertex_normals*[1,1,-1]
 return p,f,n
def center(p):
 return (p.max(0)+p.min(0))/2
def inspect(id):
 b,fb,nb=read(id+'-body');b*=18.8
 h,fh,nh=read(id+'-head');h*=3.55
 print(id,len(fh),len(fb),'h/b width',np.ptp(h[:,0]).round(2),np.ptp(b[:,0]).round(2),'caps',center(b[b[:,1]>18.5]).round(2),center(h[h[:,1]<.45]).round(2))
 for x in [2.02,4.73,6.81]:
  bb=b[(abs(abs(b[:,0])-x)<.19)&(b[:,1]>11.5)]
  if len(bb):print(x,center(bb)[1:].round(2))
 for y in [1.,6.3,11.0]:
  bb=b[(abs(b[:,1]-y)<.33)&(b[:,0]>0)]
  if len(bb):print('leg',y,center(bb)[[0,2]].round(2))
if __name__=='__main__':
 for path in sorted(Path('raw').glob('*-body.glb')):inspect(path.name[:-9])
