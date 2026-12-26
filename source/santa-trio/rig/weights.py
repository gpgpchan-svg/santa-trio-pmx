from skeleton import *
def boneweights(p,key):
 w=np.zeros((len(p),len(B)));w[:,list(B).index(key)]=1;return w
def row(w,n,a):w[:,list(B).index(n)]+=a
def neckweight(p):
 w=boneweights(p,'首');d=smooth((p[:,2]-812)/25);row(w,'首',-d);row(w,'頭',d);return w
def hairweight(p,free):
 x,y,z=p.T;w=boneweights(p,'頭')
 t=(911-z)/48 if who=='Gem' else (848-z)/(79 if who=='GPT' else 71)
 # Smooth the base of the chain near the head. Body weight cannot affect any hair.
 f=smooth(t)*free;side=smooth((abs(x)-45)/26)*smooth((114-y)/31)
 if who=='Gem':side=smooth((78-abs(x))/23)
 w*=1-f[:,None]
 for sign,k in [(1,'左'),(-1,'右')]:
  l=f*smooth(.5+sign*(x+1)/53)
  for i,h in enumerate([1-smooth(t-1),smooth(t-1)-smooth(t-2),smooth(t-2)]):
   row(w,k+'髪'+str(i+1),l*(1-side*.67)*h)
  for i,h in enumerate([1-smooth(t-1),smooth(t-1)]):
   row(w,k+'横髪'+str(i+1),l*side*.67*h)
 return weights_limit(w)
def legs(p):
 x,y,z=p.T
 w=boneweights(p,'下半身')
 for sign,k in [(1,'左'),(-1,'右')]:
  c=smooth(.5+sign*x/44)
  flex=smooth((610-z)/149)
  knee=smooth(.5+(326-z)/(76+51*smooth(y/28)));foot=smooth((120-z)/51)
  row(w,'下半身',-c*flex);row(w,k+'足',c*(flex-knee));row(w,k+'ひざ',c*(knee-foot));row(w,k+'足首',c*foot)
 return weights_limit(w)
def dress(p):
 x,y,z=p.T;w=boneweights(p,'下半身')
 phi=(np.arctan2(x,-y+14)*4/np.pi)%8
 a=.5*smooth((616-z)/115);b=smooth((562-z)/81);w*=1-a[:,None]
 for i in range(8):
  frac=1-abs((phi-i+4)%8-4).clip(0,1)
  for label,h in [('',1-b),('下',b)]:row(w,'スカート'+str(i)+label,a*frac*h)
 return weights_limit(w)
def dress_delta(p):
 x,y,z=p.T
 fade=smooth((628-z)/174)
 return np.c_[-x*.26*fade,-(y-11)*.21*fade,(599-z)*fade]
def torso(p):
 x,y,z=p.T;d=abs(x)
 w=np.zeros((len(p),len(B)))
 # A-pose shoulder transition. No automatic rotation of the whole clavicle.
 arm=smooth((d-71)/45)*smooth((y+29)/32)
 neckwt=smooth((z-788)/25)*smooth((49-d)/19);h=smooth((z-812)/25)
 b=smooth((z-659)/37)*smooth((764-z)/31)*smooth((-y-1)/43)*smooth((88-d)/28)*.75
 top=smooth((z-662)/57);mid=smooth((z-605)/54)
 base=(1-arm)*(1-b)
 row(w,'下半身',base*(1-mid));row(w,'上半身',base*(mid-top));row(w,'上半身2',base*top*(1-neckwt))
 row(w,'首',base*neckwt*(1-h));row(w,'頭',base*neckwt*h)
 for sign,k in [(1,'左'),(-1,'右')]:
  row(w,k+'胸',(1-arm)*b*smooth(.5+sign*x/35))
  m=arm*(x*sign>0)
  q=B[k+'ひじ'][1]
  e=smooth(.5+((d-abs(q[0]))*.8-(z-q[2])*.6)/53)
  row(w,k+'腕',m*(1-e));row(w,k+'ひじ',m*e)
 return weights_limit(w)
def hands(p):
 w=np.zeros((len(p),len(B)));x,y,z=p.T
 for sign,k in [(1,'左'),(-1,'右')]:
  start=B[k+'手首'][1];s0=(x*sign>0)
  dist=(p-start)@np.array([sign*.8,0,-.6])
  A=smooth((dist+12)/23)
  row(w,k+'ひじ',s0*(1-A));row(w,k+'手首',s0*A)
  segments=[]
  for j,(name,*_) in enumerate(FINGERS):
   a,b,c=[B[k+name+str(r+(j!=0))][1] for r in range(3)]
   r=(c-a)/.74;t=(p-a)@r/(r@r)
   d=np.linalg.norm(p-(a+r*t.clip(0,1)[:,None]),axis=1)
   segments.append((d,t))
  which=np.argmin([q[0] for q in segments],axis=0)
  for j,(name,*_) in enumerate(FINGERS):
   d,t=segments[j];a=A*s0*(which==j)*smooth((t+.18)/.52)*smooth((16-d)/9)
   row(w,k+'手首',-a)
   for r,h in enumerate([1-smooth((t-.31)/.20),smooth((t-.31)/.20)-smooth((t-.65)/.18),smooth((t-.65)/.18)]):
    row(w,k+name+str(r+(j!=0)),a*h)
 return weights_limit(w)
