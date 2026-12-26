"""Read only component counts and dimensionless feature relationships in local reference PMXs."""
from pathlib import Path
import struct, re, numpy as np,json
def data(file):
 b=file.read_bytes();i=0
 def take(n):
  nonlocal i
  t=b[i:i+n];i+=n;return t
 def f(fmt):return struct.unpack('<'+fmt,take(struct.calcsize('<'+fmt)))
 def n():return f('i')[0]
 def s():return take(n()).decode('utf-8' if enc else 'utf-16-le',errors='replace')
 def nm():label=s();s();return label
 _,ver,_,enc,add,iv,it,im,ib,ig,ir=f('4sf9B')
 nm();nm()
 v=[]
 for _ in range(n()):
  v.append(f('3f'));take(20+add*16);kind=f('B')[0];take([ib,2*ib+4,4*ib+16,2*ib+40,4*ib+16][kind]+4)
 v=np.array(v)
 F=np.frombuffer(take(iv*n()),dtype='<u'+str(iv)).reshape(-1,3)
 tex=[s() for _ in range(n())];mats={};l=0
 for _ in range(n()):
  name=nm();take(65);k=int.from_bytes(take(it),'little',signed=True);take(it+1);take(1 if f('B')[0] else it);s();j=l+n()//3
  mats[name]=np.unique(F[l:j]);l=j
 for _ in range(n()):
  nm();take(12+ib+4);flag=f('H')[0];take(ib if flag&1 else 12)
  if flag&0x300:take(ib+4)
  if flag&1024:take(12)
  if flag&2048:take(24)
  if flag&8192:take(4)
  if flag&32:
   take(ib+8)
   for __ in range(n()):
    take(ib)
    if take(1)==b'\1':take(24)
 shapes={}
 for _ in range(n()):
  name=nm();panel,kind=f('BB');count=n()
  if kind==1:
   a=np.frombuffer(take(count*(iv+12)),dtype=[('ix','<u'+str(iv)),('delta','<f4',3)])
   shapes[name]=a
  else:take(count*{0:ig+4,2:ib+28,3:iv+16,4:iv+16,5:iv+16,6:iv+16,7:iv+16,8:im+113,9:ig+4,10:ir+25}[kind])
 return v,F,mats,shapes
if __name__=='__main__':
 folder=Path('sandbox-bar/resources/res/local_models/PMX_Charactor/명조')
 for file in folder.glob('*/*.pmx'):
  if 'Santa' in file.name:continue
  v,F,mat,morph=data(file)
  print(file.stem,len(v),len(mat),'|',','.join(key for key in mat if re.search('口|舌|歯|齿|牙|嘴|tong|teeth|mouth|脸|顔|face|唇',key,re.I))[:250])
  print('vowels',[(k,len(morph[k])) for k in 'あいうえお' if k in morph],list(morph)[:4])
  if 'あ' in morph:print('active',sorted([(len(np.intersect1d(val,morph['あ']['ix'])),key) for key,val in mat.items()],reverse=True)[:6])
