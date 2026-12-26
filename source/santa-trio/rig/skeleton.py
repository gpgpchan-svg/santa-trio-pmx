"""Initial skeleton derived from the Fine8 rig. Coordinates in 954 units / 1.7m."""
import os,numpy as np,json
from pathlib import Path
who=os.environ['ACTOR']
PROJECT=Path(__file__).resolve().parents[1]
smooth=lambda q:(lambda x:x*x*(3.-2.*x))(np.clip(q,0,1))
S=170/8/954
B={}
def bone(name,pa,x,y,z):
 B[name]=(pa,np.array([x,y,z],float));return name
root=bone('全ての親',None,0,0,0)
cen=bone('センター',root,0,5,510)
groove=bone('グルーブ',cen,0,5,510)
waist=bone('腰',groove,0,5,576)
hip=bone('下半身',waist,0,4,619)
spine=bone('上半身',waist,0,4,619)
chest=bone('上半身2',spine,0,5,695)
neck=bone('首',chest,0,31,793)
head=bone('頭',neck,0,26,831)
for s,k in [(1,'左'),(-1,'右')]:
 sh=bone(k+'肩',chest,s*39,30,780)
 arm=bone(k+'腕',sh,s*84,36,765)
 el=bone(k+'ひじ',arm,s*207,30,765)
 wr=bone(k+'手首',el,s*332,30,763)
 thigh=bone(k+'足',hip,s*49,0,531)
 knee=bone(k+'ひざ',thigh,s*48,13,338)
 ankle=bone(k+'足首',knee,s*59,23,102)
 toe=bone(k+'つま先',ankle,s*58,-39,20)
# Sleeve trim rotates about the outside of the shoulder seam, distinct from the humerus.
APPEND={}
for sign,k in [(1,'左'),(-1,'右')]:
 seam=bone(k+'襟補助',chest,sign*80,36,779)
 APPEND[seam]=k+'腕'
IK={};RB=[];J=[]
def rigid(name,key,pos,radius,group,mass=0):
 # Group 0 anchors never collide. Proxies on 4 (thighs) affect 1 (dress) only.
 allowed={0:0,1:1<<4,2:1<<5,3:0,4:1<<1,5:1<<2}
 RB.append([name,key,list(pos),radius,group,allowed[group],mass,int(bool(mass))*2])
 return len(RB)-1
def dynamic(name,parent,axis,cm,radius,group,mass,base,limit,stiffness):
 bone(name,parent,*axis)
 nxt=rigid(name,name,cm,radius,group,mass)
 J.append([name,base,nxt,list(axis),list(limit),stiffness])
 return nxt
def weights_limit(w):
 w[w<1e-8]=0
 idx=np.argsort(w,axis=1)[:,:-4]
 np.put_along_axis(w,idx,0.,axis=1)
 return w/w.sum(1,keepdims=True)
for s,k in [(1,'左'),(-1,'右')]:
 ik=bone(k+'足ＩＫ',root,*B[k+'足首'][1]);IK[ik]=[k+'足首',[k+'ひざ',k+'足']]
 ik2=bone(k+'つま先ＩＫ',ik,*B[k+'つま先'][1]);IK[ik2]=[k+'つま先',[k+'足首']]
eye=bone('両目',head,0,-92,875)
for s,k in [(1,'左'),(-1,'右')]:bone(k+'目',head,s*22,-16,874)
ah=rigid('胸軸',chest,[0,5,728],12,0)
hh=rigid('髪軸',head,[0,25,865],15,0)
sk=rigid('腰軸',hip,[0,0,602],18,0)
for s,k in [(1,'左'),(-1,'右')]:
 dynamic(k+'胸',chest,[s*34,-17,736],[s*34,-55,713],18,3,.48,ah,[.12,.072,.095],54)
 rigid(k+'大腿',k+'足',[s*50,8,475],34,4)
 parent=head;prev=hh
 if who=='Gem':points=[[s*64,61,914],[s*77,98,859],[s*78,118,811],[s*74,115,765]]
 else:points=[[s*42,76,824],[s*65,118,750],[s*58,91,677],[s*37,106,600]]
 for j in range(3):
  key=k+'髪'+str(j+1)
  prev=dynamic(key,parent,points[j],np.mean(points[j:j+2],0),12,2,.39-j*.07,prev,[.085,.080,.081],4.-j*.55);parent=key
 # The head owns a separate chain for the two forward strands. These can only collide with group 5.
 parent=head;prev=hh
 frontpoints=[[s*57,59,898],[s*63,90,845],[s*69,103,801]] if who=='Gem' else [[s*56,94,820],[s*69,110,780],[s*66,104,738]]
 for j in range(2):
  key=k+'横髪'+str(j+1)
  prev=dynamic(key,parent,frontpoints[j],np.mean(frontpoints[j:j+2],0),7,2,.092,prev,[.075,.066,.068],.85)
  parent=key
 rigid(k+'肩接触',chest,[s*64,48,766],36,5)
 rigid(k+'背接触',chest,[s*44,28,700],37,5)
 rigid(k+'襟接触',chest,[s*46,-34,746],25,5)
 rigid(k+'腰接触',hip,[s*37,27,611],34,5)
for i in range(8):
 angle=i*np.pi/4
 def radial(z,x,d,c):return [x*np.sin(angle),c-d*np.cos(angle),z]
 u,v,t=radial(621,59,41,-4),radial(554,123,92,14),radial(479,151,117,15)
 name='スカート%d'%i
 anchor=dynamic(name,hip,u,np.mean([u,v],0),10,1,.41,sk,[.037,.036,.037],2.1)
 dynamic(name+'下',name,v,np.mean([t,v],0),14,1,.28,anchor,[.078,.070,.078],1.5)
FINGERS=[('親指',368,408,6,757),('人指',394,432,15.8,766),('中指',395,436.5,25.4,767),('薬指',394,432,34.9,766),('小指',392,425,44,764)]
for s,k in [(1,'左'),(-1,'右')]:
 for j,(name,x,e,y,z) in enumerate(FINGERS):
  x-=14.4;e-=14.4
  pa=k+'手首'
  for r,frac in enumerate([0,.42,.74]):
   pa=bone(k+name+str(r+(j!=0)),pa,s*(x+(e-x)*frac),y+(5*(1-frac) if not j else 0),z-3*frac)

if who!='GPT':
 # The fitted A-pose is the rest position for the new models.
 for sign,k in [(1,'左'),(-1,'右')]:
  def locate(name,x,y,z):
   key=k+name
   B[key]=(B[key][0],np.array([sign*x,y,z],float))
  gem=who=='Gem'
  locate('肩',41,31,781);locate('腕',88,32,757 if gem else 751)
  locate('襟補助',82,33,773 if gem else 768)
  locate('ひじ',203 if gem else 194,31,670 if gem else 668)
  locate('手首',323 if gem else 307,29,579 if gem else 584)
  for end in ['足','ひざ','足首','つま先']:
   row={'足':(48,13,531),'ひざ':(47,19,326),'足首':(57,32,90),'つま先':(57,-28,21)}[end]
   locate(end,*row)
  locate('足ＩＫ',57,32,90);locate('つま先ＩＫ',57,-28,21)
  for j,(name,*_) in enumerate(FINGERS):
   # A transverse slice through the hand captures each finger's individual depth.
   if gem:
    b=np.array([[339,12,553],[355,11,547],[364,21,556],[370,31,566],[372,43,577]][j],float)
    e=np.array([[342,1,524],[393,0,512],[409,15,527],[412,34,545],[403,52,563]][j],float)
   else:
    b=np.array([[323,18,555],[339,18,552],[346,26,560],[354,37,569],[357,46,578]][j],float)
    e=np.array([[323,11,528],[373,14,522],[393,28,536],[393,44,552],[386,53,570]][j],float)
   for r,t in enumerate([0,.42,.74]):locate(name+str(r+(j!=0)),*(b+t*(e-b)))
for sign,k in [(1,'左'),(-1,'右')]:
 center={'Gem':[20,-12,872],'GPT':[23,-10,876],'Clo':[22,-11,877]}[who]
 B[k+'目']=('頭',np.array([sign*center[0]-1,-6.,center[2]]))
 APPEND[k+'目']='両目'

# XState passes the bits straight through to Ammo. 0 disables contacts.
# Independently anchored joints avoid chatter between the two close links at rest.
# Choose a vertical baseline rather than biasing the equilibrium with the clothing flare.
for joint in J:
 key,start,end,axis,limits,stiff=joint
 skirt=key.startswith('スカート')
 if skirt or '髪' in key:
  joint[1]=sk if skirt else hh
  joint[4]=[.18,0,.14] if skirt else [.172,.065,.154]
  joint[5]=8 if skirt else 5.8
  RB[end][2]=(np.array(axis)+[0,0,-(28 if skirt else 23)]).tolist()
  RB[end][3]=12 if skirt else 11
  RB[end][6]=.33 if skirt else .246
