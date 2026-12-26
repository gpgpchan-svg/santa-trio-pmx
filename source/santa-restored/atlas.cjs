// Generate PMX material lookup coordinates in the same local frame as the original Tripo mesh.
// There are no graphics layers in the viewport. All gradients live on the 3D surfaces.
const inner=require('./inside.cjs')
const fs=require('fs'),{PNG}=require('pngjs'),rows=require('./curves.json')
const clamp=(q,a=0,b=1)=>Math.min(b,Math.max(a,q)),mix=(a,b,f)=>a.map((t,i)=>t+(b[i]-t)*clamp(f))
const plus=(a,b,f=1)=>a.map((t,i)=>t+b[i]*f),mul=(a,f)=>a.map(t=>t*f)
const smooth=(a,b,x)=>{const t=clamp((x-a)/(b-a));return t*t*(3-2*t)}
const bell=(x,sd=1)=>Math.exp(-x*x/(sd*sd))
const dot=(x,y,a,b,rx,ry=rx)=>smooth(1.07,.86,Math.hypot((x-a)/rx,(y-b)/ry))
for (const [name,c] of Object.entries(rows)){
 if(process.argv.length>2&&!process.argv.includes(name))continue
 const alpha=require('./fade.cjs')(name,c,Number(process.env.TIP_ALPHA||.54))
 let o=new PNG({width:1024,height:1024})
 let G=name==='Gem',P=name==='GPT'
 function sample(k,a){
  let i=0;while(i<c.a.length-2&&a>=c.a[i+1])i++
  return c[k][i]+clamp((a-c.a[i])/(c.a[i+1]-c.a[i]))*(c[k][i+1]-c[k][i])
 }
 const frost=P?[73,255,250]:G?[97,243,255]:[255,221,145],light=P?[170,255,248]:G?[180,255,255]:[255,242,199],dark=P?[22,19,42]:G?[30,17,52]:[42,20,36]
 function material(u,v){
  if(v<336){
   const whiteOnly=G&&u<121
   const X=whiteOnly?((u-16)/2.50+6):(u-512)/11,a=Math.abs(X),z=890-v/11
   let [x0,z0,rx,rz]=c.iris
   let hi=sample('hi',a),lo=sample('lo',a)
   let x=(X-Math.sign(X)*x0)/rx,y=(z-z0)/rz
   let rr=Math.hypot(x,y),t=Math.atan2(y,x)
   const side=smooth(6,12,Math.abs(a-x0))
   let white=mix([253,242,244],[201,158,171],side*.65)
   const depth=hi-z,g=smooth(4.2,-.25,depth)
   white=mix(white,[116,70,96],g*.68+.2*side)
   white=mix(white,[187,116,130],.64*bell(z-lo,.51))
   if(whiteOnly)return white
   let iris=mix(c.deep,c.color,smooth(.47,-.18,y))
   iris=mix(iris,frost,smooth(-.10,-.73,y)*.97)
   let ray=.5*Math.sin(t*24)+.27*Math.sin(t*43+.8)+.17*Math.sin(t*78-3*rr)+.18*Math.sin(t*11)
   iris=mul(iris,1+ray*.18*bell(rr-.69,.32))
   iris=mix(iris,dark,.46*bell(rr-.49,.042))
   iris=mix(iris,light,.76*bell(rr-.70,.14)*bell(y+.6,.32)*(.67+ray*.30))
   iris=mix(iris,mix(c.deep,dark,.3),smooth(.89,.995,rr)*.99)
   iris=mix(iris,dark,.37*bell(rr-.98,.034))
   const pup=Math.hypot(x/.227,(y-.044)/.34)
   iris=mix(iris,mix(dark,c.deep,.32),smooth(1.12,.90,pup))
   iris=mix(iris,light,.4*bell(x,.22)*bell(y-.21,.13))
   iris=mix(iris,dark,.39*smooth(2.7,-.18,depth))
   iris=mix(iris,[216,238,255],.34*bell(x+.19,.30)*bell(y-.235,.16))
   iris=mix(iris,[255,254,253],dot(x,y,-.18,.246,.135,.119))
   iris=mix(iris,[248,254,255],dot(x,y,.435,-.24,.063))
   iris=mix(iris,[255,255,255],dot(x,y,-.42,.12,.034))
   iris=mix(iris,light,.92*dot(x,y,.69,-.39,.188,.032))
   iris=plus(iris,[10,14,21],bell(x+.48,.28)*bell(y+.45,.1))
   return mix(white,iris,smooth(1.02,.985,rr))
  }
  if(u<552)return inner(u,v)
  if(u<566){
   const a=u/10,z=940-v/11,hi=sample('hi',a),lo=sample('lo',a),rim=sample('rim',a)
   const inrange=smooth(c.a[0]-3,c.a[0]+6,a)*smooth(41,29,a)
   let base=mix([255,217,211],[255,192,197],.7*bell(a-25,11)*bell(z-lo+3.5,6.9))
   let contact=bell(z-rim,2.6)*.46+bell(z-hi,3.2)*.25+.35*bell(z-lo-.45,1.55)
   base=mix(base,[191,99,115],inrange*contact)
   const crease=hi+4.3+.037*(a-16)
   base=mix(base,[147,68,85],.65*bell(z-crease,.22)*inrange)
   base=mix(base,[255,228,213],.45*bell(z-crease+.5,.38)*inrange)
   base=mix(base,[147,69,87],inrange*bell(z-lo+.01,.31)*.74)
   base=mix(base,[209,138,147],.29*smooth(29,43,a))
   base=mix(base,[240,148,156],.27*bell(a,4)*bell(z-863.5,5))
   return base
  }
  if(v<655){
   let a=(u-572)/9,z=928-v/10,hi=sample('hi',a)
   let base=P?[39,18,33]:G?[46,20,34]:[55,26,39]
   let rim=P?[117,51,73]:G?[125,47,55]:[127,62,68]
   base=mix(base,rim,.66*bell(z-hi-1.64,.61)*bell(a-28,10)+.22*bell(z-hi-2.66,1.8))
   base=mix(base,[105,48,62],.6*smooth(19,10,a)+.38*smooth(37,c.tip,a))
   const outer=smooth(28,38,a)
   const margin=bell(z-hi-1.1,.76)
   const shade=.27+.095*Math.sin(a*.9+.87*(z-hi))+.085*Math.cos(1.8*a+z)
   base=mix(base,[151,71,88],shade*outer*.72+.33*margin*bell(a-25,6))
   base=mix(base,[200,133,136],.55*smooth(37,c.tip,a)+.40*smooth(17,11,a))
   base=mix(base,[158,76,82],.36*smooth(19,10,a))
   const strata=Math.pow(Math.sin(a*.95+(z-hi)*1.68),6)
   base=mix(base,[170,88,94],(.17+.24*strata)*smooth(30,38,a)*smooth(hi-.2,hi+2.7,z))
   base=mix(base,[228,164,161],smooth(17.1,12,a)*smooth(hi+.65,hi-1,z)*.84)
   if(P)base=mix(base,[241,187,184],smooth(16.0,12.3,a)*smooth(hi+.9,hi-.35,z)*.91)
   return base
  }
  if(v<768)return mix([145,68,75],[218,137,140],.55*bell(u-770,155))
  return mix(mul(c.brow,1.03),mul(c.brow,1.46),smooth(930,820,v)*.76+.18*bell(u-690,75))
 }
 for(let j=0;j<1024;j++)for(let i=0;i<1024;i++){
  const a=material(i+.5,j+.5),ix=(j*1024+i)*4
  for(let k=0;k<3;k++)o.data[ix+k]=clamp(Math.round(a[k]),0,255)
  o.data[ix+3]=alpha(i+.5,j+.5)
 }
 fs.mkdirSync('work/'+name,{recursive:true});fs.writeFileSync('work/'+name+'/Ocular.png',PNG.sync.write(o))
}
