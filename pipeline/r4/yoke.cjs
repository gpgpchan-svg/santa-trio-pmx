// 1K albedo for the fitted upper yoke, parameterized in rest body coordinates.
// A diffuse cartilage ridge sits just under the clavicle hollow. Keep occlusion warm and low-contrast.
const fs=require('fs'),path=require('path'),{PNG}=require('pngjs')
const [out,who]=process.argv.slice(2),t=new PNG({width:1024,height:1024})
const [end,reach,strength,notch]=({Gipi:[762,33,1,780],Claude:[764,30,1.03,779.5],Gemini:[764,29,.84,780.5]})[who]
const sat=x=>Math.max(0,Math.min(1,x)),smooth=x=>(x=sat(x),x*x*(3-2*x)),bell=x=>Math.exp(-x*x)
for(let j=0;j<1024;j++)for(let i=0;i<1024;i++){
 const x=Math.abs(((i+.5)/1024-.5)*196),z=833-168*(j+.5)/1024
 let r=252,g=222,b=219
 function lay(amount,R,G,B){const k=sat(amount);r+=k*(R-r);g+=k*(G-g);b+=k*(B-b)}
 const h=(end-z)/reach,fade=smooth((h+.02)/.49)*smooth((1.86-h)/.85)*strength
 const centre=.28+8.3*(1-sat(h))**2
 const ridge=notch+4.15*smooth((x-5)/32)-1.48*smooth((x-37)/19)
 const a=smooth((x-5)/11)*smooth((59-x)/19)*smooth((792-z)/5)
 const d=z-ridge
 lay(.18*a*bell((d-2.7)/3.15),227,139,137)
 lay(.30*a*bell((d-1.25)/1.24),231,154,149)
 lay(.81*a*bell((d+.68)/1.35),255,243,235)
 lay(.125*a*bell((d+3.25)/1.85),230,139,137)
 lay(.17*bell(x/6)*bell((z-notch-2)/3.2),228,142,136)
 lay(.13*bell((x-23)/15)*bell((z-746)/13),255,164,148)
 lay(.32*fade*bell(x/(6.9+centre)) ,255,154,136)
 lay(.41*fade*bell((x-centre)/(2.7+centre*.34)),241,129,114)
 lay(.23*fade*bell((x-centre)/(.92+centre*.11)),218,109,101)
 lay(.25*fade*bell((x-centre-5.9)/4.4),255,242,233)
 lay(.37*bell((x-22)/11)*bell((z-748+.027*(x-22)**2)/4),255,238,227)
 const idx=4*(1024*j+i); t.data[idx]=Math.round(r);t.data[idx+1]=Math.round(g);t.data[idx+2]=Math.round(b);t.data[idx+3]=255
}
fs.writeFileSync(path.join(out,'Yoke.png'),PNG.sync.write(t))
