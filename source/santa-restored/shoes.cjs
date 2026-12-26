// 1K shoe atlas. Top: leather and outsole, middle: brass and toe bow,
// bottom: white pompom and red ankle strap. All colours are opaque.
const fs=require('fs'),{PNG}=require('pngjs'),path=require('path')
const who=process.argv[2],dir=process.argv[3],N=1024
const png=new PNG({width:N,height:N}),G=x=>Math.exp(-x*x),C=x=>Math.min(1,Math.max(0,x))
const mix=(a,b,t)=>a.map((v,k)=>v+(b[k]-v)*C(t))
const ramp=(x,a,b)=>{const t=C((x-a)/(b-a));return t*t*(3-2*t)}
const ruby=t=>mix([92,5,26],who==='Clo'?[211,38,57]:[221,24,58],t)
const brass=t=>mix([146,66,19],[255,218,111],t)
const ruffle=(x,y)=>{
 const k=Math.sin(77*x+6*Math.sin(y*19))+Math.cos(51*y+3*Math.sin(x*52))
 const l=.68+.11*k+.045*Math.cos(210*x+93*y)
 return mix([204,171,187],[255,250,252],l)
}
function shader(u,v){
 if(v<.565){
  const y=(u-.5)*160,z=88-v*160,start={GPT:-17,Gem:-9,Clo:2}[who]
  const arch=ramp(y,start,start+43),d=z-(7.9+34*arch)
  const sole=1-ramp(d,-.5,.3),heel=ramp(y,start+39,start+47)*(1-ramp(d,-8,-5))
  const edge=G((d-1.25)/.8),glint=G((z-17-30*arch)/4.4)*G((y+34)/37)+.67*G((y-46)/4)
  const l=.48+.13*Math.sin((y+25)/12)+.19*G((z-21-33*arch)/10)-.22*G(d/2.3)
  let p=mix(ruby(l),[255,118,131],.28*glint+.31*edge)
  const brown=mix([49,22,25],[108,59,46],.38+.24*G((d+3)/2)+.12*Math.cos(.21*y))
  return mix(p,brown,Math.max(sole*(1-heel),1-ramp(z,4,5)))
 }
 if(v<.79){
  let x=(u% .5)*2,t=(.675-v)*9
  if(u<.5)return mix(brass(.48+.29*Math.sin(t*4.8+x*2)+.25*Math.cos(x*17)),[255,250,214],.65*G((t-.42+.36*x)/.16))
  const satin=.44+.23*Math.cos(15*x+4*t)+.18*Math.sin(8*t-5*x)+.11*Math.cos(34*x)
  let p=who==='Clo'?brass(satin):mix([3,88,119],who==='Gem'?[123,222,255]:[74,239,232],satin)
  p=mix(p,[255,244,217],.35*G((t-.12+.2*Math.sin(14*x))/.093))
  if(who==='GPT')p=mix(p,ruffle(x,t),ramp(t,.12,.22))
  return p
 }
 if(u<.5)return ruffle(u,v)
 const h=(.9-v)*245
 return mix(ruby(.48+.22*Math.cos(h*.36)+.18*Math.sin(u*29)),[255,147,147],.42*G((Math.abs(h)-5.7)/.65))
}
for(let y=0;y<N;y++)for(let x=0;x<N;x++){
 const p=shader((x+.5)/N,(y+.5)/N),i=(x+y*N)*4
 for(let k=0;k<3;k++)png.data[i+k]=Math.round(p[k])
 png.data[i+3]=255
}
fs.writeFileSync(path.join(dir,'Shoes.png'),PNG.sync.write(png))
