// Distance in the local Tripo eye plane to a piecewise linear upper lash root.
// Clamp to the last point of the actual eye opening. Extensions beyond it fade laterally.
const ends={GPT:33.3,Gem:33,Clo:35.1}
function ramp(name,c,floor=.54){
 const n=c.a.indexOf(ends[name])
 if(n<=0)throw Error('missing canthus')
 const line=c.a.slice(0,n).map((x,i)=>{
  const z=c.hi[i],dx=c.a[i+1]-x,dz=c.hi[i+1]-z
  return [x,z,dx,dz,1/(dx*dx+dz*dz)]
 })
 return function alpha(u,v){
  if(u<566||v<338||v>=653)return 255
  const a=(u-572)/9,z=928-v/10
  let distance=Infinity
  for(const [x,y,dx,dy,inv] of line){
   const X=a-x,Y=z-y,t=Math.max(0,Math.min(1,(X*dx+Y*dy)*inv))
   const d=(X-t*dx)**2+(Y-t*dy)**2
   if(d<distance)distance=d
  }
  const d=Math.sqrt(distance),t=Math.max(0,Math.min(1,(d-.69)/6.5))
  const blend=t*t*(3-2*t)
  return Math.round(255*(1-(1-floor)*blend))
 }
}
module.exports=ramp
