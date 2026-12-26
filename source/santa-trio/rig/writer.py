"""Write portable PMX 2.0 from the prepared, seam-split geometry."""
from skeleton import *
import struct
def pm(a):return np.asarray(a)[...,[0,2,1]]*S
bn=list(B)
chars={'GPT':'산타 지피짱','Gem':'산타 잼짱','Clo':'산타 클짱'}
def save(dest,parts,textures):
 P=np.vstack([pm(p['p']) for p in parts]);W=np.vstack([p['w'] for p in parts]);N=np.vstack([p['n'][:,[0,2,1]] for p in parts]);UV=np.vstack([p['uv'] for p in parts])
 assert np.isfinite(P).all() and np.isfinite(N).all() and np.isfinite(UV).all() and np.isfinite(W).all()
 assert np.max(abs(W.sum(1)-1))<1e-6 and W.min()>=0 and np.max((W>1e-7).sum(1))<=4
 assert UV.min()>=0 and UV.max()<=1
 F=[];morphs={};verts=0
 for p in parts:
  F.append(p['f'][:,::-1]+verts)
  for key,v in p['morph'].items():
   ids=np.flatnonzero(np.linalg.norm(v,axis=1)>.0001)
   if len(ids):morphs.setdefault(key,[]).extend(zip(ids+verts,pm(v[ids])))
  verts+=len(p['p'])
 G=dict(textures=textures,bones=[(k,*v) for k,v in B.items()])
 O=parts
 data=bytearray()
 def w(fmt,*a):data.extend(struct.pack('<'+fmt,*a))
 def s(n):
  b=n.encode('utf8');w('i',len(b));data.extend(b)
 def pair(n):s(n);s(n)
 def vec(a):w('3f',*a)
 def count(x):w('i',len(x))
 def bi(name):return bn.index(name) if name else -1
 w('4sf9B',b'PMX ',2.,8,1,0,4,4,4,4,4,4)
 pair(chars[who]+' | Winter Bar');pair('Santa R1 / Talking Bar / fitting test / 30 fps')
 count(P)
 for p,n,u,r in zip(P,N,UV,W):
  vec(p);vec(n);w('2f',*u);ix=np.where(r>1e-7)[0];wt=r[ix]/r[ix].sum()
  if len(ix)==1:w('Bi',0,*ix)
  elif len(ix)==2:w('Biif',1,*ix,wt[0])
  else:
   assert 2<len(ix)<=4
   w('B4i4f',2,*np.pad(ix,(0,4-len(ix))),*np.pad(wt,(0,4-len(ix))))
  w('f',1)
 w('i',sum(f.size for f in F))
 for f in F:data.extend(f.astype('<i4').tobytes())
 count(G['textures'])
 for name in G['textures']:s(name)
 count(O)
 for o in O:
  pair(o['name']);vec(o.get('tint',[.99]*3));w('f',o['opacity']);vec([.02]*3);w('f',15);vec([.61]*3)
  w('B5fiiBBB',1,0,0,0,1,0,o['tex'],-1,0,1,0);s('');w('i',len(o['f'])*3)
 count(bn)
 for name,pa,pt in G['bones']:
  pair(name);vec(pm(pt));w('iiH',bi(pa),int(name in IK or name in APPEND),0x1a|(256 if name in APPEND else 0)|(32 if name in IK else 0)|(4 if name in bn[:3] or name in IK else 0))
  nxt=next((b[2] for b in G['bones'] if b[1]==name),None)
  vec((pm(nxt)-pm(pt)) if nxt is not None else [0,.38,0])
  if name in APPEND:w('if',bi(APPEND[name]),1.)
  if name in IK:
   target,chain=IK[name];w('iif',bi(target),40,.35);count(chain)
   for link in chain:
    limit=link.endswith('ひざ');w('iB',bi(link),limit)
    if limit:w('6f',-np.pi,0,0,-.002,0,0)
 material_morphs={'BarLowerTint':[i for i,p in enumerate(O) if p['name']=='BarLowerPanel:Base'],'BarUpperPanelFold':[i for i,p in enumerate(O) if p['name'].startswith('BarLapPillowCover:')]}
 count(morphs.keys()|material_morphs.keys())
 for key,li in morphs.items():
  pair(key);w('BB',3 if key in 'あいうえお' else 2 if key=='まばたき' else 1 if key=='困る' else 4,1);count(li)
  for i,v in li:w('i',i);vec(v)
 for key,li in material_morphs.items():
  pair(key);w('BB',4,8);count(li)
  for i in li:w('iB28f',i,0,*([1]*3+[0]+[1]*24))
 w('i',3)
 for name,ids,special in [('Root',[0],1),('表情',range(len(morphs)+len(material_morphs)),1),('Rig',range(1,len(bn)),0)]:
  pair(name);w('B',special);count(ids)
  for i in ids:w('Bi',name=='表情',i)
 count(RB)
 for name,key,pt,r,g,mask,mass,typ in RB:
  pair(name);w('iBHB',bi(key),g,mask,0);vec([S*r,0,0]);vec(pm(pt));vec([0]*3)
  w('5fB',mass,.79,.86,0,.32,typ)
 count(J)
 for name,a,b,axis,lim,stiff in J:
  pair(name);w('Bii',0,a,b);vec(pm(axis));vec([0]*3);vec([0]*3);vec([0]*3);vec(-np.asarray(lim));vec(lim);vec([0]*3);vec([stiff]*3)
 file=dest/(who+'-Bar-R1.pmx')
 assert len(P)<=120000
 file.write_bytes(data)
 info=dict(actor=who,name=chars[who],file=file.name,vertices=len(P),triangles=sum(map(len,F)),materials={p['name']:len(p['f']) for p in parts},bones=len(B),morphs={k:len(v) for k,v in {**morphs,**material_morphs}.items()},bodies=len(RB),joints=len(J),ik=IK,weight_sum_max_error=float(abs(W.sum(1)-1).max()),uv_bounds=[float(UV.min()),float(UV.max())],weighted_vertices={n:int((W[:,j]>1e-5).sum()) for j,n in enumerate(B)},textures=textures)
 print(who,info['vertices'],info['triangles'],len(parts),'materials',len(morphs),'vertex morphs')
 (dest/'rig.json').write_text(json.dumps(info,ensure_ascii=False,indent=2))
