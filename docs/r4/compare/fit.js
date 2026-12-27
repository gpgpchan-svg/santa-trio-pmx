let who='Gipi',angle='0'
const names={Gipi:'지피짱',Claude:'클로짱',Gemini:'잼짱'}
const up={Gipi:18,Claude:17,Gemini:17}
function paint(){
 for(const b of document.querySelectorAll('button')) b.setAttribute('aria-pressed',String(b.dataset.name===who||b.dataset.angle===angle))
 document.querySelector('#old').src='before-'+who+'-'+angle+'.png'
 document.querySelector('#fit').src='r4-'+who+'-'+angle+'.png'
 document.querySelector('#summary').textContent=names[who]+' · 1차 시안에서 쇄골 음영을 약 '+up[who]+'mm 올리고, 옷이 가슴 옆을 받치도록 앞판과 옆선을 조정했어요.'
 const g=document.querySelector('#game')
 g.replaceChildren()
 for(const [a,title] of [[0,'정면'],[45,'사선'],[90,'측면']]){
  let link=document.createElement('a'),img=new Image(),label=document.createElement('small')
  link.href=img.src='bar-'+who+'-'+a+'.png'
  img.alt=names[who]+' '+title
  label.textContent=title;link.append(img,label);g.append(link)
 }
}
document.querySelectorAll('button').forEach(b=>b.onclick=()=>{who=b.dataset.name||who;angle=b.dataset.angle||angle;paint()})
paint()
