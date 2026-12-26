"""Cut a level curve into existing triangles. All new positions are on old edges."""
import numpy as np
def cut(p,f,g,phi,region):
 a=phi[f]
 cross=(a.min(1)<-1e-8)&(a.max(1)>1e-8)&region
 if not cross.any():return p,f,g
 points=[];groups=[];extra=[];new={}
 def at(i,j):
  h=min(i,j),max(i,j)
  if h not in new:
   t=phi[i]/(phi[i]-phi[j])
   assert -.0001<=t<=1.0001 and g[i]==g[j]
   if t<.0001:return i
   if t>.9999:return j
   new[h]=len(p)+len(points);points.append((1-t)*p[i]+t*p[j]);groups.append(g[i])
  return new[h]
 for tri in f[cross]:
  for sign in [-1,1]:
   poly=[]
   for j,i in enumerate(tri):
    prev=tri[j-1]
    if (sign*phi[i]>=0)!=(sign*phi[prev]>=0):poly.append(at(prev,i))
    if sign*phi[i]>=0:poly.append(i)
   poly=list(dict.fromkeys(poly))
   for j in range(1,len(poly)-1):extra.append([poly[0],poly[j],poly[j+1]])
 if not points:return p,f,g
 return np.vstack([p,points]),np.vstack([f[~cross],extra]),np.r_[g,groups].astype(int)
def neckline(v,gem):
 x,y,z=v.T;u=abs(x)
 a=np.interp(u,[0,15,40,64,81,96,114,135],[709,722,732,738,736,737,741,741])+(3 if gem else 0)
 b=np.interp(u,[0,43,75,104],[745,746,737,740])+(5 if gem else 0)
 fl=np.clip((y-6)/26,0,1)
 lo=a+fl*(b-a)
 hi=np.interp(u,[0,15,40,64,81,91,102,114,135],[740,752,766,771,774,781,788,786,779])+(4 if gem else 0)
 hi+=fl*(b+30-hi)*np.clip((89-u)/17,0,1)
 return z-lo,z-hi
def splitbody(p,f,g,gem):
 for i in range(2):
  p,f,g=cut(p,f,g,neckline(p,gem)[i],g[f[:,0]]==(10 if gem else 9))
 p,f,g=cut(p,f,g,p[:,2]-627.,g[f[:,0]]==(0 if gem else 10))
 # Fur line in material space. Insert edge vertices before assigning the two swatches.
 v=p[:,2]-488-6*np.cos(p[:,0]/19)
 p,f,g=cut(p,f,g,v,g[f[:,0]]==(0 if gem else 10))
 for level in [417.,422.]:
  p,f,g=cut(p,f,g,p[:,2]-level,g[f[:,0]]==0)
 if gem:
  p,f,g=cut(p,f,g,abs(p[:,0])*.8-p[:,2]*.6+83,np.isin(g[f[:,0]],[9,28]))
 return p,f,g
