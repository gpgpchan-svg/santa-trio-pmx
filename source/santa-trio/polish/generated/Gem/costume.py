from surface import *
from borders import splitbody,neckline
def base_panels():
 d=PROJECT/'GPT/body/raw'
 data=np.load(d/'geo.npz');meta=json.loads((d/'geo.json').read_text())
 assert [i[0] for i in meta['bones']]==list(B)
 for j,rec in enumerate(meta['objects'][:19]):
  if who!='GPT' and j not in (4,5,6):continue
  p,f,w,dv=[data[k+str(j)] for k in ('p','f','w','d')]
  if who=='Gem':
   from panel_check import fit_panel
   p=fit_panel(p)
  n=normals(p,f);c=p[f].mean(1);x,y,z=c.T
  if who!='GPT':w=legs(p)
  k=[4,0,4,4,7,4,9,0,1,2,3,1,1,4,8,13,0,9,3][j]
  a=rec['name'];alpha=rec['opacity']
  if j==0:
   arm=(abs(x)>97)&(z>640);stock=(z<429)
   add('Santa.Sleeves',p,f,w,0,n=n,sel=arm)
   add('Santa.Stockings',p,f,w,6,n=n,sel=stock,tint=[.84,.79,.95])
   add(a,p,f,w,k,n=n,sel=~(arm|stock));continue
  if j==15:
   # Use the painted knot on the R1 pendant.
   uv=np.column_stack([386+4.16*p[:,0],461-4.16*(p[:,2]-780)])/1254
   add(a,p,f,w,k,uv=uv,texid=2,n=n);continue
  M={'BarSkirtFold':dv} if j in (7,8) else {'BarLowerPanelFold':dv} if j==4 else {}
  add(a,p,f,w,k,n=n,morph=M,opacity=alpha)
def costume():
 base_panels()
 if who=='GPT':return
 a=np.load(PROJECT/who/'assembly/body.npz')
 p,f,g=splitbody(a['vert'],a['f'],a['g'],who=='Gem');c=p[f].mean(1);x,y,z=c.T;u=abs(x)
 n=normals(p,f);gg=g[f[:,0]];gem=who=='Gem'
 done=np.zeros(len(f),dtype=bool)
 def mat(key,mask,w,k,**kw):
  nonlocal done
  sel=mask&~done
  if not sel.any():return
  add(key,p,f,w,k,n=n,sel=sel,**kw)
  done|=sel
 # Keep the diffuse texture of the sleeve independent of the switch.
 tu=gg==(10 if gem else 9)
 w=torso(p)
 edge,top=neckline(p,gem)
 low=edge[f].mean(1);high=top[f].mean(1)
 fur=tu&(low>0)&(high<=0)&(u<126)
 mat('BarLapPillowCover:Native_Collar',fur,w,1)
 mat('Santa.Sleeves',tu&(((u>84)&(y> -14)&(low<0))|(u>=119)),w,0)
 bodice=tu&(low<=0)&~done
 mat('BarLapPillowCover:Native_Bodice',bodice,w,0)
 skin=bodice|fur
 # Duplicated switchable surface shares all seam coordinates and bone weights.
 add('BarLapPillowSkin',p,f,w,4,n=n,sel=skin,opacity=0)
 mat('Santa.Form',tu,w,4)
 # Sleeve to wrist is one island in Gem and separate cuff geometry in Clo.
 hand=np.isin(gg,[9,28] if gem else [7,8,48,49])
 cuff=(hand&((u*.8-z*.6)<-83)) if gem else np.isin(gg,[8,48])
 hw=hands(p)
 mat('Santa.GlovesTrim',cuff,hw,1);mat('Santa.Hands',hand,hw,4)
 # Both headless inputs have an open skirt. Gem has a single leg and dress island.
 rho=np.hypot(x,(y-11)*1.18)
 skirt=((gg==0)&((z>520)|((z>441)&(rho>106))|((z>486)&(rho>93)))) if gem else gg==10
 sw=dress(p);fold={'BarSkirtFold':dress_delta(p)}
 mat('Santa.Fur',skirt&(z<(488+6*np.cos(x/19))),sw,1,morph=fold)
 mat('Santa.Skirt',skirt&(z<627),sw,0,morph=fold)
 mat('Santa.Belt',skirt|((gg==12)&gem),boneweights(p,'下半身'),2)
 lw=legs(p);lower=gg==0
 mat('Santa.Heels',lower&(z<74),lw,0);mat('Santa.Garter',lower&(z>417)&(z<422),lw,10);mat('Santa.Stockings',lower&(z<417),lw,6,tint=[.84,.79,.95]);mat('Santa.Thigh',lower,lw,4)
 mat('Santa.Clasps',z<100,lw,3)
 mat('Santa.Buckle',np.isin(gg,[11,13] if gem else [11,12]),boneweights(p,'下半身'),3)
 mat('Santa.Pendant',gg==(14 if gem else 13),w,13 if gem else 12)
 mat('Santa.Cord',z>706,w,8 if gem else 3)
 if not gem:mat('Santa.Waistband',(z>624)&(z<651)&(u<60)&(gg==15),boneweights(p,'下半身'),2)
 mat('Santa.Emblem',~done,boneweights(p,'下半身'),8 if gem else 3)
 assert done.all()
