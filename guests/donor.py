import struct, numpy as np
from pathlib import Path
def parse(b):
 assert b[9:17]==bytes([0,0,2,1,1,1,1,1])
 i=17
 def read(fmt):
  nonlocal i
  res=struct.unpack_from('<'+fmt,b,i);i+=struct.calcsize('<'+fmt)
  return res if len(res)>1 else res[0]
 def t():
  nonlocal i
  n=read('i');i+=n
  return b[i-n:i].decode('utf-16-le')
 names=[t() for _ in range(4)]
 start=i;n=read('i');pos=[];wt=[];attrs=[];types=[]
 for j in range(n):
  pos.append(read('3f'));attrs.append(read('5f'));w=read('B');types.append(w)
  if w==0: ids,weights=[read('b')],[1.]
  elif w==1 or w==3:
   ids=read('bb');t1=read('f');weights=[t1,1-t1]
   if w==3:i+=36
  elif w in (2,4):ids=read('4b');weights=read('4f')
  else:raise ValueError(w)
  wt.append((ids,weights));i+=4
 f=read('i');faces=np.frombuffer(b,dtype='<u2',count=f,offset=i).reshape(-1,3);i+=f*2;mat_start=i
 tex=[t() for _ in range(read('i'))];mats=[]
 for j in range(read('i')):
  name=t();t();dif=read('4f');i+=49
  tx,sp,mode,shared,toon=read('bbBBb');t();nf=read('i')
  mats.append([name,tx,round(dif[-1],1),nf//3])
 bone_start=i;bones=[]
 for j in range(read('i')):
  name=t();en=t();xyz=read('3f');par=read('b');layer=read('i');fl=read('H')
  i+=1 if fl&1 else 12
  if fl&0x300: i+=5
  if fl&0x400: i+=12
  if fl&0x800: i+=24
  if fl&0x2000: i+=4
  if fl&32:
   i+=9
   for link in range(read('i')):
    i+=1
    if read('B'): i+=24
  bones.append(dict(id=j,name=name,en=en,xyz=xyz,parent=par))

 end=i;weights=np.zeros((n,len(bones)),float)
 for j,(ids,vals) in enumerate(wt):
  for k,v in zip(ids,vals):
   if abs(v)<1e-8:continue
   assert 0<=k<len(bones) and v>=-1e-7
   weights[j,k]+=v
 assert np.max(abs(weights.sum(1)-1))<1e-5 and faces.max()<n and sum(x[-1] for x in mats)==len(faces)
 return dict(name=names[0],p=np.array(pos),attr=np.array(attrs),weights=weights,f=faces,materials=mats,tex=tex,
  bones=bones,rawBones=b[bone_start:end],rawMats=b[mat_start:bone_start],tail=b[end:],head=b[:start],types=types)
