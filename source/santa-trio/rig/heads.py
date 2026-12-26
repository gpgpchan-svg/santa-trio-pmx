from surface import *
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import map_coordinates
gem=who=='Gem';gpt=who=='GPT';clo=who=='Clo'
cx=-1.05
eye_z={'GPT':875.4,'Gem':872.16,'Clo':877.05}[who]
mouth_z=841 if gem else 842.14
# Markers in the 1254 pixel painting. The UV, not the cranium, changes with the paint.
mapx={'Gem':(624,5.57),'GPT':(644,6.39),'Clo':(555,6.35)}[who]
rows={
 'Gem':([823,841,856,872,887,916,936,987],[1055,953,863,792,704,538,410,161]),
 'GPT':([823,842,857,875.4,892,926,956,987],[1121,993,868,778,679,460,268,67]),
 'Clo':([823,842,858,877,894,925,956,987],[1082,961,847,751,663,472,269,78])
}
hair_col={'Gem':0,'GPT':1,'Clo':2}[who]
def paint(v):
 x,y,z=v.T
 return np.column_stack([mapx[0]+(x-cx)*mapx[1],PchipInterpolator(*rows[who])(z)])/1254
def hair(v):
 x,y,z=v.T
 s=.925*np.tanh((x+.29*y+3*np.sin(z/20))/118)
 h=(955-z)/194 if gem else (966-z)/(356 if gpt else 341)
 return np.column_stack([(hair_col+.5+.465*s)/3,.015+.72*np.clip(h,0,1)])
def expression(v,g):
 x,y,z=v.T
 d=abs(x-cx);M={}
 brow=np.isin(g,{'Gem':[19,50],'GPT':[13],'Clo':[10,47]}[who])|((y<-11)&(y>-30)&(abs(z-eye_z-16)<3.3)&(d>9)&(d<33))
 M['困る']=np.column_stack([d*0,d*0,brow*(3.2-(d-7)*.16)])
 # Lip line and inner lip rings stay behind the outer face at full opening.
 t=z-mouth_z
 m=smooth((12.8-d)/5)*smooth((11-abs(t))/7)*smooth((-y-6)/11)
 for name,width,opening in zip('あいうえお',[.06,.26,-.33,.18,-.22],[8.2,2.9,3.1,4.8,6.9]):
  zoff=(smooth((t+.42)/.84)-.70)*opening
  M[name]=np.column_stack([(x-cx)*width*m,.26*m*opening,m*zoff*.77])
 return M
def face():
 h=np.load(PROJECT/who/'assembly/head.npz')
 p=h['vert'];f=h['f'];raw=h['raw'];g=h['g'];gg=g[f[:,0]]
 w=hairweight(p,h['free']);n=normals(p,f);M=expression(p,g)
 c=raw[f].mean(1);x,y,z=c.T;ax=abs(x-cx)
 done=np.zeros(len(f),bool);uv=paint(raw)
 def addmat(name,sel,k=4,texid=0,coords=None,tint=None):
  nonlocal done
  sel=sel&~done
  if coords is not None:
   ok=(coords.min(1)>.002)&(coords.max(1)<.998)
   sel&=ok[f].all(1)
  add('Santa.'+name,p,f,w,k,coords,texid,M,n,tint=tint,sel=sel);done|=sel
 # The four physical eyelashes and eyebrows are kept in their own UV islands.
 brow=np.isin(gg,{'GPT':[13],'Gem':[19,50],'Clo':[10,47]}[who])
 addmat('BrowBase',brow,4,tint=[.94,.82,.87])
 if gem:
  bow=np.isin(gg,[13,14,15,16,54,55,56])
  ribbon=np.column_stack([np.where(p[:,0]<0,320+(p[:,0]+54)*5.25,933+(p[:,0]-52)*5.25),502-4.62*(p[:,2]-921)])/1254
  addmat('Ribbon',bow,8,2,ribbon)
  addmat('Pin',gg==18,10)
  for j,(X,Y) in [(52,(787,533)),(53,(837,615))]:
   v=p[g==j]
   q=(p[:,[0,2]]-(v.max(0)+v.min(0))[[0,2]]/2)*[4.32,-4.38]
   addmat('Star'+str(j),gg==j,3,2,(q+[X,Y])/1254)
  addmat('Pom',gg==57,1)
 elif gpt:
  addmat('Pearls',np.isin(gg,[*range(23,35),*range(37,44),*range(54,62),52]),13)
  addmat('Knot',gg==22,8,2,(np.column_stack([385+(p[:,0]+42)*5.3,459-(p[:,2]-927)*5.1]))/1254)
  addmat('Ribbon',np.isin(gg,[5,7,8,9]),8,2,np.c_[157+3.0*(p[:,0]+79),810-3.72*(p[:,2]-870)]/1254)
  addmat('Gold',np.isin(gg,[20,21,70,71]),3)
  addmat('Pom',gg==72,1)
  for j in [19,69]:
   a=p[g==j];q=(p[:,[0,2]]-(a.max(0)+a.min(0))[[0,2]]/2)*[4.8,-5.82]
   addmat('Drop'+str(j),gg==j,13,2,(q+[395,1011])/1254)
 elif clo:
  addmat('Flower',gg==58,12,2,np.c_[862+5*(p[:,0]-51),472-5*(p[:,2]-924)]/1254)
  bow=np.isin(gg,[55,56,59,69])
  ribbon=np.column_stack([948+(p[:,0]-64)*3.54,548-5.59*(p[:,2]-915)])/1254
  addmat('Bow',bow,9,2,ribbon)
  addmat('Pom',gg==57,1)
 # A clean eyelid support prevents any iris being repeated on the face, fringe or temple.
 # Interpolate across one uninterrupted skin region below the fringe. Keep the eye image out of the UV domain.
 front=(y<19)&(z>816)&(z<909)&(ax<48)
 fringe=(y<(-28.5+np.maximum(0,ax-11)*.30))&(z>eye_z-5)
 # Outer face strands can lie in front of the cheek, even when their y coordinate is positive.
 lock=(ax>31)&(y<(-18+.45*(ax-31)))&(z>842)
 # Use separate projecting sheets for disconnected fine hair.
 if gem:lock|=np.isin(gg,[9,45,20,21,51])
 if gpt:lock|=np.isin(gg,[14,16,67])
 lock|=(z>eye_z+3)&(ax>31)&(y<6)
 lock|=(z>eye_z+15)&(ax>24)&(y<-20)
 lock|=(z>eye_z+19)&(ax>17)&(y<-24)
 lock|=(z>eye_z+25)&(y<-18)
 lock|=(z>eye_z+13)&(y< -25.2+.0095*(ax-12)**2)&(ax>13)
 lock|=(z>eye_z-3)&(y< -28.1)&(ax<=18)
 lock|=(ax>33)&(y<3)&(z>859)&(z<911)
 dv=raw[:,0]-cx
 H=raw[:,2]
 u=paint(raw)
 vu=np.column_stack([mapx[0]+mapx[1]*dv, u[:,1]*1254])
 # Keep outer cheeks inside the clean blush area, compress around the temples and chin.
 l=np.interp(H,[816,823,832,843,857,879,904],[5,6,14,20,22,20,18])
 vu[:,0]=mapx[0]+mapx[1]*np.clip(dv,-l,l)
 vu[:,1]=np.interp(H,[816,823,mouth_z,858,eye_z,eye_z+14,911],{
 'Gem':[1039,1030,953,870,847,837,842],
 'GPT':[1093,1088,993,868,845,834,841],
 'Clo':[1058,1051,961,850,821,808,819]}[who])
 vu[:,1]+=smooth((H-859)/10)*smooth((10-abs(dv))/5)*(8 if gem else 12)
 vu[:,1]+=smooth((H-859)/12)*smooth((abs(dv)-22)/11)*25
 # Reserve a separate central face transition to avoid any second line or distorted lash shadow.
 addmat('Face',front&~fringe&~lock,4,2,vu/1254)
 painted=uv[f].mean(1)
 ok=(painted[:,0]>.03)&(painted[:,0]<.97)&(painted[:,1]>.026)&(painted[:,1]<.962)
 m=(y<4)&(z>eye_z-6)&(ax<50)&(z<=963)
 # Cut out the painted face from fringe planes, even on the back of the strands.
 # Use the hair above the painted brows for all fringe triangles. Compress the
 # vertical sampling range near each temple to keep the brow/liner on its own sheet.
 m&=((z>eye_z+7)|((ax<11)&(y< -26)))&((y<-4)|(z>eye_z+21))
 fringeUV=uv.copy()
 py=uv[:,1]*1254
 limit={'Gem':675,'GPT':647,'Clo':631}[who]
 shift=smooth((np.abs(dv)-4)/6)
 sm=limit-73+73*np.tanh((py-limit+73)/73)
 yy=np.where(py>limit-73,sm,py)
 fringeUV[:,1]=(py*(1-shift)+yy*shift)/1254
 if gem:
  # The pin and both star clips are meshes. Reserve an unpainted strand of hair for their backing.
  m|=((ax>34)&(ax<45)&(y<0)&(z>eye_z-10)&(z<eye_z+17))
 addmat('Head.front',ok&m,4,3 if gem else 2,fringeUV)
 addmat('Ear',(y>4)&(y<35)&(ax<51)&(z>831)&(z<879),4)
 hat=(gg==(17 if gem else 36)) if not clo else (z>941)|( (z>911)&(y>87))
 cut=961-.0085*(x-cx)**2-.22*np.maximum(y-22,0) if not gem else 961-.0072*(x-cx)**2-.22*np.maximum(y-20,0)
 addmat('CapFur',hat&(z<cut+7)&(y<76),1)
 addmat('Cap',hat,0)
 addmat('Waves',~done,4,1,hair(raw))
 assert done.all()
 eyes();oral()
def eyes():
 # A curved eye surface trimmed at the lids. U runs from inner to outer corner.
 rad=7.05 if gem else 6.65
 iris_x={0:211,1:627,2:1042}[hair_col]
 for sign,name in [(-1,'R'),(1,'L')]:
  near=9.1 if gem else 9.4;far=34.1 if gem else 35.4
  def contour(u):
   t=np.clip(u,0,1);curve=np.sin(t*np.pi)**.78
   a=near+(far-near)*u
   mid=eye_z-1.25+(2.65 if gem else 3.2)*t
   lo=mid-curve*(4.63 if gem else 4.1)
   hi=mid+curve*(4.81 if gem else 4.10)
   return a,lo,hi
  def place(a,z,dep=0):
   y=-23.48+.0129*(a-12.7)**2+.010*(z-eye_z)**2+dep
   return np.column_stack([cx+sign*a,y,z])
  cols=57
  def meshu(rows):
   t,u=np.meshgrid(np.linspace(0,1,rows),np.linspace(.0005,.9995,cols),indexing='ij')
   return t.flatten(),u.flatten(),grid(rows,cols)
  def put(key,v,b,f,uv=None,k=10):
   if sign<0:f=f[:,::-1]
   n=normals(v,f);n[n[:,1]>0]*=-1
   n=n*.32+np.array([0,-.68,0]);n/=np.linalg.norm(n,axis=1,keepdims=True)
   weight=boneweights(v,'頭')
   if key=='Iris':
    # Feather eye rotation with fixed edges. Bar aimEyes clamps angles at 0.12 radians.
    influence=.82*smooth(np.minimum(u,1.-u)/.28)*smooth(np.minimum(t,1.-t)/.38)
    row(weight,'頭',-influence);row(weight,'左目' if sign>0 else '右目',influence)
   add('Santa.'+key+name,v,f,weight,k=k,uv=uv,texid=1 if uv is not None else 0,morph={'まばたき':b-v},n=n)
  t,u,f=meshu(3)
  a=9.8+23.45*u
  z=eye_z+14.72+1.62*np.sin(u*3.08)+.36*u+1.12*(t-.5)*(np.sin(np.pi*u)**.45+.12)
  brow=place(a,z,-6.99);brow[:,1]=-28.86+.0165*(a-9.)**2
  adj=np.column_stack([u*0,u*0,2.51-3*u])
  add('Santa.Brow'+name,brow,f if sign>0 else f[:,::-1],boneweights(brow,'頭'),4,uv=hair(brow),texid=1,n=np.tile([0.,-1.,0.],(len(brow),1)),morph={'困る':adj},tint={'Gem':[.44,.33,.32],'GPT':[.45,.40,.50],'Clo':[.40,.32,.30]}[who])
  t,u,f=meshu(15);a,lo,hi=contour(u);z=lo+(hi-lo)*t;v=place(a,z);b=place(a,lo+.012*t,3.4)
  # Almost white border of the iris strip supplies the sclera on both sides.
  U=sign*(a-(20.3 if gem else 21.6))/rad;V=(z-eye_z-.20)/(rad*.95)
  uv=np.column_stack([(iris_x+np.interp(U,[-3,-1.06,1.06,3],[-1.42,-1.06,1.06,1.42])*136)/1254,(1095-V*136)/1254])
  put('Iris',v,b,f,uv)
  # Subtle corneal catchlights share the iris' gaze and tuck fully under the upper lid at blink.
  for dot,(dx,dz,radius) in enumerate([(-2.33,1.66,.86),(2.93,-1.77,.37)]):
   theta=np.arange(16)*np.pi/8
   a=(20.3 if gem else 21.6)+sign*(dx+radius*np.r_[0,np.cos(theta)])
   z=eye_z+dz+.89*radius*np.r_[0,np.sin(theta)]
   q=(a-near)/(far-near);_,lo,hi=contour(q);depth=(z-lo)/(hi-lo)
   face=place(a,z,-.104);closed=place(a,lo+.012*depth,3.38)
   influence=.82*smooth(np.minimum(q,1-q)/.28)*smooth(np.minimum(depth,1-depth)/.38)
   weight=boneweights(face,'頭')
   row(weight,'頭',-influence);row(weight,'左目' if sign>0 else '右目',influence)
   idx=np.arange(16)+1
   ff=np.c_[idx*0,idx,np.roll(idx,-1)]
   add('Santa.Light'+str(dot)+name,face,ff,weight,1,n=np.tile([0.,-1.,0.],(len(face),1)),tint=[1.22,1.3,1.32],morph={'まばたき':closed-face})
  t,u,f=meshu(6);a,lo,hi=contour(u)
  # Lid has a finite thickness even when fully open.
  put('Lid',place(a,hi+.09+t*1.95,-.13),place(a,lo+(hi+2.04-lo)*t,-.23),f,k=4)
  t,u,f=meshu(4);a,lo,hi=contour(u)
  thick=.24+1.84*np.sin(np.pi*u)**.66+.71*u
  put('Liner',place(a,hi+(t-.11)*thick,-.41),place(a,lo+(t-.58)*thick*.70,-.46),f)
  t,u,f=meshu(3);a,lo,hi=contour(u)
  put('LowerLine',place(a,lo+(.4-t)*(.08+.25*u),-.21),place(a,lo+(.4-t)*.12,-.23),f,k=2)
  for i,(start,stop,tip,extra) in enumerate([(.74,.88,.92,1.65),(.84,.97,1.05,1.68),(.9,1,1.16,1.03)]):
   v0=np.array([start,stop,tip]);a,lo,hi=contour(v0)
   put('Lash'+str(i),place(a,hi+[.35,.06,extra],-.52),place(a,lo+[.19,.12,-.18],-.53),np.array([[0,1,2]]))
def oral():
 # Dark curved inset, invisible when the mouth is closed.
 t,u=np.meshgrid(np.linspace(-1,1,8),np.linspace(-.999,.999,21),indexing='ij')
 a=u.ravel();r=t.ravel()*np.sqrt(1-a*a);x=8.7*a
 y=-27.4+.066*x*x
 v=np.c_[cx+x,y,mouth_z+.10*r]
 m={}
 for name,width,opening in zip('あいうえお',[.06,.26,-.33,.18,-.22],[8.2,2.9,3.1,4.8,6.9]):
  m[name]=np.c_[x*width,-1.53*(1.-a*a),opening*(.47*r-.135)]
 add('Santa.Mouth',v,grid(8,21),boneweights(v,'頭'),14,morph=m)
