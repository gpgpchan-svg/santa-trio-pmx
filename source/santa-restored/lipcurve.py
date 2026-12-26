"""Rebuild only the lip region from a sampled elliptical boundary and 96 corresponding curve points.
Keep the old inner triangles in a hidden PMX part. The outside and all eye/hair positions are unchanged."""
import numpy as np
from scipy.sparse import coo_matrix,csgraph
from lipbound import plane,loops
from smile import smooth
from pathlib import Path
import json
sizes={'GPT':33.65,'Gem':31.74,'Clo':36.31}
opening={'あ':(.538,.170,.389),'い':(.554,.090,.43),'う':(.398,.079,.45),'え':(.505,.137,.39),'お':(.349,.173,.39)}
def split_patch(p,w):
 P=p['p'];F=p['f'];s=plane(P,w)
 # Follow the outer connected face through all its triangles. Interior shells do not drive the rim.
 seed=min(loops(P,F,w),key=lambda row:row[0][:,1].mean())[1]
 insideF=F[(s[F]<0).any(1)]
 a=insideF.ravel();b=np.roll(insideF,-1,axis=1).ravel();q=(s[a]<0)&(s[b]<0)
 _,g=csgraph.connected_components(coo_matrix((np.ones(q.sum()),(a[q],b[q])),shape=(len(P),len(P))),directed=False)
 inside=g==g[seed[s[seed]<0][0]]
 assert (s[inside]<0).all()
 remove=inside[F].any(1)
 old=F[remove]
 edges=[];new=[];marks={};patch=[]
 def cut(i,j):
  tag=tuple(sorted([i,j]))
  if tag not in marks:
   marks[tag]=len(P)+len(edges);edges.append(tag)
  return marks[tag]
 for tri in old:
  if inside[tri].all():continue
  poly=[]
  for i,j in zip(tri,np.roll(tri,-1)):
   if not inside[i]:poly.append(i)
   if inside[i]!=inside[j]:poly.append(cut(i,j))
  for j in range(2,len(poly)):new.append([poly[0],poly[j-1],poly[j]])
 i,j=np.array(edges).T
 t=(s[i]/(s[i]-s[j]))[:,None]
 def extend(v):return np.concatenate([v,v[i]+t*(v[j]-v[i])])
 uv=extend(p['uv']);xy=extend(P)
 norm=extend(p['n']);norm/=np.linalg.norm(norm,axis=1)[:,None]
 # The inner cheeks can intersect the cylinder in disconnected, *rear* loops.
 # Joining them to the outer lip would expose triangles of the mouth through the cheeks.
 ix=np.array([marks[tuple(sorted(pair))] for pair in seed])
 assert len(set(ix))==len(seed)
 center=841 if w=='Gem' else 842.14
 theta=np.mod(np.arctan2((xy[ix,2]-center)/10.55,(xy[ix,0]+1.05)/14.8),2*np.pi)
 ids=np.argsort(theta);theta=theta[ids];ix=ix[ids]
 assert np.diff(np.r_[theta,theta[0]+2*np.pi]).max()<.45
 S=np.vstack([F[~remove],np.array(new)])
 subset,idx=np.unique(S.ravel(),return_inverse=True)
 p['f']=idx.reshape(S.shape);p['p']=xy[subset];p['n']=norm[subset];p['uv']=uv[subset];p['w']=extend(p['w'])[subset]
 for k,v in p['morph'].items():p['morph'][k]=extend(v)[subset]
 for k in [*opening,'にこり']:p['morph'][k][:]=0
 return xy[ix],uv[ix],norm[ix],theta,old
def emit(w,parts,add,grid,boneweights,textures):
 from surface import normals
 part=next(a for a in parts if a['name']=='Santa.Skin.Native')
 original=part['p'];uv0=part['uv'];nn=part['n']
 source=part['f'].copy()
 boundary,uv0b,n0,A,old=split_patch(part,w)
 add('Santa.LipSource',original,old,boneweights(original,'頭'),4,uv0,textures.index('Dermis.png'),n=nn,opacity=0.)
 # Attribute the removed region separately from the trimmed outer triangles.
 center=841. if w=='Gem' else 842.14
 L=sizes[w];N=96;T=np.arange(N)*2*np.pi/N
 x=np.cos(T);h=np.sin(T)
 B=np.array([np.interp(T,A,b,period=2*np.pi) for b in boundary.T]).T
 openkeys=[*opening,'にこり']
 def edge(k=None):
  W,H,ratio=opening.get(k,(.491,0.,.50))
  if k=='にこり':W=.552
  O=(k in ('お','う'))
  # A softly rounded aperture with an oval bottom and restrained Cupid's bow.
  u=x*W*L*.5
  top_curve=h*(1.+(.09 if O else .23)*x*x)*(1.-(.0 if O else .22)*x**8)
  low_curve=h*(1.+(.08 if O else .11)*x*x)*(1.-(.0 if O else .18)*x**8)
  z=H*L*np.where(h>0,ratio*top_curve,(1.-ratio)*low_curve)
  bow=(.14*np.exp(-((np.abs(x)-.3)/.21)**2)-.05)
  z+=.17*x*x+bow*(np.maximum(h,0.) if k in opening else .5*np.abs(h))
  z+= (2.42*x*x-.12) if k=='にこり' else (.55*x*x if k=='い' else 0.)
  # Place the rim between the protruding upper lip and the receding lower lip.
  d={'Gem':-26.72,'Clo':-25.50,'GPT':-25.95}[w]
  y=d+(3.32 if w=='Gem' else 3.66)*x*x-(.95*h if k in opening else 0.)
  if k in opening:y+=.22-1.12*float(O)-.48*max(0,(.46-W)/.15)
  return np.c_[u-1.05,y,z+center]
 def blend(k=None):
  e=edge(k);P=[]
  for t in [.118,.24,.39,.54,.69,.79,.855,.92,.966,1.]:
   q=(1.-t)*B+t*e
   # Roll the vermilion towards the recessed mouth rim.
   q[:,1]-=(.51+1.29*np.maximum(h,0)+.43*np.maximum(-h,0))*np.sin(t*np.pi)**1.4
   q[:,1]-=(1.05*np.maximum(h,0)+.64*np.maximum(-h,0))*np.exp(-((t-.867)/.087)**2)*(1. if t<1 else 0.)
   P.append(q)
  return np.vstack([boundary,*P])
 def stitch(a,b,start,nextid):
  i=j=0;n=len(a);m=len(b);f=[]
  while i<n or j<m:
   p=start+i%n;q=nextid+j%m
   ra=a[(i+1)%n]+2*np.pi*((i+1)//n) if i<n else np.inf
   rb=b[(j+1)%m]+2*np.pi*((j+1)//m) if j<m else np.inf
   if ra<=rb:
    f.append([p,start+(i+1)%n,q]);i+=1
   else:
    f.append([p,nextid+(j+1)%m,q]);j+=1
  return f
 P=blend();f=stitch(A,T,0,len(A))
 for j in range(9):f+=stitch(T,T,len(A)+j*N,len(A)+(j+1)*N)
 f=np.array(f)
 x0,y0,z0=P.T
 uv=np.c_[512+(x0+1.05)*9,(931.-z0)*9]/1024
 uv[:len(A)]=uv0b
 # Keep the inner lip paint on the rim when widening it for a vowel.
 n=normals(P,f);n[:len(A)]=n0
 faces=normals(P,f)
 if np.mean(faces[:,1])>0:f=f[:,::-1];n[len(A):]*=-1
 morph={k:blend(k)-P for k in openkeys}
 # Inherit the facial morph at the outer lip boundary. Feather it into the two
 # adjacent loops so the cheek and lip stay welded, even with a smiling squint.
 from scipy.spatial import cKDTree
 dist,near=cKDTree(part['p']).query(boundary)
 assert max(dist)<1e-7
 for key in ['笑い','まばたき']:
  drift=part['morph'][key][near]
  if not np.any(drift):continue
  correction=np.zeros_like(P)
  correction[:len(A)]=drift
  delta=np.array([np.interp(T,A,b,period=2*np.pi) for b in drift.T]).T
  for row,strength in enumerate([.73,.41,.18,.05]):
   correction[len(A)+row*N:len(A)+(row+1)*N]=delta*strength
  morph[key]=correction
 add('Santa.Lips',P,f,boneweights(P,'頭'),4,uv,textures.index('Dermis.png'),morph,n)
 # A common seam, identical in each pose, joins the lips to the inner cheeks.
 def sleeve(k=None):
  v=edge(k);rows=[]
  for t in [0.,.045,.13,.27,.44,.69,1.]:
   q=v.copy()
   q[:,0]=(1-t)*(v[:,0]+1.05)+t*9.25*x-1.05
   q[:,1]=v[:,1]*(1-t)-11.2*t
   q[:,2]=(v[:,2]-center)*(1.-t*.62)+center+t*h*6.35
   rows.append(q)
  return np.vstack(rows)
 S=sleeve();sf=np.array(sum([stitch(T,T,j*N,(j+1)*N) for j in range(6)],[]))
 UV=np.vstack([np.c_[270+x*(216.-89*t),435+h*(59-21*t)]/1024 for t in np.linspace(0,1,7)])
 mm={k:sleeve(k)-S for k in openkeys}
 add('Santa.CheeksInner',S,sf,boneweights(S,'頭'),14,UV,textures.index('Ocular.png'),mm)
 info={'raw_skin_tri':len(source),'preserved_hidden':len(old),'trimmed_skin_tri':len(part['f']),'original_boundary_vertices':len(A),'curve_samples':N,'weld_error':max(float(np.max(abs(mm[k][:N]-morph[k][-N:]))) for k in openkeys),'neutral_seam_error':float(abs(S[:N]-P[-N:]).max())}
 Path('qa/'+w+'-lips.json').write_text(json.dumps(info,indent=2))
 return center
