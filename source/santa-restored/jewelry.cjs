// One 1K atlas, with a shaped gold setting around each projected enamel piece.
const {PNG}=require('pngjs'),fs=require('fs'),path=require('path')
const N=1024,m=new PNG({width:N,height:N}),maps=JSON.parse(fs.readFileSync(0,'utf8'))
const g=x=>Math.exp(-x*x),cl=x=>Math.max(0,Math.min(1,x)),rgb=(a,b,t)=>a.map((v,k)=>v+(b[k]-v)*cl(t))
const c=Math.cos,s=Math.sin,h=Math.hypot,pi=Math.PI
function border(f){
 const n=342,d=new Float32Array(n*n)
 for(let [[x,y],[u,v],[w,z]] of f){
  const r=u-x,t=v-y,p=w-x,q=z-y,D=r*q-t*p
  if(Math.abs(D)<1e-12)continue
  for(let j=Math.floor(n*Math.min(y,v,z));j<n*Math.max(y,v,z);j++)
   for(let i=Math.floor(n*Math.min(x,u,w));i<n*Math.max(x,u,w);i++){
    const a=(i+.5)/n-x,b=(j+.5)/n-y,e=(a*q-b*p)/D,l=(b*r-a*t)/D
    if(e>=0&&l>=0&&e+l<=1)d[j*n+i]=999
   }
 }
 for(let t of [1,-1])for(let i=t===1?n:n*(n-1)-1;i>=n&&i<n*(n-1);i+=t)if(i%n&&i%n!==n-1)d[i]=Math.min(d[i],1+d[i-t],1+d[i-n*t],1.414+d[i-n*t-1],1.414+d[i-n*t+1])
 return (u,v)=>d[Math.floor(v*n)*n+Math.floor(u*n)]
}
for(let k in maps)maps[k]=border(maps[k])
function shade(k,u,v){
 const x=(u-.5)/.464,y=(.5-v)/.464,r=h(x,y),a=Math.atan2(y,x)
 const h1=g((x+.36)*4.9)*g((y-.45)*4.9),h2=g((x-.44)*8)*g((y+.49)*9)
 let l=.5+.34*y-.10*x+.14*c(5*y-2*x)-.39*g((y-.22*x+.26)*4)-.35*g((r-.94)*15)+.45*g((y+.74)*9)
 let light=h1+1.5*h2+.26*g((r-.81)*24)*cl(y-x+.5)
 if(k>=6&&maps[k]){
  const d=maps[k](u,v)
  l=.62-.29*c((x+1.8*y)*6)-.48*g((d-15)/3)+.24*g((d-5)/3)
  light=.9*g((d-5.2)/2.2)+.55*g((y-x-.67)*8)
  if(d>14){
   const ramp=cl(.48+.62*x-.3*y+.16*c(3.8*x-y*2))
   let gem=rgb([14,207,191],[97,121,243],ramp)
   gem=rgb(gem,[249,142,196],cl(x*2+y*.6)*.87)
   gem=rgb(gem,[254,225,105],cl(-x*2+y)*.76)
   gem=rgb(gem,[2,29,105],.47*g((d-16)/5)+.27*cl(-y+.15))
   const line=.22*Math.pow(c(2*a+.22*r),18)*cl(2-3*r)
   return rgb(gem,[249,254,255],.54*g((d-21)/2)+line+.36*g((y-.14*x-.25)*10)+h1+.65*g(15*(x-.14))*g(15*(y+.1)))
  }
 }
 let pair=[[[100,42,19],[255,196,77]],[[5,46,68],[36,224,224]],[[122,29,11],[251,129,64]],[[4,36,85],[24,202,223]],[[53,1,23],[168,19,46]],[[167,111,91],[255,246,219]]][k]||[[117,47,12],[255,199,81]]
 if(k===3||k===4){l=.58+.16*s(6*x+2*y)+.22*y-.22*g(5*(y+.15*c(2*x)))+.2*g((x-.6)*6);light*=.35}
 if(k===5)l=.78+.14*y-.19*x+.09*s(5*x)-.41*g((r-.92)*10)
 const col=rgb(pair[0],pair[1],l)
 return rgb(col,[255,253,231],light+.21*g((y-x*.16-.63)*9))
}
for(let j=0;j<N;j++)for(let i=0;i<N;i++){
 const u=3*(i+.5)/N,v=3*(j+.5)/N,col=shade(Math.floor(v)*3+Math.floor(u),u%1,v%1)
 for(let k=0;k<3;k++){if(!Number.isFinite(col[k]))throw Error("nonfinite jewel");m.data[(j*N+i)*4+k]=Math.round(col[k])}
 m.data[(j*N+i)*4+3]=255
}
fs.writeFileSync(path.join(process.argv[2],'Jewels.png'),PNG.sync.write(m))
