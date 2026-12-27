// Assemble static Babylon screenshots at identical framing. The labels assume a 180 cm model.
const fs=require('node:fs'),{chromium}=require('playwright')
process.chdir(__dirname)
const cast=Object.entries(JSON.parse(fs.readFileSync('verification.json')))
function compare(view,phase){
 return cast.map(([id,r])=>{
  const img=fs.readFileSync('preview/'+id+'/'+view+'-'+phase+'.png').toString('base64')
  return '<figure><img alt="'+r.name+'" src="data:image/png;base64,'+img+'"></figure>'
 }).join('')
}
const style=`
*{box-sizing:border-box;margin:0}body{background:#101a26;color:#f6f9ff;padding:34px 40px;font:20px 'Noto Sans CJK KR',sans-serif}
header,footer{display:flex;justify-content:space-between;align-items:center}h1{font-size:36px;letter-spacing:-1.2px}header b{font:bold 16px Arial;letter-spacing:3px;color:#92e1d1}
main{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:10px 15px;margin-top:22px}
h2{text-align:center;font-size:23px;line-height:1.2}h2 small{display:block;font-size:17px;color:#94dfd2;font-weight:500;margin-top:7px}
figure{height:358px;position:relative;overflow:hidden;background:linear-gradient(140deg,#dbe2e8,#9fadc0);border-radius:11px}
img{position:absolute;width:158%;top:-6px;left:-34%}main.reverse img{left:-24%}
aside{display:flex;align-items:center;grid-column:1/-1;gap:18px;color:#c7d5e1;font-weight:bold;font-size:19px;margin-top:4px}
aside:after{content:'';height:1px;flex:1;background:#405269}.new{color:#9ce7d8}footer{margin-top:21px;font-size:17px;color:#c0ccdb}
`
;(async()=>{
 const browser=await chromium.launch({executablePath:'/usr/bin/chromium',args:['--no-sandbox']})
 try {
 const page=await browser.newPage({viewport:{width:1640,height:700}})
 for(const view of ['profile','opposite']){
  const heads=cast.map(([,r])=>'<h2>'+r.name+'<small>'+(r.posture.moveBack?'뒤로 '+(r.posture.moveBack*180/r.height).toFixed(1)+' cm':'기존 위치 유지')+'</small></h2>').join('')
  await page.setContent(`<!doctype html><html lang="ko"><meta charset="utf-8"><style>${style}</style><header><h1>머리와 어깨의 측면 정렬</h1><b>TALKING BAR　/　PMX</b></header>
  <main class="${view==='opposite'?'reverse':''}">${heads}<aside>보정 전</aside>${compare(view,'before')}<aside class="new">보정 후</aside>${compare(view,'after')}</main>
  <footer><span>키 180 cm로 환산한 머리 이동 거리 · 같은 카메라와 배율로 촬영</span><span>Babylon-MMD　/　기본 자세</span></footer>`)
  await page.evaluate(()=>Promise.all([...document.images].map(i=>i.decode())))
  await page.screenshot({fullPage:true,path:'preview/posture'+(view==='opposite'?'-reverse':'')+'.png'})
 }
 } finally{await browser.close()}
})()
