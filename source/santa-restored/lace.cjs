/* Self-contained original thread, scallop and rosette shader. */
const {PNG}=require('pngjs'),fs=require('fs'),path=require('path')
const [actor,out]=process.argv.slice(2),N=1024
const [base,pile,thread,pearl]={
 GPT:[[5,23,32],[12,59,65],[51,126,133],[164,232,221]],
 Gem:[[19,13,44],[49,39,87],[117,107,164],[219,225,250]],
 Clo:[[34,6,24],[79,17,40],[161,88,80],[250,212,157]]
}[actor]
const png=new PNG({width:N,height:N}),pi=Math.PI,c=Math.cos,s=Math.sin
const G=x=>Math.exp(-x*x),sat=x=>Math.max(0,Math.min(1,x))
function sample(u,v,i,j){
 let y=Math.min(v,90-v),x=u*(v<45?9:5),q=x-Math.round(x)
 const a=2*pi*x,phi=pi*u,phase=11*phi-.22*c(v*.13)+.19*c(4*phi+.1*v)
 const sheen=G((v-31-9*c(2*phi))*.046)
 const l=.36+.16*c(phase)+.17*sheen+.11*c(2*phi)-.22*G((y-12)*.26)+.03*c(v*.4)
 const grain=((Math.imul(i+1701,j+6921)^Math.imul(i-23,1783715))&255)/118-1
 const col=base.map((b,k)=>b+(pile[k]-b)*l+grain+.43*c(.22*i-.48*j))
 if(y>19)return col
 function blend(t,color){t=sat(t);for(let k=0;k<3;k++)col[k]+=(color[k]-col[k])*t}
 const edge=11.4+2.3*c(a), d=y-edge
 const net=Math.max(G(c(3*a+y*.72)*5.2),G(c(3*a-y*.72)*5.2))
 blend(.24*net*sat(1-d)*sat(y-2),thread)
 blend(.8*G((y-1.65)*1.05)+.7*G((d+1.6)*2.7)+.86*G(d*1.7),thread)
 blend(.58*G((y-1.34)*3.2)+.39*G((d-.2)*3),pearl)
 const px=26*q,py=y-7.6,r=Math.hypot(px,py),t=Math.atan2(py,px)
 const petal=3.4+1.05*c(6*t)
 blend(.75*G((r-petal)*1.53)+.52*G((r-.59*petal)*2)+.6*G(r/1.29),thread)
 blend(.51*G((r-petal)*2.96)+.84*G(r/.86),pearl)
 const leaf=Math.hypot((Math.abs(px)-7.96)*.34,(y-6.33+.29*(Math.abs(px)-7.96))*.72)
 blend(.82*G((leaf-1)*3.2)+.51*G(leaf*1.6),thread)
 blend(.72*G((d-1.32)*2.4)*Math.pow(.5+.5*c(8*a),3),pearl)
 return col
}
for(let j=0;j<N;j++)for(let i=0;i<N;i++){
 const b=(j*N+i)*4, col=sample(((i+.5)/N-.03)/.94,((j+.5)/N-.05)*100,i,j)
 for(let k=0;k<3;k++)png.data[b+k]=Math.round(255*sat(col[k]/255))
 png.data[b+3]=255
}
fs.writeFileSync(path.join(out,'Lace.png'),PNG.sync.write(png))
