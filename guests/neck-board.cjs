// Requires the initial guest commit in the local Git history.
const fs=require('node:fs'),{execFileSync}=require('node:child_process'),{chromium}=require('playwright')
process.chdir(__dirname)
const cast=Object.entries(JSON.parse(fs.readFileSync('verification.json')))
const ref='e3c28c3db7044a8d433bf0ce1a9d5b16fc044790'
function shots(before) {
 return cast.map(([id,r])=>{
  const path='preview/'+id+'/side.png'
  const bytes=before?execFileSync('git',['show',ref+':guests/'+path]):fs.readFileSync(path)
  return '<figure><img alt="'+r.name+'" src="data:image/png;base64,'+bytes.toString('base64')+'"></figure>'
 }).join('')
}
const html=`<!doctype html><html lang="ko"><meta charset="utf-8">
<style>
*{margin:0;box-sizing:border-box}body{background:#111b27;color:#f4f6fa;font:20px "Noto Sans CJK KR",sans-serif;padding:36px 44px}h1{font-size:36px;letter-spacing:-1.2px}header,footer{display:flex;align-items:center;justify-content:space-between}header span{font:600 16px Arial;letter-spacing:3px;color:#99dcce}main{display:grid;grid-template-columns:repeat(5,1fr);gap:13px}h2{font-size:22px;font-weight:600;color:#d9e4eb;text-align:center;padding-top:22px}figure{height:238px;overflow:hidden;position:relative;background:#b0bac8;border-radius:10px}img{position:absolute;width:166%;top:-212px;left:-34%}aside{grid-column:1/-1;display:flex;align-items:center;gap:16px;color:#bfcbda;font-weight:bold;margin-top:6px}aside:after{content:"";height:1px;flex-grow:1;background:#415061}aside.new{color:#95e3d0}footer{font-size:17px;color:#b6c4d4;margin-top:22px}
</style><header><h1>턱 아래와 옷깃 사이의 목 연결부</h1><span>TALKING BAR　/　PMX</span></header>
<main>${cast.map(([,r])=>'<h2>'+r.name+'</h2>').join('')}<aside>보정 전</aside>${shots(true)}<aside class="new">보정 후</aside>${shots(false)}</main>
<footer><span>토킹바 Babylon-MMD 로더에서 동일한 배율로 본 기본 자세</span><span>각 모델 1K 텍스처 1장 · 73개 본</span></footer>`
;(async()=>{
 const browser=await chromium.launch({executablePath:'/usr/bin/chromium',args:['--no-sandbox']})
 try {
  const page=await browser.newPage({viewport:{width:1580,height:600}})
  await page.setContent(html)
  await page.evaluate(()=>Promise.all([...document.images].map(i=>i.decode())))
  await page.screenshot({fullPage:true,path:'preview/neck.png'})
 } finally {await browser.close()}
})()
