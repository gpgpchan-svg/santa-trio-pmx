from survey import *
from classify import split
from PIL import Image
def large(p,f,g,w,top=933,X=55,Y=11,Z=813):
 x,y,z=p[f].mean(1).T;base=(g[f[:,0]]=={'GPT':2,'Clo':1,'Gem':0}[w])
 zone=base&(np.abs(x+1)<X)&(y<Y)&(z>=Z)&(z<top)
 seg=connected(p,f,zone)
 return seg
if __name__=='__main__':
 for w in ['GPT','Gem','Clo']:
  p,f,g=data(w);m,k=split(p,f,g,w)
  for t in [914,925,934,945]:
   seg=large(p,f,g,w,t)
   def md(key):return np.bincount(seg[m[key]]+1).argsort()[::-1][0]-1
   i=md('skin')
   print(w,t,i,md('strands'),np.sum((seg==i)&m['strands']),np.sum((seg==i)&m['skin']),np.bincount(seg+1)[1:9])
  for ang in [0,52]:
   labels=large(p,f,g,w,932)
   idx,depth,b=raster(p,f,left=-69 if ang==0 else -79,top=958,w=141,h=140,scale=5,yaw=ang)
   rng=np.random.default_rng(394);tab=np.where(labels<0,1000+g[f[:,0]],labels)
   palette=rng.uniform(60,238,(2000,3));img=palette[tab[idx]]*(.91+.002*(-depth))[:,:,None];img[idx<0]=34;img[b.min(2)<.009]*=.83
   Image.fromarray(img.clip(0,255).astype('uint8')).save(w+'-region'+str(ang)+'.png')
