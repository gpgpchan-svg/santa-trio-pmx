module.exports=(u,v)=>{
 let j=Math.min(3,Math.max(0,Math.floor((v-350)/161)))
 let t=Math.max(0,Math.min(1,(v-[367,526,688,850][j])/128)),x=(u-270)/229,a=Math.abs(x)
 const bell=q=>Math.exp(-q*q)
 if(j===0){let L=(1-.73*a*a)*t;return [52+88*L,11+28*L,32+40*L]}
 if(j===2){
  let L=(1-.72*t)*(1-.6*a*a)
  let shine=bell((a-.3)/.26)*bell((t-.15)/.075)
  return [154+76*L+12*shine,43+60*L+21*shine,76+54*L+15*shine]
 }
 const light=(j===1?1:.65)*Math.max(.3,1-.25*a*a)*(.76+.24*t)
 return [140+113*light,66+171*light,89+145*light]
}
