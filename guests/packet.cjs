const {PNG}=require('pngjs'),fs=require('fs'),crypto=require('crypto'),path=require('path')
process.chdir(__dirname)
const sha=d=>crypto.createHash('sha256').update(d).digest('hex'), db={}
for (const f of fs.readdirSync('sheets').filter(f=>f.endsWith('.png'))){
 const raw=fs.readFileSync('sheets/'+f), im=PNG.sync.read(raw),id=f.slice(0,-4), w=im.width/2,h=im.height/2
 if(!Number.isInteger(w)||!Number.isInteger(h)) throw Error(f)
 fs.mkdirSync('inputs/'+id,{recursive:true})
 db[id]={file:f,width:w,height:h,source:sha(raw),views:{}}
 for (const [i,key] of ['front','left','back','right'].entries()){
  const tile=new PNG({width:w,height:h}),x=i%2*w,y=(i>>1)*h
  PNG.bitblt(im,tile,x,y,w,h,0,0)
  const bytes=PNG.sync.write(tile)
  if(!PNG.sync.read(bytes).data.equals(tile.data))throw Error('altered pixels')
  fs.writeFileSync('inputs/'+id+'/'+key+'.png',bytes)
  db[id].views[key]={x,y,sha:sha(bytes)}
 }
}
fs.writeFileSync('manifest.json',JSON.stringify(db,null,2));console.log(Object.keys(db))
