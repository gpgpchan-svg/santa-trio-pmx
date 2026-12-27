// Copy UV rectangles into the unused regions of the 1K atlas at integer offsets. No resampling.
const {PNG}=require('pngjs'),fs=require('fs'),path=require('path'),assert=require('node:assert/strict')
const [src,dst]=process.argv.slice(2),read=f=>PNG.sync.read(fs.readFileSync(path.join(src,f)))
const atlas=read('Folded.png'),used=new Uint8Array(1024*1024)
const {tiles,reserved}=JSON.parse(fs.readFileSync(0,'utf8'))
function occupy(x,y,w,h){
 assert(x>=0&&y>=0&&w+x<=1024&&h+y<=1024)
 for(let a=y;a<y+h;a++)for(let b=x;b<x+w;b++){assert.equal(used[1024*a+b],0,'UV overlap at '+b+','+a);used[1024*a+b]=1}
}
for(let [x,y,a,b] of reserved)occupy(x,y,a-x,b-y)
for(let [file,x,y,w,h,X,Y] of tiles){
 const tex=read(file)
 assert(tex.width===1024&&tex.height===1024)
 occupy(X,Y,w,h)
 PNG.bitblt(tex,atlas,x,y,w,h,X,Y)
}
const bytes=PNG.sync.write(atlas),result=PNG.sync.read(bytes)
for(let [file,x,y,w,h,X,Y] of tiles){
 const tex=read(file)
 for(let j=0;j<h;j++){
 const from=(1024*(y+j)+x)*4,to=(1024*(Y+j)+X)*4
 assert(tex.data.subarray(from,from+4*w).equals(result.data.subarray(to,to+4*w)))
 }
}
fs.writeFileSync(path.join(dst,'Folded.png'),bytes)
