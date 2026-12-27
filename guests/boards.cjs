const fs=require('fs'),path=require('path'),{chromium}=require('playwright')
process.chdir(__dirname)
const items=[['mannequin','샘 올트먼','SAM ALTMAN'],['gold-sweep','도널드 트럼프','DONALD TRUMP'],['silver-suit','빌 클린턴','BILL CLINTON'],['round-glasses','빌 게이츠','BILL GATES'],['black-jacket','일론 머스크','ELON MUSK']]
const png=src=>'<img src="data:image/png;base64,'+fs.readFileSync(src+'.png').toString('base64')+'">'
const style=`*{box-sizing:border-box}body{margin:0;padding:42px 44px 32px;background:#101720;color:#f2f4ff;font-family:'Noto Sans CJK KR',sans-serif}header{display:flex;align-items:baseline;justify-content:space-between;margin:0 0 31px}h1{font-weight:700;font-size:36px;margin:0;letter-spacing:-1.1px}header b{font:600 16px Arial;letter-spacing:3px;color:#97ded2}main{display:grid;grid-template-columns:repeat(5,1fr);gap:13px}article{min-width:0;background:#1c2735;overflow:hidden;border-radius:15px}figure{margin:0;overflow:hidden;display:flex;justify-content:center;align-items:center;background:radial-gradient(ellipse at 54% 40%,#d9dee6,#939fb1)}figure+figure{border-top:2px solid #1c2735}img{display:block;max-width:100%;width:100%}figure.full img{width:120%;max-width:none}section{padding:18px 22px 21px}h2{font-weight:650;font-size:25px;color:#f7fcff;letter-spacing:-.6px;margin:0}section small{font:600 12px Arial;letter-spacing:1.6px;color:#89cbc6}p{font:500 18px Arial;color:#c5d4df;margin:13px 0 0}footer{margin-top:22px;font-size:18px;color:#b7c7d4;display:flex;justify-content:space-between}footer b{color:#acf0d9}`
;(async()=>{
 const browser=await chromium.launch({executablePath:'/usr/bin/chromium',args:['--no-sandbox']})
 try{
 for (const [name,tags,title] of [['cast',['head','front'],'토킹바  ·  남성 손님 5인'],['profiles',['quarter','side'],'옆얼굴과 목 연결부'],['back',['hero','back'],'상반신과 뒷모습'],['refs',['reference','outfit'],'분리 원화  ·  머리와 몸']]){
  let m=items.map(([id,ko,en])=>{const r=JSON.parse(fs.readFileSync('cache/'+id+'-baked.json'))
   return '<article>'+tags.map(tag=>'<figure class="'+(['front','back'].includes(tag)?'full':'')+'">'+png(tag=='reference'?'inputs/'+id+'-head/front':tag=='outfit'?'inputs/'+id+'-body/front':'preview/'+id+'/'+tag)+'</figure>').join('')+'<section><small>'+en+'</small><h2>'+ko+'</h2><p>'+(name=='refs'?'HEAD + BODY  /  4 VIEWS':r.triangles.toLocaleString('en-US')+' tris　·　'+(r.totalBytes/1000).toFixed(1)+' KB')+'</p></section></article>'
  }).join('')
  let page=await browser.newPage({viewport:{width:1660,height:630}})
  await page.setContent('<!DOCTYPE html><meta charset="utf-8"><style>'+style+'</style><header><h1>'+title+'</h1><b>TALKING BAR　/　'+(name==='refs'?'TRIPO INPUT':'BABYLON MMD')+'</b></header><main>'+m+'</main><footer><span>'+(name==='refs'?'캐릭터별 머리 4면과 머리 없는 몸 4면 중 정면 원화':'토킹바 로더에서 렌더한 PMX 기본 자세　·　용량은 PMX와 PNG의 합계')+'</span><b>'+(name==='refs'?'40 PNG':'TRIPO P1　 /　1K　 /　73 BONES')+'</b></footer>')
  await page.screenshot({path:'preview/'+name+'.png',fullPage:true});await page.close()
 }
 }finally{await browser.close()}
})()
