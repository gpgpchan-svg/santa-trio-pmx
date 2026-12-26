"""Change only the alpha field of the named PMX 2.0 material, leave all texels, vertices and morphs untouched."""
from pathlib import Path
import os,sys,struct,json,shutil,hashlib
from audit_final import Data,audit,here
def offsets(path):
 a=Data(path);r,n=a.read,a.n
 assert r('4sf9B')==(b'PMX ',2.,8,1,0,4,4,4,4,4,4)
 a.name();a.name()
 for _ in range(n()):
  t=r('8fB')[8];a.i+=[4,12,32][t]+4
 size=n();a.i+=4*size
 for _ in range(n()):a.string()
 lookup={}
 for _ in range(n()):
  name=a.name();lookup[name]=a.i+12;r('11f');r('B5fiiBBB');a.string();n()
 return lookup
def change(source,dest,upper=1.,brow=1.):
 positions=offsets(source)
 data=bytearray(source.read_bytes());updates={}
 for name,alpha in [('Santa.Upper.Native',upper),('Santa.Brow.Native',brow)]:
  assert 0<=alpha<=1
  pos=positions[name];old=struct.unpack_from('<f',data,pos)[0]
  if abs(old-alpha)>1e-6:
   struct.pack_into('<f',data,pos,alpha)
   updates[name]={'from':old,'to':round(struct.unpack_from('<f',data,pos)[0],4),'offset':pos}
 dest.parent.mkdir(exist_ok=True,parents=True);dest.write_bytes(data)
 return {'sha256':hashlib.sha256(data).hexdigest(),'updates':updates}
if __name__=='__main__':
 for tag,upper,brow in [('L92',.92,1),('L85',.85,1),('B92',1,.92),('LB92',.92,.92)]:
  info={}
  for w in ['GPT','Gem','Clo']:
   orig=here/'output'/w
   dest=here/'variants'/tag/w;dest.mkdir(exist_ok=True,parents=True)
   src=next(orig.glob('*.pmx'))
   for png in orig.glob('*.png'):
    if not (dest/png.name).exists():os.link(png,dest/png.name)
   info[w]=change(src,dest/src.name,upper=upper,brow=brow)
  (here/'qa'/(tag+'-changes.json')).write_text(json.dumps(info,indent=2))
