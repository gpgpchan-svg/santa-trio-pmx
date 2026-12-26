/* Original hand-calibrated leather + satin gold, front and back and buckle. */
const fs=require('fs'),{PNG}=require('pngjs'),path=require('path')
const [who,out]=process.argv.slice(2),N=1024,png=new PNG({width:N,height:N})
const [xc,zc,w,h,b,keeper]={
 GPT:[0,640,12.7,12.7,3.65,19.5],
 Gem:[0,637.95,17.3,14.5,4.9,22.1],
 Clo:[-2.24,639.95,16.35,13.3,3.85,17.95]
}[who]
const sat=x=>Math.max(0,Math.min(1,x)),g=x=>Math.exp(-x*x),c=Math.cos,s=Math.sin
const mix=(a,b,t)=>a.map((q,k)=>q+(b[k]-q)*sat(t))
function rounded(x,y,hw,hh,r){
 let u=Math.abs(x)-hw+r,v=Math.abs(y)-hh+r
 return Math.min(0,Math.max(u,v))+Math.hypot(Math.max(0,u),Math.max(0,v))-r
}
function gold(x,y,D){
 const t=-D/b
 const ridge=g((t-.39)/.25), flash=g((x-.28*y+6.7)/3.6)+.48*g((x-.4*y-11)/1.55)
 let glow=.36+.12*c(.55*y+.07*x)+.15*s(.41*x)+.009*y+.12*c(.86*y)+.24*ridge+.28*flash
 glow-=.48*g(t/.095)+.46*g((1-t)/.12)
 let q=mix([99,43,19],[255,187,79],glow)
 q=mix(q,[255,239,178],.52*flash+.38*g((t-.25)*16)+.28*g((t-.77)*15)+.23*g((y-h+1)/.5))
 return q
}
function shade(u,v,i,j){
 const buckle=v>.685,front=v<.334
 const X=(u-.5)*(buckle?48:158),Z=640+((buckle?.837:front?.166:.501)-v)*(buckle?134:113)
 const x=X-xc,y=Z-zc
 const frame=rounded(x,y,w,h,3.4)
 const stem=rounded(x+w-4.2,y,5.3,1.16,1.05)
 const pin=mix([95,43,20],[254,180,77],.78*g((y+.06)/.72)+.12*s(x))
 const tine=mix(pin,[255,243,202],.95*g((y-.41)/.21))
 if(buckle)return Math.abs(y)<1.42&&x< -w+b+2&&x> -w+.15||Math.abs(y)<3&&x<0&&x> -w+b+1?tine:gold(x,y,frame)
 const abs=Math.abs(X), low=who==='GPT'?628+.055*abs:627.28
 const high=who==='GPT'?651.4+.02*abs:who==='Gem'?648.6:650.16
 const ty=(Z-low)/(high-low),d=Math.min(high-Z,Z-low)
 const gran=(((Math.imul(i+65,19863)^Math.imul(j+232,46391))&255)/91-1.4)+1.2*s(.74*j+.46*c(.83*i))
 let gloss=.16+.22*g((ty-.63)/.59)+.23*g((X+23)/10)+.06*c(.24*X)+.16*g((abs-53)/4)+.18*g((X-14)/9)
 if(front){
  gloss+=.36*g((x+2)/5.4)-.17*g((Math.abs(x)-w)/4.5)
  gloss-=.13*g((X-keeper)/4)
 }
 let col=mix([32,14,20],[119,76,66],gloss).map(a=>a+gran)
 function over(t,color){col=mix(col,color,t)}
 over(.7*sat((1-d)*1.25),[19,8,14])
 over(.25*g((d-1.25)/.39),[195,130,98])
 over(.34*g((d-2.43)/.28),[23,8,12])
 over(.23*g((d-2.09)/.24)*sat(1.6*c(X*1.83)+.63),[222,163,116])
 if(!front)return col
 for(let n=0;n<2;n++){
  const dist=Math.hypot((x+w+8.8+n*13.5)*1.12,y)
  over(.64*g((dist-1.45)/.67),y<0?[166,111,90]:[33,12,16])
  over(sat((1.46-dist)*3),[15,6,10])
 }
 const band=Math.abs(X-keeper)
 over(.68*g((band-3)/1.2),[19,8,12])
 over(sat((3.17-band)*3),mix([45,22,25],[134,85,75],.26+.47*g((X-keeper+1.15)/1.6)-.3*g((band-2.4)/.4)))
 over(.7*g(frame/1.3)+.57*g((frame+b)/1.33),[17,7,11])
 over(.77*g((x+w-6)/5.8)*g((y+.84)/1.32),[16,6,7])
 if(who==='Gem'&&Math.abs(x)<10&&Math.abs(y)>h-b+.18&&frame<-.2)col=gold(x,y,frame)
 if(who==='Gem'&&x< -w+8.0)over(sat((-stem+.07)*4),tine)
 return col
}
for(let j=0;j<N;j++)for(let i=0;i<N;i++){
 const off=(j*N+i)*4,col=shade((i+.5)/N,(j+.5)/N,i,j)
 for(let k=0;k<3;k++)png.data[off+k]=Math.round(255*sat(col[k]/255))
 png.data[off+3]=255
}
fs.writeFileSync(path.join(out,'Strap.png'),PNG.sync.write(png))
