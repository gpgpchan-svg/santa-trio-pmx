// Deterministic 1024² procedural swatches. Independent of the reference image, consistent under animation.
const fs=require('fs'),{PNG}=require('pngjs'),path=require('path')
const w=process.argv[2],dir=process.argv[3]
const N=1024,pi=Math.PI,s=Math.sin,c=Math.cos,clamp=x=>Math.min(1,Math.max(0,x)),g=t=>Math.exp(-t*t)
function draw(name,shader){
 const m=new PNG({width:N,height:N})
 for(let j=0;j<N;j++)for(let i=0;i<N;i++){
 const rgb=shader((i+.5)/N,(j+.5)/N,i,j),off=(j*N+i)*4
 for(let k=0;k<3;k++)m.data[off+k]=Math.round(Math.min(255,Math.max(0,rgb[k])))
 m.data[off+3]=255
 }
 fs.writeFileSync(path.join(dir,name+'.png'),PNG.sync.write(m))
}
function hash(i,j){let x=(Math.imul(i,1664525)^Math.imul(j,1013904223));x=Math.imul(x^(x>>>16),2246822507);return ((x^(x>>>13))>>>0)/4294967296-.5}
draw('Velvet',(u,v,i,j)=>{
 const a=(u-.5)/.68*2*pi
 let band=v<.49?0:v<.766?1:2
 let t=band===0?(v-.022)/.442:band===1?(v-.509)/.232:(v-.79)/.193
 const phase=band===0?11*a+.48*s(3*a+.62)+.19*c(t*3-3*a)+.27*t:band===1?2.25*pi*t+.68*c(3*a)+.43*s(4*a+2*t):t*23+.72*s(5*a+t)+.28*c(6*a-6*t)
 const micro=hash(i,j)*1.45+s(.55*j+2*a)*.37+hash(i>>2,j>>2)*.57
 const crease=g((c(phase)+1)/.26),pile=.5+.5*c(phase-.55)
 const mist=g((t-.3-.105*c(2*a)-.04*s(3*a))/.23)
 let l=.41+.18*pile+.14*mist-.17*crease-.16*g(t/.21)+.08*c(2*a-.2)
 if(band===1)l=.37+.27*g((t-.35-.07*c(3*a))/.19)+.10*pile-.16*crease+.15*c(2*a)
 if(band===2)l=.37+.16*pile+.11*mist+.12*s(2*a-.25)-.09*crease
 const silk=(.24+.76*mist)*Math.pow(pile,5)*.33
 return [84+125*l+35*silk+micro,3.5+16*l+19*silk+.62*micro,26+36*l+23*silk+.72*micro]
})
const params={GPT:[39,713,504],Gem:[35,718,504],Clo:[39,715,482]}[w]
function dermis(u,v,opened){
 const [a,h,c0]=params
 const top=v<.544,x=Math.abs((u-.5)*(top?285:236)),z=top?770-(v-.018)*300:605-(v-.565)*348
 if(u<.03||u>.97)return [252,222,219]
 let r=[252,222,219]
 const wash=(t,col)=>{t=clamp(t);r=r.map((val,k)=>val+(col[k]-val)*t)}
 // Subdued anime colours. These markings live only on the zero-alpha alternate parts.
 if(top){
  // Follow each character's sternum and the diverging curves of the two inner contours.
  // Keep shadows the same across both sheets at the join. The vertex normals still supply key light.
  const height={GPT:760,Gem:762,Clo:759}[w]
  const t=(height-z)/(height-h)
  const soft=q=>{const k=clamp(q);return k*k*(3-2*k)}
  const k=soft((t+.15)*3)*soft((1.44-t)*2.6)
  const S=w==='Gem'?.89:w==='Clo'?.76:1
  const dis=clamp(1-t)
  const curve=.38+11.7*dis*dis
  wash(.22*g((z-h-10)/26)*g((x-a)/26),[255,189,185])
  wash(.38*k*g(x/(5+curve*.91)),[202,124,119])
  wash(.42*S*k*g((x-curve)/(2.3+dis*2.4)),[194,111,110])
  wash(.30*S*k*g((x-curve)/(.63+dis*.82)),[142,77,83])
  wash(.31*k*g((x-curve-5.1)/4.8),[255,244,232])
  wash(.44*g((z-h-17+(x-a)**2*.012)/5.6)*g((x-a+8)/10),[255,245,234])
  const rim=h-12-12*s(x/(a*2)*pi)**2
  if(!opened)return r
  wash(.24*g((z-rim)/5.8)*g((x-a)/35),[195,115,119])
  const d=Math.hypot((x-a)*.96,(z-h)*1.03)
  wash(.16*g(d/14),[246,145,157])
  wash(.45*clamp((7.5-d)*.85),[225,119,138])
  wash(.69*g(d/2.9),[193,89,113])
  wash(.56*g((x-a+1)/1.12)*g((z-h-1.2)/.72),[255,218,215])
 }else{
  // Adult alternate layer. Coordinates are in the neutral PMX frame.
  const X=(u-.5)*236, h=z-c0, H=44
  const fade=t=>{const q=clamp(t);return q*q*(3-2*q)}
  const blend=fade((h+12)/15)*fade((70-h)/23)*fade((64-x)/28)
  wash(blend*(.22+.42*g((h-21)/24))*(.58+.42*g(x/27)),[247,208,204])
  const bend=clamp(1-(h/11.1)**2)
  if(h>-13 && h<18 && x<17){
   // Tapered rose wash. Use a fine central tone, avoiding any hard-edged outline.
   const edge=fade((h+12)/8)*fade((11.2-h)/6)
   const dx=X-.11*s(.47*h)
   wash(.16*g(x/4.3)*g(h/10.5),[234,150,148])
   wash(.23*g((x-1.32*bend)/.70)*bend,[229,148,151])
   wash(.50*g(dx/(.61+.21*bend))*edge,[185,118,119])
  }
  if(h>-.4 && h<H+2.4 && x<22){
   // Independently seeded quadratic strokes, broken into rows for bounded cost.
   const seed=w==='Clo'?721:w==='GPT'?313:153
   const shade=w==='Clo'?[118,108,102]:w==='GPT'?[117,112,112]:[122,114,108]
   let trans=1
   const first=Math.max(0,Math.floor((h-2)/4.02))
   for(let layer=first;layer<=Math.min(10,first+2);layer++){
    const num=5+Math.floor(layer*1.85)
    for(let n=0;n<num;n++){
     const id=seed+layer*41+n
     const root=2+(layer+.5+hash(id,3))*4.02
     const length=3.1+3.5*(.5+hash(id,7))
     const t=(root-h)/length
     if(t<=0||t>=1)continue
     const taper=fade(t*7)*fade((1-t)*3)
     const b=1.45+17.9*(root/H)**.96
     const sx=b*((n+.5+.89*hash(id,21))*2/num-1)
     const cx=sx+(.9*hash(id,6)-.055*sx)*t+4*t*(1-t)*(1.55*hash(id,11))
     const wid=(.154+.046*hash(id,4))*(.7+.3*taper)
     const a0=clamp(.64+hash(id,18)*.31)*taper*g((X-cx)/wid)
     trans*=1-a0
    }
   }
   wash(fade((h+.4)/3)*(1-trans),shade)
  }
 }
 return r
}
draw('Alternate',(u,v)=>dermis(u,v,false))
// The original game has just one alternate upper material. Put white trim and
// velvet in separate, padded chart rows beneath its original skin colours.
const read=name=>PNG.sync.read(fs.readFileSync(path.join(dir,name+'.png'))).data
const cloth=read('Velvet')
const px=(a,x,y)=>a.subarray((y*N+x)*4,(y*N+x)*4+3)
draw('Folded',(u,v,i,j)=>{
 if(v<.54)return dermis(u,v,true)
 if(v<.794){
  const field=Math.atanh(Math.max(-.95,Math.min(.988,(v-.56)/.21)))/.82
  const red=px(cloth,i,Math.floor(1024*(.624+.04*field)))
  const q=(field-.163)/.061
  const tone=({GPT:[40,205,218],Gem:[133,202,246],Clo:[240,170,64]})[w]
  const light=.74+.22*g((q-.25)/.72)+.33*g((q+.12)/.23)+.06*s(u*96)
  const strength=clamp((1.07-Math.abs(q))*6)
  return Array.from(red,(a,k)=>a*(1-strength)*(1-.34*g((q-1.11)*3))+strength*(tone[k]*light+63*g((q+.12)/.18)))
 }
 const t=(v-.805)/.172
 const a=hash(i>>1,j>>2)*3+hash(i,j)*4+hash(i>>2,j>>3)*3
 const nap=2.6*c(.87*i+.21*j)+1.3*s(.53*i+.3*j)+1.7*c(.32*i-.04*j)+2.3*c(i*.15+s(j*.103))
 const l=-14*t+4*g((t-.27)*7)-15*g((t-.97)*7)+nap+a
 return [253+l*.75,241+l,251+l*.77]
})
