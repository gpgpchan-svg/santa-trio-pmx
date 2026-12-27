const fs=require('fs'),path=require('path'),{chromium}=require('playwright'),assert=require('node:assert/strict')
process.chdir(__dirname)
const qa=JSON.parse(fs.readFileSync('verification.json'))
const data=Object.entries(qa).map(([id,r])=>{
 const list=['head','quarter','side','hero','front','left','back','right'].map(tag=>'preview/'+id+'/'+tag)
 list.push('inputs/'+id+'-head/front','inputs/'+id+'-body/front')
 return [r.name,r.triangles,r.totalBytes,list.map(f=>'data:image/png;base64,'+fs.readFileSync(f+'.png').toString('base64'))]
})
const article=`<!DOCTYPE html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>토킹바 · 손님 5인</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#101721;color:#f3f5fd;font-family:system-ui,'Noto Sans CJK KR',sans-serif}main{margin:auto;max-width:730px;padding:20px 14px}header,section{display:flex;justify-content:space-between;align-items:center}header{font:700 12px Arial;letter-spacing:.15em;color:#91dacc}h1{font-size:24px;margin:10px 0 15px}span{font:600 14px Arial;color:#bacddd}nav{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:5px}button{font:inherit;font-size:clamp(12px,3.5vw,16px);border:0;border-radius:9px;background:#253341;color:#ecf3ff;padding:11px 0;cursor:pointer}button[aria-pressed=true]{background:#96e1d3;color:#12212e;font-weight:700}#actors button{padding-top:0;overflow:hidden}button img{width:100%;display:block;margin-bottom:5px;background:#8c9ba8}figure{margin:12px 0;display:grid;place-items:center;border-radius:14px;background:radial-gradient(ellipse at 54% 40%,#d9dee6,#939fb1);overflow:hidden}#p{display:block;width:min(100%,55svh);height:auto}p{font-size:14px;color:#c2cfe0;line-height:1.65}small{color:#a8b9c7;font-size:12px}#views button:nth-child(n+9){color:#ffcb92}#views button[aria-pressed=true]:nth-child(n+9){color:#402a12;background:#ffd2a2}
</style><main><header>TALKING BAR <b>P1 / 1K</b></header><section><h1></h1><span></span></section><nav id="actors" aria-label="캐릭터"></nav><figure><img id="p" alt=""></figure><nav id="views" aria-label="보기"></nav><p id="caption"></p><small>로컬 검토용 · 이미지가 포함된 오프라인 파일</small></main>
<script>
const data=${JSON.stringify(data)},labels=['올트먼','트럼프','클린턴','게이츠','머스크'],angles=['얼굴','사선','옆얼굴','상반신','전신','왼쪽','뒷면','오른쪽','머리 원화','몸 원화']
let a=0,v=0
function controls(id,txt,onClick){const root=document.getElementById(id);return txt.map((x,i)=>{const b=document.createElement('button');b.textContent=x;if(id==='actors'){const t=new Image();t.src=data[i][3][0];t.alt='';b.prepend(t)}b.onclick=()=>{onClick(i);render()};root.append(b);return b})}
let A=controls('actors',labels,i=>a=i),V=controls('views',angles,i=>v=i)
function render(){const [name,tris,size,frames]=data[a];document.querySelector('h1').textContent=name;document.querySelector('span').textContent=tris.toLocaleString('en-US')+' tris · '+(size/1000).toFixed(1)+' KB';let im=document.querySelector('#p');im.src=frames[v];im.alt=name+' '+angles[v];for(let [group,active] of [[A,a],[V,v]])group.forEach((b,i)=>b.setAttribute('aria-pressed',i===active));document.querySelector('#caption').textContent=v>=8?'Tripo에 전송한 '+angles[v]+'의 정면 이미지야.':'토킹바 Babylon-MMD 로더로 불러온 PMX의 기본 자세야. 같은 각도에서 인물을 바꿔 비교할 수 있어.'}
render()
</script></html>`
fs.mkdirSync('release',{recursive:true})
fs.writeFileSync('release/TalkingBar-5-review.html',article)
;(async()=>{const b=await chromium.launch({executablePath:'/usr/bin/chromium',args:['--no-sandbox']});try{const p=await b.newPage({viewport:{width:375,height:812}});let bad=[];p.on('pageerror',e=>bad.push(e.message));await p.setContent(fs.readFileSync('release/TalkingBar-5-review.html','utf8'));const a=await p.evaluate(async()=>{let n=0;for(let b of document.querySelectorAll('#actors button')){b.click();for(let t of document.querySelectorAll('#views button')){t.click();await document.querySelector('#p').decode();n++}}return [n,document.documentElement.scrollWidth,document.querySelector('h1').textContent]});console.log(a,bad);assert.deepEqual(a,[50,375,'일론 머스크']);assert.equal(bad.length,0)}finally{await b.close()}})()
