/* Local color-only UV projection from the exact independent Tripo part views. */
const fs=require('fs'),{PNG}=require('pngjs'),sharp=require('sharp')
process.chdir(__dirname)
const clamp=(a,b=0,c=1)=>Math.max(b,Math.min(c,a))
function fade(a,b,x){let t=clamp((x-a)/(b-a));return t*t*(3-2*t)}
function mix(a,b,t){if(t<=0)return a;if(t>=1)return b;return a.map((v,i)=>v+(b[i]-v)*t)}
const names=['front','left','back','right']
function load(name,isBody){
 const {width:w,height:h,data:d}=PNG.sync.read(fs.readFileSync(name))
 let mask=new Uint8Array(w*h), q=new Int32Array(w*h),minX=w,minY=h,maxX=0,maxY=0,end=0
 for(let y=0;y<h;y++)for(let x=0;x<w;x++){
  let i=y*w+x,o=i*4,r=d[o],g=d[o+1],b=d[o+2]
  if(Math.max(r,g,b)-Math.min(r,g,b)>17 || Math.max(r,g,b)<177 || (Math.max(r,g,b)>221 && (isBody ? Math.abs(x-w*.5)<.07*w && y<h*.17 : Math.abs(x-w*.5)<.18*w && y>.3*h && y<.62*h))){
   mask[i]=1;minX=Math.min(x,minX);maxX=Math.max(x,maxX);minY=Math.min(y,minY);maxY=Math.max(maxY,y)
  }
 }
 // Only external neutral backdrop belongs to the void. Keep whitespace inside the subject.
 let sky=new Uint8Array(w*h);q[end++]=0;sky[0]=1
 for(let k=0;k<end;k++)for(let b of [q[k]+w,q[k]-w,q[k]+1,q[k]-1]){
  if(b<0||b>=w*h||sky[b]||mask[b]||Math.abs(q[k]%w-b%w)>1)continue
  sky[b]=1;q[end++]=b
 }
 for(let i=0;i<w*h;i++)mask[i]=sky[i]?0:1
 end=0
 // Propagate closest interior texture colors across the silhouette to prevent gray seams.
 for(let t=0;t<(isBody?1:2);t++){
  let prev=mask;mask=new Uint8Array(w*h)
  for(let i=w;i<w*(h-1);i++)if(prev[i]&&prev[i+1]&&prev[i-1]&&prev[i+w]&&prev[i-w])mask[i]=1
 }
 for(let i=0;i<w*h;i++)if(mask[i])q[end++]=i
 for(let k=0;k<end;k++){
  let a=q[k]
  for(let b of [a+w,a-w,a+1,a-1]){
   if(b<0||b>=w*h||mask[b]||Math.abs(a%w-b%w)>1)continue
   mask[b]=1;q[end++]=b
   for(let j=0;j<3;j++)d[4*b+j]=d[4*a+j]
  }
 }
 function sample(u,v){
  let x=clamp(minX+(maxX-minX)*u,0,w-1.01),y=clamp(maxY-(maxY-minY)*v,0,h-1.01)
  let a=x|0,b=y|0,i=4*(b*w+a),fx=x-a,fy=y-b,cols=[]
  for(let c=0;c<3;c++){
   let k=i+c,l=k+w*4
   cols[c]=((1-fx)*d[k]+fx*d[k+4])*(1-fy)+((1-fx)*d[l]+fx*d[l+4])*fy
  }
  return cols
 }
 sample.bb=[minX,minY,maxX,maxY]
 return sample
}
const id=process.argv[2]
const {p,n,f,uv,g,spans,upperRim}=JSON.parse(fs.readFileSync('cache/'+id+'.json'))
const res=1024
const sets=['head','body'].map((part,t)=>{
 let M=p.filter((pt,i)=>g[i]===t)
 let span=spans?spans[t]:[0,1,2].map(k=>Math.max(...M.map(pt=>pt[k]))-Math.min(...M.map(pt=>pt[k])))
 let views=names.map(dir=>load('inputs/'+id+'-'+part+'/'+dir+'.png',t))
 console.log(id,part,views.map(v=>v.bb.join(',')).join(' '))
 return {span,views}
})
function shader(x,y,z,nx,ny,nz,k){
 if(k===2){
  // Restore the fabric sample on the lower edge, shade from the neck to the underside of the jaw.
  const phi=x*2*Math.PI,t=y,throat=shader(z,nx,ny,0,0,nz,1)
  // Continue the colour from the actual underside of the head onto the new ring.
  let j=1
  while(j<upperRim.length-1 && x>upperRim[j][0])j++
  const a=upperRim[j-1],b=upperRim[j]
  const [,hx,hy,hz]=mix(a,b,clamp((x-a[0])/(b[0]-a[0])))
  const rim=shader(hx,hy,hz,0,0,0,0)
  const tones={'mannequin':[243,194,159],'gold-sweep':[234,166,126],'silver-suit':[232,177,143],'round-glasses':[238,182,145],'black-jacket':[239,181,146]}
  const c=Math.cos(phi),side=Math.abs(Math.sin(phi))
  const skin=tones[id].map((v,i)=>v+[5,5,3][i]*side-[18,19,15][i]*fade(.12,1,c)-[23,28,28][i]*fade(.35,1,t)*fade(-.32,-.96,c))
  const hair=fade(165,98,rim[0])*fade(-.25,.45,c)
  const neck=mix(skin,rim,fade(.16+.69*hair,.92+.15*hair,t))
  const end=id==='black-jacket'?.32:.24
  return mix(throat,neck,fade(.015,end,t))
 }
 let {views:[front,left,back,right],span:[sx,sy,sz]}=sets[k],prof=x<0?right:left,s=x<0?-1:1
 let ax=Math.abs(x),u=x/sx,q=z/sz*s
 if(k===0){
  const ang=Math.atan2(ax,-z)*180/Math.PI
  const temple=fade(.53,.71,y)
  const w=fade(38-10*temple,55-6*temple,ang),b=fade(119,144,ang)
  const fr=front(.5+u,y),ba=back(.5-u,y)
  const side=prof(.5+q,y)
  return mix(mix(fr,side,w),ba,b)
 }
 let arm=fade(.097,.17,ax),leg=fade(.59,.42,y),shoe=fade(.117,.075,y)
 let seam=.014+.017*arm+leg*(.016-.025*shoe)
 let wb=fade(-.55,.55,nz*.57+clamp((z-seam)/.028,-1,1)*.43)
 let fr=front(.5+u,y),ba=back(.5-u,y)
 let base=mix(fr,ba,wb)
 // Front cloth and tie stay on the forward surface. Only the narrow upper
 // necklace of UV samples blends the profile, avoiding projection onto the lapels.
 if(y>.87 && ax<.085){
  const a=Math.atan2(ax,.023-z)*180/Math.PI
  const sd=prof(.5+q,y)
  const collar=mix(mix(fr,sd,fade(46,78,a)),ba,fade(113,141,a))
  let fabric=mix(fr,ba,fade(.002,.046,z))
  let band=fade(.924,.956,y)*fade(.075,.037,ax)
  let region=fade(.87,.91,y)*fade(.085,.064,ax)
  const head=sets[0].views[1](.425,.245)
  const throat=front(.5,.989)
  const tint=mix(throat,head,.80)
  const upper=mix(mix(fabric,collar,band),tint,fade(.968,.984,y-.22*(z-.024)))
  return mix(base,upper,region)
 }
 let sideWeight=fade(.52,.95,Math.abs(nx))*Math.max(fade(.64,.54,y),fade(.814,.92,y)*fade(.15,.07,ax))
 return mix(base,prof(.5+q,y),sideWeight)
}
const W=res*2,pix=Buffer.alloc(3*W*W),valid=new Uint8Array(W*W),mapped=uv.map(([u,v])=>[u*W-.5,v*W-.5])
let skipped=0
for(let [i,j,k] of f){
 const [x,y]=mapped[i],[x1,y1]=mapped[j],[x2,y2]=mapped[k]
 let det=(x1-x)*(y2-y)-(x2-x)*(y1-y)
 if(Math.abs(det)<1e-11){skipped++;continue}
 let mx=Math.min(W-1,Math.floor(Math.max(x,x1,x2))),my=Math.min(W-1,Math.floor(Math.max(y,y1,y2)))
 let lo=Math.max(0,Math.ceil(Math.min(x,x1,x2))),lt=Math.max(0,Math.ceil(Math.min(y,y1,y2)))
 let A=p[i].concat(n[i]),B=p[j].concat(n[j]),C=p[k].concat(n[k]),vtx=new Array(7)
 for(let r=lt;r<=my;r++)for(let c=lo;c<=mx;c++){
  let u=((c-x)*(y2-y)-(r-y)*(x2-x))/det,v=((r-y)*(x1-x)-(c-x)*(y1-y))/det,t=1-u-v
  if(Math.min(t,u,v)<-1e-6)continue
  for(let l=0;l<6;l++)vtx[l]=A[l]*t+B[l]*u+C[l]*v
  vtx[6]=g[i]
  let col=shader(...vtx),ii=r*W+c
  valid[ii]=1
  for(let h=0;h<3;h++)pix[ii*3+h]=clamp(Math.round(col[h]),0,255)
 }
}
let q=new Int32Array(W*W),end=0
for(let id=0;id<valid.length;id++)if(valid[id])q[end++]=id
console.log('UV coverage',end/(W*W),'degenerate UVs',skipped)
for(let v=0;v<end;v++){
 let i=q[v]
 for(let j of [i+1,i-1,i+W,i-W]){
  if(j<0||j>=valid.length||valid[j]||Math.abs(i%W-j%W)>1)continue
  valid[j]=1;q[end++]=j
  pix[3*j]=pix[3*i];pix[3*j+1]=pix[3*i+1];pix[3*j+2]=pix[3*i+2]
 }
}
;(async()=>{
 const target='build/'+id+'/', pmxBytes=fs.statSync(target+'body.pmx').size
 let info
 for(let colours of [256,180,128,96]){
  info=await sharp(pix,{raw:{width:W,height:W,channels:3}}).resize(res,res).png({compressionLevel:9,palette:true,colours,quality:100,effort:6,dither:0}).toFile(target+'face.png')
  if(info.size+pmxBytes<1000000)break
 }
 const report=JSON.parse(fs.readFileSync('cache/'+id+'-qa.json'))
 Object.assign(report,{skippedUV:skipped,bounds:sets.map(set=>set.views.map(v=>v.bb)),textureBytes:info.size,totalBytes:info.size+pmxBytes,textureSize:[info.width,info.height]})
 console.log(id,report.totalBytes)
 fs.writeFileSync('cache/'+id+'-baked.json',JSON.stringify(report,null,2))
})()
