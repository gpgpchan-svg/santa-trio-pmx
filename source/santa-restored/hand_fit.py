"""Transfer the validated hand and finger rig as a rigid unit in each wrist frame."""
import json
from pathlib import Path
import numpy as np
from skeleton import B,who,PROJECT
from surface import normals,tex
def unit(a):return a/np.linalg.norm(a)
def basis(a,b):
 x=unit(a);z=unit(np.cross(x,b));return np.stack([x,unit(np.cross(z,x)),z])
def transform(parts):
 src=PROJECT/'GPT/body/raw';ref=np.load(src/'geo.npz')
 org={k:(pa,np.array(p,float)) for k,pa,p in json.loads((src/'geo.json').read_text())['bones']}
 assert list(B)==list(org)
 # Gem's hand is fused into the trim. Exchange the complete end, keeping the original sleeve.
 # Clo has independent, intact cuffs.
 swap=[('Santa.Hands',13,4)]
 if who=='Gem':swap.append(('Santa.GlovesTrim',12,1))
 P={i:ref['p'+str(i)].copy() for _,i,_ in swap}
 stats=[]
 for sign,side in [(1.,'左'),(-1.,'右')]:
  wr=B[side+'手首'][1];el=B[side+'ひじ'][1];base=org[side+'手首'][1]
  nb=basis(wr-el,np.array([0.,1.,0.]))
  matrix=basis([sign,0.,0.],[0.,1.,0.]).T@nb
  assert abs(np.linalg.det(matrix)-1)<1e-8
  def pos(p):return (p-base)@matrix+wr
  keys=[k for k in org if k.startswith(side) and '指' in k]
  def fan(source):
   def axis(n):return unit(source[side+n+'3'][1]-source[side+n+'1'][1])
   return float(np.degrees(np.arccos(axis('人指')@axis('小指'))))
  def roll(source):
   d=unit(source[side+'小指1'][1]-source[side+'人指1'][1])
   return float(np.degrees(np.arcsin(abs(nb[2]@d))))
  previous=[roll(B),fan(B)]
  for k in keys:B[k]=(B[k][0],pos(org[k][1]))
  for _,i,_ in swap:
   x=P[i][:,0]*sign>0;P[i][x]=pos(P[i][x])
  err=max(abs(np.linalg.norm(B[k][1]-B[B[k][0]][1])-np.linalg.norm(org[k][1]-org[org[k][0]][1])) for k in keys)
  stats.append({'side':side,'source':'GPT hand #13 + finger rig','parts':[i for _,i,_ in swap],'palm_roll_deg':[previous[0],roll(B)],'knuckle_fan_deg':[previous[1],fan(B)],'finger_bones':len(keys),'max_bone_length_error_mm':float(err*1700/954)})
  assert len(keys)==15 and err<1.e-8
 for name,i,swatch in swap:
  q=next(p for p in parts if p['name']==name)
  f=ref['f'+str(i)];q.update(p=P[i],f=f,w=ref['w'+str(i)],n=normals(P[i],f),uv=tex(ref['p'+str(i)],swatch))
 Path('qa/'+who+'-hands.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2))
