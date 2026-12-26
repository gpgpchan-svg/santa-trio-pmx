// PMX face UV bake. Retain the original R1C lip paint, unify the shading above and below the orbit.
const {PNG}=require('pngjs'), fs=require('fs'),rows=require('./curves.json')
const clamp=(q,a=0,b=1)=>Math.min(b,Math.max(a,q)),mix=(a,b,f)=>a.map((t,i)=>t+(b[i]-t)*clamp(f))
const smooth=(a,b,x)=>{const t=clamp((x-a)/(b-a));return t*t*(3-2*t)}
const bell=(x,sd=1)=>Math.exp(-x*x/(sd*sd))
const lerp=(a,b,t)=>a+t*(b-a)
const src=process.env.SANTA_R1||'../santa-trio'
for (let name of process.argv.slice(2)){
 const c=rows[name],G=name==='Gem',P=name==='GPT'
 const face=PNG.sync.read(fs.readFileSync(src+'/rig/paint/maps/'+name+'.png'))
 const [mx,s,z0,my]=G?[624,5.57,841,953]:P?[644,6.39,842.14,993]:[555,6.35,842.14,961]
 let o=new PNG({width:1024,height:1024})
 function value(x,y,j){return face.data[(1024*y+x)*4+j]}
 function paint(x,z){
  const a=clamp((mx+x*s)*1024/1254-.5,1,1021)
  const b=clamp((my+(z0-z)*(G?5.23:P?6.88:6.17))*1024/1254-.5,1,1021)
  const i=Math.floor(a),k=Math.floor(b)
  return [0,1,2].map(j=>lerp(lerp(value(i,k,j),value(i+1,k,j),a-i),lerp(value(i,k+1,j),value(i+1,k+1,j),a-i),b-k))
 }
 function sample(k,a){
  let i=0;while(i<c.a.length-2&&a>=c.a[i+1])i++
  return c[k][i]+clamp((a-c.a[i])/(c.a[i+1]-c.a[i]))*(c[k][i+1]-c[k][i])
 }
 function diffuse(x,z){
  const a=Math.abs(x),hi=sample('hi',a),lo=sample('lo',a),rim=sample('rim',a),side=smooth(31,51,a)
  const inrange=smooth(c.a[0]-1.4,c.a[0]+5,a)*smooth(40,27,a)
  let base=mix([255,221,216],[248,186,190],.7*bell(a-27,15)*bell(z-lo+4.5,8.8)+.23*side)
  let contact=bell(z-rim,2.25)*.45+bell(z-hi,3.4)*.21+.32*bell(z-lo-.5,1.65)
  base=mix(base,[185,87,102],inrange*contact)
  const crease=hi+4.7+.03*(a-19)
  base=mix(base,[164,76,88],.31*bell(z-crease,.21)*inrange)
  base=mix(base,[255,229,217],.37*bell(z-crease+.5,.35)*inrange)
  base=mix(base,[149,61,77],inrange*bell(z-lo+.01,.31)*.86)
  base=mix(base,[204,127,137],.27*side+.21*smooth(883,909,z))
  base=mix(base,[248,164,159],.36*bell(x,4)*bell(z-857.2,5.6))
  base=mix(base,[252,251,242],.82*bell(x,1.49)*bell(z-861.4,1.68))
  base=mix(base,[255,240,232],.62*bell(x,1.22)*bell(z-867.8,8.1))
  base=mix(base,[170,80,82],.7*bell(x,.257)*bell(z-856.0,1.01))
  base=mix(base,[234,165,164],.33*bell(z-825,6.1))
  if(a<24&&z<855&&z>826)base=mix(base,paint(x,z),smooth(15.2,10,a)*smooth(851,846,z)*smooth(831,837,z))
  return base
 }
 for(let j=0;j<1024;j++)for(let i=0;i<1024;i++){
  const a=diffuse((i+.5-512)/9,931-(j+.5)/9),ix=(j*1024+i)*4
  for(let k=0;k<3;k++)o.data[ix+k]=clamp(Math.round(a[k]),0,255)
  o.data[ix+3]=255
 }
 fs.writeFileSync('work/'+name+'/Dermis.png',PNG.sync.write(o))
}
