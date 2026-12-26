// Dedicated velvet atlas. No geometry, alpha, rig or material-name changes.
const fs=require('node:fs'),path=require('node:path'),{PNG}=require('pngjs')
const {who,lo,size,z,width,angle}=JSON.parse(fs.readFileSync(0,'utf8'))
const dir=process.argv[2],n=1024,src=PNG.sync.read(fs.readFileSync(path.join(dir,'Velvet.png')))
if(src.width!==n||src.height!==n) throw Error('Expected 1024-square Velvet.png')
const out=new PNG({width:n,height:n})
const colors={
 GPT:[[19,103,125],[84,220,227],[227,255,255]],
 Gem:[[56,119,171],[148,214,251],[246,255,255]],
 Clo:[[137,66,27],[247,184,78],[255,247,191]]
}[who]
const sat=t=>Math.min(1,Math.max(0,t)),ease=t=>sat(t)**2*(3-2*sat(t)),bell=t=>Math.exp(-t*t)
const mix=(a,b,t)=>a+(b-a)*t
for(let x=0;x<n;x++){
 const a=angle[x],fade=1-ease((a-1.04)/.14)
 const shine=.94+.06*Math.cos(9*a-.4),radius=.5*width[x]
 const u=(lo[0]+size[0]*(x+.5)/n)*n-.5,i=Math.floor(u),du=u-i
 for(let y=0;y<n;y++){
  const v=lo[1]+size[1]*(y+.5)/n,j=Math.floor(v*n-.5),dv=v*n-.5-j
  const q=(766-(v-.509)*146/.232-z[x])/radius
  const bevel=.43+.54*bell((q-.08)/.72),sparkle=.87*bell((q-.31)/.265)+.12*bell((q+.65)/.09)
  const metal=fade*ease((1.04-Math.abs(q))/.14)
  const shadow=fade*(.46*bell((q+1.10)/.33)+.29*bell((q-1.01)/.23)+.13*bell((q+1.32)/.68))
  const s=4*(j*n+i),d=4*(y*n+x),b=src.data
  for(let c=0;c<3;c++){
   const r=s+c,base=mix(mix(b[r],b[r+4],du),mix(b[r+4*n],b[r+4*n+4],du),dv)
   const paint=mix(mix(colors[0][c],colors[1][c],bevel),colors[2][c],sparkle)*shine
   out.data[d+c]=Math.round(mix(base*(1-shadow),paint,metal))
  }
  out.data[d+3]=255
 }
}
fs.writeFileSync(path.join(dir,'Piping.png'),PNG.sync.write(out))
