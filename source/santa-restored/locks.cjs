const fs=require('fs'),{PNG}=require('pngjs')
const clamp=(q,a=0,b=1)=>Math.min(b,Math.max(a,q)),mix=(a,b,f)=>a.map((t,i)=>t+(b[i]-t)*clamp(f)),mul=(a,t)=>a.map(s=>s*t)
const smooth=(a,b,x)=>{const t=clamp((x-a)/(b-a));return t*t*(3-2*t)}
const bell=(x,sd=1)=>Math.exp(-x*x/(sd*sd)),sin=Math.sin,abs=Math.abs
for (let name of process.argv.slice(2)){
 const root='work/'+name+'/',raw=fs.readFileSync(root+'fringe.bin'),attrs=new Float32Array(raw.buffer,raw.byteOffset,raw.byteLength/4)
 const G=name==='Gem',P=name==='GPT'
 const img=PNG.sync.read(fs.readFileSync((process.env.SANTA_R1||'../santa-trio')+'/rig/paint/maps/'+(G?'GemFringe':name)+'.png'))
 const silk=PNG.sync.read(fs.readFileSync((process.env.SANTA_R1||'../santa-trio')+'/rig/paint/maps/Silk.png'))
 function oldWave(x,y,z){
  const s=.925*Math.tanh((x+.29*y+3*Math.sin(z/20))/118)
  const h=G?(955-z)/194:(966-z)/(P?356:341)
  const u=((G?0:P?1:2)+.5+.465*s)/3,v=.015+.72*clamp(h)
  const j=4*(Math.floor(u*1024)+1024*Math.floor(v*1024))
  return [silk.data[j],silk.data[j+1],silk.data[j+2]]
 }
 function tex(u,v){
  let i=clamp(Math.floor(u*1024),0,1023),j=clamp(Math.floor(v*1024),0,1023),k=(j*1024+i)*4
  return [img.data[k],img.data[k+1],img.data[k+2]]
 }
 const mid=G?[255,179,143]:P?[213,191,223]:[226,185,184]
 const warm=G?[255,223,191]:P?[241,221,244]:[255,229,217]
 const deep=G?[163,69,62]:P?[105,71,117]:[138,74,79]
 const light=G?[255,245,231]:P?[255,249,255]:[255,251,243]
 function color(i){
  const x=attrs[i],y=attrs[i+1],z=attrs[i+2],a=abs(x+1),k=attrs[i+3],e=attrs[i+4],occ=attrs[i+5],u=attrs[i+6],v=attrs[i+7]
  const f=k+.021*(z-910)*sin(k*.46)+.0024*(z-909)**2*sin(k*.087)
  const streak=.45*sin(f*1.73+.37)+.27*sin(f*3.6+3.7)+.14*sin(f*5.7)+.22*sin(f*.68)
  const micro=.57*sin(k*9.5)+.27*sin(k*11.7)+.13*sin(k*19.2)
  const dip=.35*bell(e,.5)+.57*occ+.07*(1+streak)+.08*smooth(38,54,a)
  let base=mix(mid,deep,dip)
  const sheen=bell(z-907+.004*x*x+sin(.43*k)*.9,8.7)
  base=mix(base,warm,(.19+.23*streak+.083*micro)*(.72+.28*e)+.12*bell(z-877,9))
  base=mix(base,light,Math.pow(e,1.5)*(.49*sheen+.23*bell(z-889,22))*(1-.85*occ))
  base=mix(base,light,.50*sheen*(.65+.33*streak+.14*micro)*smooth(.47,.95,e))
  base=mix(base,deep,.13*bell(streak+.7,.136)*(1-.4*sheen))
  base=mix(base,warm,.19*(1-Math.abs(Math.cos(k*.5)))**4)
  const t=smooth(912,930,z)*(1-smooth(32,52,a))*(1-smooth(-11,4,y))
  if(t>0)base=mix(base,tex(u,v),t)
  let away=Math.max(smooth(G?0:10,G?14:24,y),smooth(48,59,a),smooth(853,827,z))
  if(away>0)base=mix(base,oldWave(x,y,z),away)
  return base
 }
 let out=new PNG({width:1024,height:1024})
 for(let i=0;i<1048576;i++){
  let rgb=color(i*8)
  for(let c=0;c<3;c++)out.data[i*4+c]=clamp(Math.round(rgb[c]),0,255)
  out.data[i*4+3]=255
 }
 fs.writeFileSync(root+'/'+'Fringe.png',PNG.sync.write(out))
}
