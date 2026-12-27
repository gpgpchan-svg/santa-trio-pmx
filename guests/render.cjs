// Local, static Babylon-MMD actual Talking Bar material builder and PMX loader harness.
const fs=require('fs'),path=require('path'),{chromium}=require('playwright')
process.chdir(__dirname)
const ids=process.argv.length>2?process.argv.slice(2):['mannequin','gold-sweep','silver-suit','round-glasses','black-jacket']
const root=path.resolve(process.env.TALKING_BAR_CHECK_DIR || '../../oci-roster-check'),dir=path.resolve('build'),out=path.resolve('preview')
// Optional matched left and right upper-body views. The old PMX comes from local Git.
const posture=process.env.POSTURE_VARIANT
const previous='99d9387899f151695cebd0a18f74c6b70ce698e8'
if(posture && !['before','after'].includes(posture)) throw Error('Set POSTURE_VARIANT to before or after.')
let app=fs.readFileSync(root+'/render/app.js','utf8').replace("for(const id of cast)","for(const id of "+JSON.stringify(ids)+")").replace('cam.fov=.188','cam.mode=1;cam.orthoLeft=-3.1;cam.orthoRight=3.1;cam.orthoTop=3.1;cam.orthoBottom=-3.1;cam.fov=.45').replace('new Color4(0,0,0,0)','new Color4(.51,.55,.61,1)').replace("  const card=document.createElement('div')",`  const qa = { entry:url, loader:'Babylon-MMD RegisterPmxLoader', builder:'PetMaterialBuilder', engine:Engine.Version,
  sharedSkeleton:group.meshes.filter(m=>m.getTotalVertices()>0).map(m=>m.skeleton===group.skeletons[0]),skeletons:group.skeletons.map(s=>s.bones.length),meshes:group.meshes.length,vertices:group.meshes.map(m=>m.getTotalVertices()),triangles:group.meshes.map(m=>m.getTotalIndices()/3),textures:group.textures.map(t=>({ready:t.isReady(),size:t.getSize()})),scope:'static rest poses, local WebGL'};
  await window.saveQA(id,qa)
  for (const [tag,ang,h,r,sz] of [['head',0,19.88,2.65,620],['quarter',39,19.88,2.65,620],['side',90,19.88,2.65,620],['hero',-19,17.85,5.05,880],['front',0,11.10,11.94,1000],['left',90,11.10,11.94,800],['back',180,11.10,11.94,800],['right',-90,11.10,11.94,800]]){
 engine.setSize(sz,sz);cam.alpha=-Math.PI/2+ang*Math.PI/180;cam.target.y=h;cam.orthoLeft=cam.orthoBottom=-r;cam.orthoRight=cam.orthoTop=r;scene.render();await window.saveStill(id,tag,canvas.toDataURL('image/png').split(',')[1])}
  const card=document.createElement('div')`)
if(posture) {
 const views=[['profile',90,18.63,4.10,820],['opposite',-90,18.63,4.10,820]]
 app=app.replace(/for \(const \[tag,ang,h,r,sz\] of .*?\)\{/,'for (const [tag,ang,h,r,sz] of '+JSON.stringify(views)+'){')
 if(!app.includes('"opposite"'))throw Error('posture camera unavailable')
}
;(async()=>{
 const browser=await chromium.launch({executablePath:'/usr/bin/chromium',args:['--enable-unsafe-swiftshader','--no-sandbox','--mute-audio']})
 try{
 const p=await browser.newPage();p.on('pageerror',e=>console.error(e));p.on('console',m=>{if(m.type()==='error')console.log(m.text().slice(0,200))})
 await p.exposeFunction('saveQA',(id,q)=>{fs.mkdirSync(out+'/'+id,{recursive:true});if(!posture)fs.writeFileSync(out+'/'+id+'/engine.json',JSON.stringify(q,null,2));console.log(id,JSON.stringify(q.triangles),q.sharedSkeleton)})
 await p.exposeFunction('saveStill',(id,tag,b64)=>fs.writeFileSync(out+'/'+id+'/'+tag+(posture?'-'+posture:'')+'.png',Buffer.from(b64,'base64')))
 await p.route('**/*',async route=>{let u=new URL(route.request().url());const f=path.resolve(root,'.'+u.pathname)
 if(u.origin!=='http://127.0.0.1:37123'||!f.startsWith(root+'/'))return route.abort()
 if(u.pathname==='/render/app.js')return route.fulfill({contentType:'application/javascript',body:app})
 if(u.pathname.startsWith('/guest-')){let id=u.pathname.split('/')[1].slice(6);if(!ids.includes(id)||!['body.pmx','face.png'].includes(path.basename(f)))return route.abort();if(posture==='before'){
   const body=require('node:child_process').execFileSync('git',['show',previous+':guests/build/'+id+'/'+path.basename(f)])
   return route.fulfill({body,contentType:f.endsWith('.png')?'image/png':'application/octet-stream'})
  }
  return route.fulfill({path:dir+'/'+id+'/'+path.basename(f)})}
 return route.fulfill({path:f})})
 await p.goto('http://127.0.0.1:37123/roster.html')
 await p.waitForFunction(()=>window.done||window.fail,null,{timeout:110000})
 if(await p.evaluate(()=>window.fail))throw Error(await p.evaluate(()=>window.fail))
 }finally{await browser.close()}
})()
