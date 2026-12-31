const keys='737 Abbey ATB 4000 1073 1073 Exciter Black Brown 1176 130 160 176 1973 2254 2500 33609 4000 670 9146 Abbey Alpha CL G LA Shadow SMC Stressor TG Mu 1073 550A 550B 610 AR Abbey ATB Black Brown Pultec Exciter ISA Pink 1073 AR Black Brown Gate ISA Pink 2448 610 1073 AR Abbey ISA Jensen Brown Stressor 550A Brown 1073 Pink 176 2254 550A 550A 2448 2448 2500 Jensen 610 610 1073 1073 1073 8024 AR AR AR AR 9146 ISA ISA ISA ISA 130 737 737 737 737 737 ATB ATB Abbey Compactor'.split(' ')
const dark='#16171a',chalk='#f5eee0',ivory='#e1d3b1',navy='#344453',grey='#858885',blue='#19538c',red='#b33128',yellow='#e6bd39',green='#238966',silver='#bfc1bf',azure='#2c79ac',black='#161617',slate='#555d64',brass='#c7a665',paper='#e8dfca'
const norm=(x,a,b)=>Math.min(b,Math.max(a,x))
function render(item,canvas,res=1.6){
const id=item.id,f=keys[id],par=item.params
let parts=[],meters=[],bars=[]
function sprite(w,h,paint){
 let old=c, tile=document.createElement('canvas')
 tile.width=Math.ceil(w);tile.height=Math.ceil(h);c=tile.getContext('2d')
 c.translate(tile.width/2,tile.height/2);paint();c=old;return tile
}
function rotor(n,x,y,r,style,col){
 get(n)
 let size=Math.ceil(r*1.16)*2
 // Keep shadows stationary and outside the rotating tile's crop.
 let dx=x+r*.08,dy=y+r*.16
 circle(dx,dy,r*1.23,rad(dx,dy,r*1.23,'#000d','#0008','#0000'))
 parts.push({n,x,y,r,type:'dial',tiles:[sprite(size,size,()=>dial(0,0,r,style,col,0))]})
}
let W,H,c=canvas.getContext('2d'),ink=chalk,base,accent,serif='Georgia',cond='"Arial Narrow",Arial',font=cond,used=new Set(),notes='',more=[],name=item.title.replace('Console - ','').replace(' (Optimized Prototype)','').replace(' stereo compressor study','').replace(' (Pink EQ + Bus Compressor)','').replace(' - LRAB Preamp And EQ','').replace(' Green Board EQ',' EQ')
let S=Math.sin,C=Math.cos,P=Math.PI,rand=({v:163}) 
function random(){rand.v=(rand.v*16807)%2147483647;return rand.v/2147483647}
function line(x,y,u,v,col=ink,w=1){c.strokeStyle=col;c.lineWidth=w;c.beginPath();c.moveTo(x,y);c.lineTo(u,v);c.stroke()}
function rect(x,y,w,h,col,r=0,b=null,lw=1){c.fillStyle=col;c.beginPath();c.roundRect(x,y,w,h,r);c.fill();if(b){c.strokeStyle=b;c.lineWidth=lw;c.stroke()}}
function circle(x,y,r,col,b,lw=1){c.beginPath();c.arc(x,y,r,0,2*P);c.fillStyle=col;c.fill();if(b){c.strokeStyle=b;c.lineWidth=lw;c.stroke()}}
function arc(x,y,r,a,b,col,w=1){c.beginPath();c.arc(x,y,r,a-P/2,b-P/2);c.strokeStyle=col;c.lineWidth=w;c.stroke()}
function colors(g,list){list.forEach((v,i)=>g.addColorStop(i/(list.length-1),v));return g}
const vert=(y,h,...v)=>colors(c.createLinearGradient(0,y,0,y+h),v),horiz=(x,w,...v)=>colors(c.createLinearGradient(x,0,x+w,0),v),rad=(x,y,r,...v)=>colors(c.createRadialGradient(x,y,0,x,y,r),v)
function spun(x,y,bronze=false){return colors(c.createConicGradient(.55,x,y),bronze?['#856b3d','#fbe7aa','#a88a56','#fff1b9','#846938','#f3daa1','#856b3d']:['#868683','#f9f9ee','#989997','#d8d9ce','#f3f2ed','#868684','#dadbd6','#fafbf4','#898a89','#dededb','#868683'])}
function txt(str,x,y,size=14,col=ink,max=999,weight=700,face=font,spacing=0,align='center'){
 c.save();c.fillStyle=col;c.textAlign=align;c.textBaseline='middle';c.font=weight+' '+size+'px '+face;c.letterSpacing=spacing+'px';c.fillText(str,x,y,max);c.restore()
}
function screw(x,y,r=7){circle(x,y+1,r+1,'#ffffff50');circle(x,y,r+1,'#090b0c');circle(x,y,r,spun(x,y));circle(x,y,r*.77,'#14141440');c.save();c.translate(x,y);c.rotate(random()*3);line(-r*.67,0,r*.67,0,'#171819',2);line(0,-r*.52,0,r*.52,'#18191a',1.7);c.restore()}
function start(w,h,b,a=chalk,fg=chalk,rack=true,brushed=false){
 W=w;H=h;ink=fg;base=b;accent=a;canvas.width=Math.round(w*res);canvas.height=Math.round(h*res);c.scale(res,res)
 rect(0,0,w,h,b);rect(0,0,w,h,vert(0,h,'#ffffff18','#0000000b','#00000024'))
 for(let j=0;j<h*3;j++){let y=random()*h;line(0,y,w,y,random()<.5?'rgba(255,255,255,'+(brushed?.040:.018)*random()+')':'rgba(0,0,0,'+(brushed?.035:.017)*random()+')',.5)}
 for(let j=0;j<w*h/14;j++){c.fillStyle=random()<.5?'#ffffff0a':'#00000013';c.fillRect(random()*w,random()*h,.85,.8)}
 rect(0,0,w,3,'#ffffff4d');rect(0,h-4,w,4,'#01010166');rect(0,0,2,h,'#ffffff38');rect(w-3,0,3,h,'#0004')
 for(let x of [17,w-17]){
 if(rack){for(let y of [23,h-23]){rect(x-11,y-6,22,13,'#000b',6,'#ffffff61');rect(x-9,y-5,18,10,'#070809',6)}line(x<20?34:w-34,2,x<20?34:w-34,h-4,'#0004',1.4)}
 else{for(let y of [16,h-16])screw(x,y,5.7)}
 }
}
function led(x,y,color='#57fa97',on=true,r=5){circle(x,y+1,r+2,'#ffffff49');circle(x,y,r+2,'#111');if(on){circle(x,y,r*3,rad(x,y,r*3,color+'99',color+'00'))}circle(x,y,r,on?rad(x-1,y-2,r,'#ffffd9',color,color+'82'):'#342923');circle(x-r*.28,y-r*.4,r*.25,'#ffffff88')}
function badge(str=name,x=W/2,y=28,size=28,width=W-92,col=accent,face=font){txt(str,x,y,size,col,width,800,face,1.2)}
function strip(str,x,y,w,col=ink){let tw=Math.min(w*.75,str.length*8+16);line(x-w/2,y,x-tw/2,y,col,.95);line(x+tw/2,y,x+w/2,y,col,.95);txt(str,x,y,13,col,tw-6,700,cond,1.5)}
function lampBar(x,y,n,pitch,lit=0,vertical=false){bars.push({x,y,n,pitch,vertical});lit=0;for(let i=0;i<n;i++)led(x+(vertical?0:i*pitch),y+(vertical?i*pitch:0),i<n*.6?'#78e153':i<n*.8?'#ffc741':'#ff4435',i<lit,Math.min(4,pitch*.3))}
function meter(x,y,w,h,label='VU',warm='#f7dfa4',style=0){
 c.save();c.translate(x-w/2,y-h/2);rect(-2,0,w+4,h+5,'#0007',6)
 rect(0,0,w,h,vert(0,h,'#585756','#161613','#08090a'),style===1?18:6,'#111',2)
 rect(6,6,w-12,h-12,vert(6,h,'#181511',warm,warm,'#977c55'),style===1?12:2,'#080909',2)
 rect(9,9,w-18,h-18,rad(w/2,h*.67,w*.52,'#fffbe8ab','#fff3d622','#43250e42'),style===1?10:2)
 c.save();c.translate(w/2,h*.92);c.scale(w/200,h/110)
 for(let j=0;j<2;j++){
 let col=j?'#b42418':'#211e1a';arc(0,74,142,j?.26:-.562,j?.562:.26,col,j?4:1.3)
 }
 const marks=true?['20','15','10','7','5','3','2','1','0']:['20','10','7','5','3','1','0','1','3']
 for(let i=0;i<=32;i++){let a=-.56+i*.035,l=i%4?5:10,col=i>24?'#a52b13':'#211e1a';line(142*S(a),74-142*C(a),(142+l)*S(a),74-(142+l)*C(a),col,i%4?1:1.6);if(!(i%4))txt(marks[i/4],161*S(a),74-161*C(a),10,col,18,700,cond)}
 txt(label,0,-25,15,'#3b2d21',102,700,serif,1)
 meters.push({x,y,w,h});c.restore()
 rect(8,8,w-16,h*.31,vert(8,h*.31,'#fff3','#fff0'),3);rect(w*.34,h-15,w*.32,11,'#1a1a18',4);c.restore()
}
function get(n){if(!par[n-1])throw Error(id+' missing '+n);used.add(n);return par[n-1]}
function fmt(v){return typeof v==='number'?Math.abs(v)>=1000?+(v/1000).toFixed(2)+'k':+v.toFixed(2)+'':v}
function state(n){let [s,v,lo,hi,step,ops]=get(n);return ops[Math.round((v-lo)/step)]||fmt(v)}
function dial(x,y,r,style='flute',col=black,turn=0){
 c.save();c.translate(x,y)

 circle(0,2,r+1,'#080809','#ffffff65',1);circle(0,0,r,vert(-r,2*r,'#989998','#1b1b1b','#040404'))
 if(f==='737'){
 circle(0,0,r*.96,spun(0,0,false))
 circle(0,0,r*.85,vert(-r,2*r,'#dce0e4','#bec3ca','#a2aab2'),'#333943',r*.028)
 c.rotate(turn);line(0,-r*.035,0,-r*.986,'#f8f8f8',r*.286)
 line(0,-r*.08,0,-r*.948,'#060606',r*.216);c.restore();return
 }
 if(['670','1973','CL','Shadow','SMC','Mu'].includes(f)){
 let dot=f==='670'&&style!=='wing',wing=f==='Mu'||style==='wing'&&f==='670',sc=f==='Shadow'
 let m=f==='1973'?36:sc?12:dot?10:24
 circle(0,0,r*.96,vert(-r,2*r,'#515256','#17191a','#070708'))
 for(let j=0;j<m;j++){let a=j*2*P/m+turn
 if(sc||dot)circle(r*.93*S(a),r*.93*C(a),r*.11,'#060607','#ffffff24',.7)
 else line(r*.77*S(a),r*.77*C(a),r*.95*S(a),r*.95*C(a),j%2?'#111112':'#ffffff54',r*.05)}
 circle(0,0,r*.8,vert(-r,2*r,'#525457','#202124','#101012','#25272b'),'#070708',1.6)
 arc(0,0,r*.78,-1.23,.68,'#ffffff75',1.2);c.rotate(turn)
 if(wing)rect(-r*.23,-r*.96,r*.46,r*1.8,horiz(-r*.23,r*.46,'#53555a','#28282a','#151517','#080808'),4,'#070707',1.5)
 if(dot)circle(0,-r*.61,r*.078,'#fafafa')
 else line(0,-r*(sc?.13:f==='1973'?.56:.35),0,-r*.91,'#f7f7f7',r*(sc?.042:.088))
 c.restore();return
 }
 let metal=['silver','gold','disc','api','alloy'].includes(style),chicken=style=='wing',tooth=style=='bake'||style=='gear'
 circle(0,0,r*.96,col)
 if(style!='smooth'&&!chicken){
 let cnt=tooth?10:style=='rib'?24:56
 for(let i=0;i<cnt;i++){let a=i*2*P/cnt+turn
 if(tooth){circle(r*.86*S(a),r*.86*C(a),r*.145,'#09090b');circle(r*.83*S(a),r*.83*C(a),r*.126,'#0006')}
 else{line(r*.78*S(a),r*.78*C(a),r*.97*S(a),r*.97*C(a),i%2?'#0008':'#ffffff35',style=='rib'?2.4:1.15)}}
 circle(0,0,r*(tooth?.72:.82),col,'#0005',1.3)
 }
 circle(0,-1,r*.79,vert(-r,2*r,'#ffffff3f','#ffffff05','#0005'))
 if(!metal&&!tooth&&!chicken){arc(0,0,r*.78,-1.95,.62,'#ffffff50',1.3);arc(0,0,r*.78,1.29,3.76,'#0006',1.6);circle(0,0,r*.72,rad(-r*.24,-r*.47,r*1.33,'#ffffff18','#0000','#0004'))}
 if(tooth){circle(0,0,r*.715,vert(-r,2*r,'#444449','#1c1b1b','#121214'),'#080808',1.7);arc(0,0,r*.703,-1.4,.74,'#ffffff44',1.4)}
 if(metal){let m=style=='disc'?.62:style=='api'?.74:style=='alloy'?.93:.87
 circle(0,0,r*m,spun(0,0,style=='gold'),'#222',1.3)
 for(let i=1;i<r*m;i+=1.5)circle(0,0,i,'#0000','#1111111a',.5)}
 if(style=='glow')arc(0,0,r*.89,-2.5,2.5,'#71dcff',2.8)
 if(style=='api'){circle(0,0,r*.53,blue,'#0d274b',2);circle(0,-1,r*.47,vert(-r*.5,r,'#689dec','#134189'))}
 c.rotate(turn)
 if(chicken){
 rect(-r*.22,-r*1.07,r*.44,r*1.77,col,5,'#101010',1.3);rect(-r*.16,-r,r*.32,r*1.57,'#ffffff23',4)
 }else if(style=='bar'){rect(-r*.20,-r*.96,r*.40,1.72*r,'#08090a66',4)
 rect(-r*.21,-r*.95,r*.38,1.63*r,col,4,'#0007')
 rect(-r*.21,-r*.95,r*.38,1.63*r,horiz(-r*.21,r*.38,'#ffffff75','#fff1','#fff0','#0006'),4)
 line(-r*.15,-r*.8,-r*.15,r*.65,'#ffffff59',1.8)}
 let linecol=id===55||metal&&style!='api'||[yellow,ivory,silver,paper,'#eeeeea'].includes(col)?'#181919':'#c3c4c3'
 if(id===100)linecol='#ff9044'
 line(0,-r*(style=='api'?.17:.28),0,-r*(style=='api'?.48:.89),linecol,Math.max(2,r*.083))
 c.restore()
}
function knob(n,x,y,r,label,style='flute',col=black,scale=null,customWidth=0){
 let [title,v,lo,hi,step,ops]=get(n),ang=((v-lo)/(hi-lo)-.5)*4.65
 let lab=label??title.split(' (')[0],w=customWidth||r*3.15
 let marks=scale||((ops.length>2&&ops.length<=12)?ops.map(x=>x.replace(/ ?Hz| dB|:1| ms/g,'')):null)
 if(marks===false)marks=null
 let cnt=marks?marks.length-1:10
 for(let i=0;i<=cnt;i++){let a=-2.325+4.65*i/cnt,t=r+(i%2===0?10:7)
 line(x+S(a)*(r+3),y-C(a)*(r+3),x+S(a)*t,y-C(a)*t,ink,i%2?1.15:1.65)
 if(marks){txt(marks[i],x+S(a)*(r+16),y-C(a)*(r+16),Math.min(12,r*.39),ink,Math.max(14,r*.68),600,cond)}
 }
 if(!marks){txt(fmt(lo),x-r*.86,y+r*.97,11,ink,r*.98);txt(fmt(hi),x+r*.86,y+r*.97,11,ink,r*.98)}
 rotor(n,x,y,r,style,col)
 if(lab)txt(lab.toUpperCase(),x,y+r+23,Math.min(15,r*.25+7),ink,w,700,cond,.5)
}
function button(n,x,y,l,w=76,mode='key',col='#d3d1bf'){
 let [title,original,min,max,step,opts]=get(n)
 let tiles=[],width=mode==='pad'?Math.ceil(w*.86)+2:36
 for(let i=0;i<Math.max(opts.length,2);i++){
  par[n-1][1]=min+i*step
  tiles.push(sprite(width,36,()=>paintButton(n,0,0,w,mode,col)))
 }
 par[n-1][1]=original
 parts.push({n,x,y,r:width/2,type:'button',tiles})
 txt((l||title).toUpperCase(),x,y+25,12,ink,w,700,cond,.25)
}
function paintButton(n,x,y,w,mode,col){
 let [t,v,lo,hi]=get(n),on=v!==lo,cap=on?col:'#bcbab0'
 if(mode=='toggle'){
 circle(x,y,11,spun(x,y),'#18191a');circle(x,y,7,'#151515')
 let dy=par[n-1][5].length===3 ? 11-11*(v-lo) : on?-12:11;line(x,y,x+2,y+dy,'#111',8);line(x,y,x+2,y+dy,'#c8c9c6',5);circle(x+2,y+dy,4,spun(x,y))
 }else if(mode=='pad'){
 rect(x-w*.42,y-13,w*.84,26,'#111',3,'#777');rect(x-w*.42+3,y-10,w*.84-6,20,on?col:'#343239',2)
 txt(state(n),x,y,12,on?'#181818':chalk,w*.74)
 }else{
 rect(x-14,y-12,28,26,'#141519',3,'#07080b')
 rect(x-11,y-10,22,20,vert(y-10,20,cap,cap,'#676767'),2)
 line(x-9,y-8,x+9,y-8,'#ffffff95');if(on)rect(x-7,y-3,14,5,v-lo===2?'#ed674b':'#ffce59',1)
 }

}
function eqslider(n,x,y,w,col){
 let [,v,lo,hi]=get(n),pos=x-w/2+(v-lo)/(hi-lo)*w
 let ticks=id===101?4:5;for(let i=-ticks;i<=ticks;i++){let dx=x+i*w/(2*ticks);line(dx,y-12,dx,y+12,ink,i===0?1.6:.8)}
 rect(x-w/2,y-4,w,9,'#0f0d14',4,'#ffffff55');parts.push({n,x,y,r:w/2,type:'horizontal',tiles:[sprite(24,34,()=>{rect(-10,-15,21,31,id===101&&n===5?vert(-16,32,'#ff776b','#d82325','#7c1014'):vert(-16,32,'#f9f5ed',col,'#67625c'),2,'#191b20',2);line(0,-13,0,13,'#29292b',2)})]})
}
function finish(){
 item.panel={parts,meters,bars}
 // Subtle edge relief over the finished engraving.
 rect(3,3,W-6,H-6,'#0000',1,'#ffffff22',1)
 rect(5,5,W-10,H-10,'#0000',1,'#00000028',1)
 let left=par.map((_,i)=>i+1).filter(n=>!used.has(n));item.left=left;item.note=notes+({
 5:' The Sub-Master retains both output trim and compressor makeup.',
 6:' The Process switch engages both returns together.',
 8:' The fifth control bypasses both filters.',
 17:' This insert uses the host bypass for the whole section.',
 40:' The EQ slot supplies bypass, leaving six rotary controls.',
 45:' The black low-band marker identifies the 242 family.',
 46:' The brown cap identifies the 02 revision.',
 49:' Pink caps distinguish the G-series version.',
 57:' This legacy bus combines the Brown circuit and linked compression.',
 58:' The earlier Comp variant keeps its own bypass in place of the two later filter switches.',
 59:' Drive and trim stay on a separate transformer rail.',
 60:' The earlier filter pair keeps its original four parameters.',
 61:' This earlier gain stage uses compensated drive.',
 62:' The pink low-band caps identify the sub-master circuit.',
 63:' A right-side switch engages the bus processor.',
 64:' The bus variant adds a dedicated compressor switch.',
 66:' The two EQ models share the bandpass switch.',
 67:' The gain control spans attenuation and boost.',
 68:' Dedicated input saturation replaces the bipolar trim.',
 69:' The bus variant has a separate engage switch beside the output.',
 70:' The quality switch is a software control.',
 72:' The original shelf pair keeps its own EQ switch.',
 73:' The Filters In switch sits below the selector.',
 74:' The gain module pairs the red input control with transformer options.',
 75:' A separate blue high-pass knob and square EQ key complete the strip.',
 76:' The input-only variant uses a saturation scale.',
 78:' A center toggle bypasses the filter group.',
 79:' The gain variant uses a bipolar range.',
 80:' The drive version starts at unity saturation.',
 81:' The upper-right switch engages the bus stage.',
 82:' Both cutoff selectors retain their individual Off positions.',
 83:' The saturation stage has a separate color switch.',
 84:' The input stage uses the trim range of this specific processor.',
 86:' The additional compressor switch sits beside automatic release.'
 }[id]||'');item.more=id===75?['8024']:id===66?['550B','2448']:more;item.w=W;item.h=H;item.name=name}
function group(arr,x,y,gap,r,style='flute',col=black){arr.forEach((a,i)=>{let [n,l,s,b,m]=a;knob(n,x+i*gap,y,r,l,s||style,b||col,m)})}
function extra(n,x,y,label='In'){if(par.length>=n)button(n,x,y,label,62,'toggle')}
function rule(x,y,h){line(x,y,x,y+h,ink,1)}
function pilot(x,y){led(x,y,'#ff5226',true,7)}
function label(str,x,y,w=200,size=14){txt(str,x,y,size,ink,w,700,cond,1.2)}
function caps(str,x,y,w,size){txt(str,x,y,size,accent,w,800,serif,1.5)}
let scale10=['0','1','2','3','4','5','6','7','8','9','10']
if(id===100){
 start(1080,210,'#1b1b1d','#ff984c',chalk,true,true)
 badge('BAX',103,86,36,110);txt('EQUALIZER',103,117,13,accent,120,700,font,2)
 for(let i=0;i<6;i++){
  let x=228+149*i
  if(i===3)rule(x-75,28,154)
  knob(i+1,x,105,41,['Cut • Hz','Shelf • Hz','Level • dB','Level • dB','Shelf • Hz','Cut • Hz'][i],'rib','#111113')
 }
 for(let i=0;i<2;i++)strip(i?'HIGH FREQUENCY':'LOW FREQUENCY',377+447*i,26,395,accent)
}else if(id===101){
 start(302,615,'#242932','#b5dcff',chalk,false,true)
 badge('560',151,38,35,165, chalk)
 strip('GRAPHIC EQUALIZER',151,73,257)
 for(let [j,t] of ['−12','−4','0','+4','+12'].entries())txt(t,70+46.5*j,106,14)
 for(let i=0;i<10;i++){
  let y=141+44*i
  txt(['16K','8K','4K','2K','1K','500','250','125','63','31'][i],34,y,15,chalk,37)
  eqslider(i+1,163,y,186,'#e6e8e8')
  rect(274,y-3,8,6,'#66aee8',1)
 }
 txt('PROPORTIONAL Q',151,583,14,accent,230,700,font,2)
}else if(id===102){
 start(456,705,'#333038','#debcf5',chalk,false,true)
 badge('UV EQ',228,33,27,260);strip('STEREO EQUALISER',228,61,391)
 for(let i=0;i<2;i++){
  let x=121+i*214,n=i?1:11
  strip(i?'HF':'LF',x,92,185,accent)
  knob(n,x-49,153,28,'Gain','rib','#9b68b4')
  knob(n+1,x+50,153,26,i?'kHz':'Hz','rib','#664384')
  let y=289+158*i,m=i?7:3
  strip(i?'LMF':'HMF',228,y-66,395,accent)
  knob(m,77,y,32,'Gain','rib','#a572c7')
  knob(m+1,185,y,26,'Q','rib','#684083')
  knob(m+2,299,y,32,'Freq','rib','#9867b9',i?['100','182','332','604','1.1k']:['600','1.2k','2.3k','4.6k','9k'])
  button(m+3,397,y,'Focus',70,'pad','#d2aaee')
 }
 strip('ULTRAVIOLET',228,544,390,accent)
 knob(13,131,613,32,'HPF • Hz','rib',slate)
 knob(14,325,613,32,'Trim • dB','rib',slate)
}else if(id===103){
 start(1024,215,'#102140','#9bd3fa',chalk,true,true)
 badge('Envelope',132,92,30,158,chalk)
 txt('IMPULSE SHAPER',132,122,12,accent,151,700,font,1.4)
 for(let i=0;i<4;i++){
  let x=273+147*i
  knob(i+1,x,110,40,['Attack','Freq A','Sustain','Freq S'][i],'alloy',silver,i%2?(i===1?['20','36','66','121','220','400','728','1.3k','2.4k','4.4k','8k']:['50','88','157','277','490','866','1.5k','2.7k','4.8k','8.5k','15k']):['−15','−12','−9','−6','−3','0','3','6','9','12','15'])
  txt(i%2?'Hz':'dB',x,29,13,accent)
 }
 rule(793,31,152)
 button(5,892,61,'Mode',142,'pad','#9ad4fa')
 button(6,892,139,'Auto Gain',94,'pad','#9ad4fa')
}
else if(id===55){
 start(384,370,'#303967',yellow,chalk,false,true)
 badge(name,192,46,34,286)
 notes='The yellow center controls transformer input gain. The silver outer ring trims the output. Both controls run from -24 to +24 dB.'
 strip('GAIN',192,96,294)
 knob(2,192,211,80,'','rib','#a6b1c5')
 rotor(1,192,211,47,'rib',yellow)
 strip('TRIM',192,324,294)
}else if(id>=87&&id<=91){
 const w=[520,346,708,930,520][id-87]
 start(w,404,'#cdccc8','#2a2928','#212326',false,true)
 badge(name,w/2,43,31,w-96,ink,serif)
 line(38,73,w-38,73,'#585653');line(38,75,w-38,75,'#ffffffb0')
 const ruby='#b32b23'
 if(id===87){
 notes='A large machined alloy input dial is flanked by the four preamp switches. The brushed silver plate and red keys follow the input section of the valve strip.'
 knob(2,260,211,83,'Gain','alloy')
 button(1,83,151,'Input',97,'pad',ruby);button(3,83,267,'High Gain',94,'key',ruby)
 button(4,432,151,'Phase',83,'key',ruby);button(5,432,267,'Pad',83,'key',ruby)
 }
 if(id===88){
 notes='The variable high pass and red filter switch are lifted out of the 737 input section. The filter keeps its original 0–10 dial.'
 knob(2,173,192,63,'High Pass','alloy');button(1,173,327,'Filter',85,'key',ruby)
 }
 if(id===89){
 notes='The four small optical controls retain their order below the warm reduction meter. The silver face carries independent stereo link and fast attack switches.'
 meter(354,155,244,122,'GR','#ffc27e',1)
 button(5,99,129,'Stereo Link',108,'key',ruby);button(6,99,198,'Fast Attack',112,'key',ruby);button(7,605,155,'Compressor',126,'key',ruby)
 group([[1,'Threshold'],[2,'Ratio'],[3,'Attack'],[4,'Release']],116,304,159,43,'alloy')
 }
 if(id===90){
 notes='Four bands share the original brushed silver surface. The middle pair have independent Q and frequency multiplier keys.'
 ;[[1,2],[3,6,4,5],[7,10,8,9],[11,12]].forEach(([g,h,q,b],j)=>{
 let x=112+j*213
 if(j)rule(x-107,97,263)
 knob(g,x,157,42,['Bass','Lo Mid','Hi Mid','Treble'][j],'alloy')
 knob(h,x,296,37,'Frequency','silver')
 if(q){button(q,x+74,150,'Q',43,'key',ruby);button(b,x+74,291,'×10',47,'key',ruby)}
 })
 button(13,860,162,'EQ',59,'key',ruby)
 }
 if(id===91){
 notes='The output amplifier has separate saturation and output controls. The large concentric metal cap matches the input module.'
 knob(2,143,218,72,'Drive','alloy');knob(1,377,218,72,'Output','alloy')
 }
}else if(id===92||id===93){
 start(398,358,'#bcbbae','#272932','#18191c',false,true)
 badge(name,199,43,29,289);strip(id===92?'INPUT':'HIGH PASS',199,89,316)
 if(id===92){
 notes='The purple line gain, black mic gain and blue source key use the layout and colors of the ATB input section.'
 group([[2,'Line Gain','rib','#773b7b'],[3,'Mic Gain','rib',black]],111,183,176,43)
 button(1,199,286,'Path',102,'pad',azure)
 }else{
 notes='The 100 Hz high-pass switch has its own panel. The original EQ cassette now contains only its four bands.'
 button(1,199,201,'100 Hz',90,'key',azure)
 }
}else if(id===94){
 start(374,316,'#777b75',paper,chalk,false,true)
 badge(name,187,46,30,305,paper,serif);strip('BAND LIMIT',187,100,285)
 notes='The fixed roll-offs are part of the original input circuit. A single winged switch engages both poles on this separate gray cassette.'
 knob(1,187,195,52,'Filters','bar',black,['OUT','IN'])
}else if(id===54){
 start(605,349,'#777b75',paper,chalk,false,true)
 notes='The red trim wing, stereo mode and spread control share the gray input cassette. The filter network has its own module.'
 badge('Abbey',302,43,36,294,paper,serif);strip('INPUT',302,92,498)
 group([[1,'Input','bar',black],[2,'Spread','bar',silver],[3,'Gain','bar',red]],112,204,190,53)
}else if(id===9){
 start(1250,260,'#1b1b1c',chalk,ivory,true,true)
 notes='Rev D blackface. Large silver centers and numbered black skirts dominate the left. Attack and release stack beside the ratio bank. The original meter selector is omitted because this effect exposes gain reduction only.'
 for(let i=0;i<2;i++){
 let x=174+i*276;circle(x,125,102,'#101010');arc(x,125,102,-2.61,2.61,'#75736b',1.6)
 for(let j=0;j<=40;j++){let a=(j/40-.5)*4.75;line(x+S(a)*76,125-C(a)*76,x+S(a)*(j%5?81:85),125-C(a)*(j%5?81:85),ink,1.6)
 if(!(j%5))txt(['∞',48,36,30,24,18,12,6,0][j/5],x+S(a)*93,125-C(a)*93,15)}
 get(i+1);rotor(i+1,x,125,70,'silver',black);txt(i?'OUTPUT':'INPUT',x,220,19,ink,100,700,cond,2)
 }
 knob(3,630,62,27,'Attack','disc',black,['1','2','3','4','5','6','7']);knob(4,630,184,27,'Release','disc',black,['1','2','3','4','5','6','7'])
 label('RATIO',761,31,75);get(5);parts.push({n:5,x:750,y:129.5,r:38,type:'ratio'});[20,12,8,4].forEach((v,i)=>{let y=65+i*43;rect(733,y-16,33,34,'#060708');rect(736,y-14,27,28,vert(y-14,28,'#636363','#393939','#0d0d0d'),2);txt(v,785,y,16)})
 meter(986,107,284,156,'GR  dB');badge('1176',1000,222,42,200,ink,'Arial');label('LIMITING AMPLIFIER',1155,221,95,11);screw(1180,49);screw(1180,165)
}else if(id===24){
 start(1240,354,'#c8c6bd',dark,'#252525',true,true);font=serif
 notes='Silver leveling amplifier. The broad center meter, mirrored 0–100 scales, scalloped black knobs and understated type follow the mono unit. Only the modeled mode switch is active in the design.'
 badge('LA-2A',620,39,34,246);txt('LEVELING  AMPLIFIER',620,72,16,ink,340,700,serif,3)
 meter(620,190,317,191,'VU','#efe3b9',1)
 for(let i=0;i<2;i++){let x=i?965:275;knob(i+1,x,184,78,'','bake',black,Array.from({length:11},(_,i)=>i*10));txt(i?'PEAK  REDUCTION':'GAIN',x,309,20,ink,290,700,serif,1)}
 button(3,99,117,'Compress',97,'toggle');label('LIMIT',99,86,75,12);pilot(1144,245);label('POWER',1144,277,85,13);screw(415,34);screw(824,34);screw(415,318);screw(824,318)
}else if(id===27||id===58){
 start(1340,166,'#161619',chalk,white(),true)
 function white(){return '#eeeae0'}
 notes='EL8 family. Four large pale fluted knobs sit to the right of the LED ratio bank. The detector and audio switches are separate from the gain-reduction ladder.'
 badge(name,141,39,27,176,ink,'Arial');label('COMPRESSOR',143,68,166,12)
 get(5);parts.push({n:5,x:304,y:60,r:96,type:'leds'});label('RATIO',265,28,84);for(let i=0;i<8;i++){let x=220+24*i;led(x,60,'#fc4935',false,5);txt(['1:1','2','3','4','6','10','20','NUKE'][i],x,81,10,ink,23)}
 lampBar(219,114,20,11);label('GAIN REDUCTION',321,140,200,12)
 button(6,488,49,'Det HP',92,'pad',yellow);button(7,488,117,'Audio',92,'pad',yellow)
 group([[1,'Input'],[2,'Attack'],[3,'Release'],[4,'Output']],620,75,160,48,'rib',ivory)
 if(id===27){button(8,1204,72,'Band Emph',84);button(9,1272,72,'HP',49)}else button(8,1240,74,'Comp',60,'toggle')
}else if(id===11){
 start(1110,240,'#141417','#f5f3e6',chalk,true)
 notes='Original 160 VU. A wide white meter sits on the right, with three silver-topped controls, paired threshold lamps and a small meter switch on the black panel.'
 for(let x of [46,1064]){rect(x-12,0,24,240,horiz(x-12,24,'#462415','#975632','#442517'))}
 badge('160',132,78,48,110);label('COMPRESSOR',132,123,114,12);label('LIMITER',132,142,110,12)
 group([[1,'Threshold'],[2,'Compression'],[3,'Output Gain']],280,123,158,48,'disc',black)
 led(241,39,'#7ad778');led(320,39,'#ed4935',false);txt('BELOW',207,38,10);txt('ABOVE',353,38,10)
 button(4,706,119,'Meter',72,'toggle');meter(902,117,265,157,'VU','#f4f1df')
}else if(f==='176'){
 name=id===63?'176 Bus':'176';start(1260,340,'#292824',paper,paper,true,true);font=serif
 notes='Tube limiting amplifier. A dark engraved plate, patch sockets, metal dial faces and large center meter replace the earlier row of uniform knobs. Verniers are represented by the dial skirts.'
 badge(name,630,41,34,247);meter(630,167,294,161,'VU','#f3d395',1);caps('LIMITING AMPLIFIER',630,284,320,17)
 for(let x of [95,1165]){circle(x,73,22,spun(x,73));circle(x,73,13,'#0a0b0c');txt(x<100?'IN':'OUT',x,110,13)}
 knob(1,259,164,83,'Input','disc',black,scale10);knob(2,990,164,83,'Output','disc',black,scale10)
 knob(3,420,95,30,'Ratio','flute');knob(4,420,235,30,'Attack','flute');knob(5,839,235,30,'Release','flute');pilot(839,90);extra(6,1161,250)
}else if(f==='2254'){
 name=id===64?'2254 Bus':'2254';start(528,540,'#424e5a',paper,paper,false)
 notes='Early cassette proportions with a tall meter, gray-blue enamel and stepped metal-skirt controls. The compressor occupies the face. The unavailable limiter is omitted.'
 badge(name,135,50,33,204);meter(386,116,169,152,'GR  dB','#f8e5aa')
 strip('COMPRESS',140,99,224);knob(3,135,183,46,'Ratio','bar','#405b77')
 knob(4,137,359,60,'Threshold','disc','#243e5b');knob(5,377,330,59,'Recovery','bar','#496887')
 line(37,451,491,451);knob(1,94,490,19,'Input','silver');knob(2,232,490,19,'Make Up','silver');extra(6,419,485,'Comp');if(id===14)led(430,488)
}else if(f==='2500'){
 name=id===69?'2500 Bus':'2500';start(1410,206,'#242428','#fffdfa',chalk)
 notes='The black rack face separates the blue compressor controls from the rectangular tone switches, dual cream VU meters and output trim. Both meters represent the shared stereo stage.'
 strip('COMPRESSOR',339,25,577);group([[4,'Threshold'],[5,'Attack'],[3,'Ratio'],[6,'Release'],[7,'Variable']],106,103,116,33,'api',black)
 strip('TONE',754,25,218);[9,10,8].forEach((n,j)=>{let x=678+76*j;for(let a=0;a<3;a++)led(x,54+a*14,'#46fd70',a==1,3);button(n,x,128,['Knee','Weight','Type'][j],70)})
 meter(963,92,165,98);meter(1139,92,165,98);badge(name,1047,170,25,276)
 knob(1,1280,65,22,'Trim','api');knob(2,1280,150,22,'Output','api');extra(11,1346,100)
}else if(f==='33609'){
 start(1200,290,'#464b52',chalk,paper,true,true)
 notes='Metal-knob C revision. Limiter and compressor sections flank a pair of reduction meters. One set of blue controls is shared across the two channels.'
 strip('LIMITER',260,35,396);strip('COMPRESSOR',923,35,446)
 knob(6,131,138,46,'Limit','bar','#2769a0');knob(7,292,138,46,'Recovery','bar','#2769a0')
 button(8,408,107,'Attack',80,'toggle');button(10,408,205,'Limit In',78,'toggle')
 meter(571,86,184,95,'GR  dB');meter(571,198,184,95,'GR  dB')
 group([[1,'Threshold'],[2,'Ratio'],[4,'Recovery'],[3,'Make Up']],736,131,115,35,'bar','#2c689d')
 button(5,789,226,'Attack',80,'toggle');button(9,911,226,'Comp In',80,'toggle');badge(name,1063,241,23,175)
}else if(f==='670'){
 start(1170,550,'#21211f',ivory,'#e6dfca',true,true);font=serif
 notes='The deep twin-meter chassis is based on the original stereo unit. The left and right engravings mirror the shared controls. The matrix switch sits on the center axis.'
 badge('670',585,47,46,140);caps('STEREO LIMITER',585,96,260,18)
 for(let i=0;i<2;i++){let x=i?889:281;meter(x,155,321,194,'GR  dB','#f4e0ac',1);txt(i?'RIGHT   •   VERTICAL':'LEFT   •   LATERAL',x,288,17,ink,290,700,serif,2)
 knob(1,x-121,402,56,'Input','bake',black,scale10);knob(2,x+33,402,46,'Threshold','bake');knob(3,x+162,402,36,'Time Const','wing',black,['1','2','3','4','5','6'])}
 button(4,585,228,'Matrix',109,'toggle');pilot(584,326);line(585,377,585,486,ink,1)
}else if(f==='9146'){
 start(1140,245,'#1f2022',chalk,ivory,true,true);name=id===81?'CB9146 Bus':'9146'
 notes='The CB9146 photo shows a dark rack with twin meters. The attack, release and level controls share one stereo setting here. Knob inserts are an estimate from the available photos.'
 badge(name,566,37,27,251);meter(422,130,210,122);meter(704,130,210,122)
 group([[1,'Input'],[2,'Output']],109,121,130,39,'disc');group([[4,'Attack'],[5,'Release']],886,121,133,39,'disc')
 knob(3,564,135,27,'Ratio','disc');extra(6,1064,52)
}else if(f==='CL'){
 start(1250,265,'#16499b',chalk,whiteInk());function whiteInk(){return '#f5f1e3'}
 notes='Blue enamel and black ridged knobs. Gain, ratio and threshold lead into the meter, followed by the two timing knobs and the small mode selector.'
 badge('CL 1B',151,39,31,184);label('OPTO COMPRESSOR',371,40,225,16)
 group([[1,'Gain'],[2,'Ratio'],[3,'Threshold']],126,146,158,49,'rib')
 meter(656,120,250,151,'VU','#f5eed2');button(7,655,219,'Meter',104,'toggle')
 group([[4,'Attack'],[5,'Release']],888,139,151,48,'rib');button(6,1152,139,'Timing',92,'toggle')
}else if(f==='Compactor'){
 start(472,608,'#362a26','#f4ede6','#cdc7c4',false,true)
 badge('Compactor',236,44,35,300);more=['Korneff']
 notes='Linked upward and downward compression with automatic makeup and a separate sample-peak limiter.'
 for(let j=0;j<3;j++){
  let x=76+151*j,col=['#76e2c4','#ffba70','#ee8d81'][j],y=j?161:508
  txt(['LOW','HIGH','LIMIT'][j],x,103,22,col)
  rect(x-6,151,12,369,'#101012',4)
  for(let k=0;k<=12;k++){let v=161+347*k/12,w=k%3?9:16;line(x-20-w,v,x-20,v,ink,2);line(x+20,v,x+20+w,v,ink,2)}
  get(j+1);parts.push({n:j+1,x,y:334.5,r:173.5,type:'vertical',tiles:[sprite(56,66,()=>{rect(-25,-30,50,60,vert(-30,60,'#aaa','#eee','#999','#eee','#aaa','#f4f4f4','#888'),3,black,2);rect(-24,-2,48,4,'#161617')})]})
  rect(x+45,145,18,379,black)
  for(let i=0;i<24;i++)rect(x+48,152+i*15.4,12,12,'#303537')
  
 }
}else if(f==='G'){
 start(466,830,'#505051','#f0f0f0','#e8e8e8',false,true)
 notes='Brushed metal panel, blue caps with silver rims and a black compression meter. The five controls and detents follow the G-Bus processor.'
 badge('G-Bus',233,32,32,170)
 rect(37,62,392,722,'#0000',13,'#d4d5d7',1.6)
 for(let x of [113,353])screw(x,32,12)
 c.save();c.shadowColor='#000c';c.shadowBlur=17;c.shadowOffsetY=10
 rect(76,75,314,249,'#242424',4,'#151515',3);c.restore()
 for(let j=0;j<9500;j++){c.fillStyle=random()<.5?'#ffffff10':'#00000020';c.fillRect(79+random()*308,78+random()*242,1,1)}
 rect(87,88,292,143,horiz(87,292,'#5d6263','#fbffff','#525757','#44494c','#fbffff','#4b4f51'),3,'#111')
 rect(95,95,276,129,horiz(95,276,'#242424','#060607','#010101','#080809'))
 for(let j=0;j<=5;j++){let a=(j-2.5)*.31
 let dx=S(a),dy=C(a)
 line(233+dx*150,296-dy*150,233+dx*168,296-dy*168,ink,2)
 txt(j*4,233+dx*184,296-dy*184,17,ink,27,500)}
 txt('dB',233,193,19);txt('COMPRESSION',233,212,14)

 circle(233,277,19,vert(257,38,'#4a4a4a','#080808'),'#101010',2);line(223,291,243,263,'#080808',5)
 function pot(n,x,y,label,unit,marks){
  let [,v,lo,hi]=get(n),a=((v-lo)/(hi-lo)-.5)*P*1.5
  txt(label,x,y-69,16)
  let count=marks?marks.length-1:10
  for(let i=0;i<=count;i++){
   let b=(i/count-.5)*P*1.5,dx=S(b),dy=C(b)
   circle(x+dx*43,y-dy*43,3.25,ink)
   if(marks)txt(marks[i],x+dx*(marks[i]=='Auto'?65:58),y-dy*54,14,ink,38)
  }
  if(!marks){txt(lo,x-48,y+31,13);txt(hi,x+48,y+31,13)}
  txt(unit,x,y+49,14)
  circle(x,y,35,'#b8beb5')
  circle(x,y,31,vert(y-31,62,'#468eb6','#206890'))
  parts.push({n,x,y,r:35,type:'dial',tiles:[sprite(72,72,()=>rect(-2.75,-29,5.5,23.5,'#b6b9bb'))]})
 }
 pot(1,148,418,'THRESHOLD','dB');pot(2,318,418,'MAKE UP','dB')
 pot(3,148,559,'ATTACK','ms',['.1','.3','1','3','10','30'])
 pot(4,318,559,'RELEASE','s',['.1','.3','.6','1.2','Auto'])
 pot(5,233,701,'RATIO',': 1',['2','4','10'])
 txt('STEREO BUS COMPRESSOR',233,807,15,ink,330,700,cond,1.4)
}else if(f==='1973'||f==='SMC'){
 let sm=f==='SMC';start(1570,sm?506:403,sm?'#103f8a':'#202126',sm?chalk:'#f1c34f',chalk)
 notes=sm?'Three horizontal bands use the blue mastering panel, five detented controls per band, individual band and solo switches, and a separate crossover section.':'Three outlined FET bands and two crossover selectors occupy the left. The yellow print, black controls and twin output meters follow the rack unit.'
 if(sm){
 badge('SMC 2BM',1307,54,40,388);label('MULTIBAND COMPRESSOR',1307,93,379)
 for(let i=0;i<3;i++){let y=87+164*i;txt(['LOW','MID','HIGH'][i],102,y,18,ink,92);let j=6+7*i
 group([[j,'Threshold'],[j+1,'Ratio'],[j+2,'Gain'],[j+3,'Attack'],[j+4,'Release']],230,y,151,41,'rib');button(j+5,939,y,'Band',86,'toggle');button(j+6,1020,y,'Solo',75,'toggle');if(i<2)line(55,y+79,1061,y+79)}
 rule(1080,22,455);group([[1,'Low Split'],[2,'High Split']],1187,215,150,43,'rib');button(3,1460,211,'×4',63,'toggle');group([[4,'Output'],[5,'Balance']],1224,388,185,47,'rib')
 }else{
 for(let i=0;i<3;i++){let x=210+355*i,j=7+5*i
 rect(x-145,31,290,339,'#0000',9,accent,1.6);badge(['LOW','MID','HIGH'][i],x,56,18,133)
 group([[j,'Threshold'],[j+1,'Gain']],x-66,137,132,36,'disc');group([[j+2,'Attack'],[j+3,'Release']],x-66,264,132,36,'disc')
 button(j+4,x,337,'Status',90,'toggle')
 if(i<2)knob(i+1,x+177,196,23,'X-Over','flute',yellow)
 }
 badge('1973',1296,42,35,330);meter(1198,139,182,113);meter(1395,139,182,113);knob(4,1232,280,37,'Output','disc');knob(5,1362,280,37,'Mix','disc');button(3,1127,276,'Big',68,'toggle');button(6,1463,276,'Air',70,'toggle')
 }
}else if(f==='Shadow'){
 start(1280,494,'#1b211e','#c0d79f','#dddac4',true,true);font=serif
 notes='Twin square meters, green pilot lamps, stepped black dials and a central optical eye distinguish the two-stage design. Both sides follow the shared stereo controls.'
 meter(288,128,327,165,'VU','#c1ca9b');meter(992,128,327,165,'VU','#c1ca9b')
 badge('Shadow',640,55,38,277,ivory,serif);circle(640,141,49,'#121612','#a8a792',3);circle(640,141,39,rad(640,141,41,'#141c18','#91f48f','#1c543c'));circle(640,141,18,'#162621')
 strip('OPTICAL',222,261,320);strip('DISCRETE',738,261,625)
 group([[1,'Threshold'],[2,'Gain']],152,353,146,49,'gear');group([[3,'Threshold'],[4,'Ratio'],[6,'Attack'],[7,'Recover'],[5,'Gain']],452,352,138,39,'gear')
 knob(11,1152,350,50,'Transformer','bar',green);button(8,222,442,'Optical',95,'toggle');button(9,634,442,'Discrete',95,'toggle');button(10,936,442,'90 Hz',105,'toggle')
}else if(f==='TG'||f==='Mu'){
 let tg=f==='TG';start(1260,370,tg?'#242c38':'#252643',tg?'#f0c748':'#eadbb0',ivory,true,true)
 notes=tg?'Zener limiter. Red level selectors sit outside two cream meters. Smaller blue-gray switches carry the timing, sidechain and mode selections.':'Deep violet-blue rack, warm dual VU windows and raised black dial grips. The plug-in exposes one linked set of threshold, attack, recovery and level controls.'
 badge(name,630,40,32,236,accent,tg?cond:serif)
 meter(394,112,202,116,'GR  dB');meter(866,112,202,116,'GR  dB');pilot(630,111)
 knob(1,161,150,68,'Input',tg?'bar':'gold',tg?red:black);knob(tg?2:3,1099,150,68,'Output',tg?'bar':'gold',tg?red:black)
 if(tg){group([[3,'Sidechain'],[4,'Attack'],[5,'Release'],[6,'Mode']],361,265,174,41,'bar','#5e7f9d');button(7,166,300,'Sensitivity',112,'toggle');button(8,1096,300,'THD',110,'toggle')}
 else{group([[2,'Threshold'],[4,'Attack'],[5,'Recovery']],405,264,222,46,'gold');button(6,163,300,'Mode',92,'toggle');button(7,1098,300,'70 Hz',87,'toggle')}
}else if(f==='Alpha'){
 start(1460,390,'#192937','#9aeaff','#e1e9ee',true,true)
 notes='Dark blue mastering plate with illuminated concentric dials. Two processing groups share the center LED arc and a dedicated clipping control.'
 badge('Alpha',730,52,38,208,accent,'Arial')
 for(let i=0;i<29;i++){let a=(i/28-.5)*4.8;led(730+113*S(a),200-113*C(a),i<21?'#51d7ff':'#fc6335',i<7,4)}
 knob(16,730,200,61,'Soft Clip','glow',slate);button(18,730,333,'Clip',90,'pad',azure)
 group([[1,'Threshold'],[4,'Attack'],[5,'Release'],[2,'Ratio']],124,101,134,39,'glow',slate)
 group([[11,'Niveau'],[12,'Pivot'],[13,'Sidechain'],[15,'Mix']],935,101,134,39,'glow',slate)
 group([[3,'Gain'],[14,'SC Mode']],124,263,135,41,'glow',slate)
 ;[6,7,8,9,10,17].forEach((n,i)=>button(n,[397,525,930,1054,1183,1310][i],262,['Auto Atk','Auto Rel','Mid / Side','Warm','Feed Fwd','Filter'][i],107,'pad',azure))
}else if(f==='Exciter'){
 start(1200,198,'#c4c6c9','#263865','#181b28',true,true)
 notes='The 204 puts two identical six-control paths side by side. This version enlarges one linked bank, retaining the silver finish, blue-tipped dials, drive lamp and independent section switches.'
 badge('Exciter',146,82,38,180,accent,'Arial');txt('204',147,122,22,ink,131,700,cond,5)
 led(267,95,'#61e773');label('LINK',267,121,40,12)
 for(let j=0;j<2;j++){let x=384+412*j;strip(j?'AURAL EXCITER':'BIG BOTTOM',x+102,29,305,accent);button(7+j,x+293,26,'In',48,'pad','#91be8b')
 for(let i=0;i<3;i++){let n=3*j+1+i;knob(n,x+130*i,101,35,['Drive','Tune','Mix','Tune','Harmonics','Mix'][n-1],'smooth','#121215',n===2?['50','80','110','145','190']:n===4?['.8k','2k','3k','4k','6k']:['0','','5','','10']);}}
 led(447,64,'#42fd84',true,4);rule(724,53,116)
}else if(f==='Pultec'){
 start(1320,380,'#506476',chalk,paper,true,true);font=serif
 notes='Blue-gray steel, ivory legends and scalloped black Bakelite. The paired boost and attenuation controls share the bass selector. Bandwidth sits between the two frequency sections.'
 badge('EQP-1A',660,49,33,298);caps('PROGRAM EQUALIZER',665,85,289,16)
 for(let [n,x,l] of [[2,161,'BOOST'],[3,389,'ATTEN'],[5,925,'BOOST'],[8,1156,'ATTEN']]){knob(n,x,147,70,'','bake',black,scale10);txt(l,x,43,19,ink,148,700,serif,2)}
 knob(1,275,284,47,'','wing');knob(4,820,282,46,'KCS','wing');knob(7,1040,282,41,'Atten Sel','wing')
 knob(6,611,208,52,'Bandwidth','bake',black,scale10);label('SHARP',542,301,76,12);label('BROAD',680,301,71,12)
 pilot(93,307);txt('LOW FREQUENCY • CPS',275,361,15,ink,280,700,serif,2);screw(1216,309)
 }else if(id===31){
 const isB=!!item.modelB
 start(364,890,isB?'#1b2027':'#25272a',isB?'#95d3ff':'#81c6ef',chalk,false)
 name=isB?'550B':'550A'
 notes=(isB?'Four bands with independent low and high mids.':'Three bands. BP engages the 50 Hz to 15 kHz band pass.')+' Use the A/B switch to change models. The outer collars select frequency and the blue caps set gain.'
 badge(name,W/2,43,38,W-72,chalk,'Arial')
 get(1);parts.push({n:1,x:182,y:798,r:80,type:'model'})
 // Only controls on the selected plate are visible.
 for(let n=isB?2:11;n<=(isB?10:20);n++)used.add(n)
 function stack(isB,x,off){
 let data=isB?[[8,9,10,'HF'],[6,7,0,'HM'],[4,5,0,'LM'],[1,2,3,'LF']]:[[6,7,8,'HF'],[4,5,9,'MF'],[1,2,3,'LF']]

 data.forEach(([fr,g,sw,b],i)=>{
 let y=(isB?158:192)+i*(isB?184:231),r=isB?45:55,op=get(fr+off)[5]
 get(g+off)
 if(i)line(x-139,y-(isB?93:118),x+139,y-(isB?93:118),'#95989b')
 txt(b,x-116,y,20,accent,42,700,cond)
 for(let j=0;j<op.length;j++){let a=(j/(op.length-1)-.5)*4.48
 txt(fmt(+op[j]),x+S(a)*(r+34),y-C(a)*(r+34),15,accent,45)}
 for(let j=0;j<11;j++){let a=(j/10-.5)*4.54;txt([-12,-9,-6,-4,-2,0,2,4,6,9,12][j],x+S(a)*(r+14),y-C(a)*(r+14),12,ink,20);line(x+S(a)*r,y-C(a)*r,x+S(a)*(r+5),y-C(a)*(r+5),ink,1.8)}
 rotor(fr+off,x,y,r,'alloy',black);rotor(g+off,x,y,r*.66,'rib','#115ca4')
 if(sw)button(sw+off,x+119,y-5,b==='MF'?'BP':'Shelf',53,'key',b==='MF'?yellow:'#d3d1bf')
 })
 }
 stack(isB,W/2,isB?10:1)
 more=['2448']
 rect(99,766,166,63,'#111418',7,'#565b5d',2)
 for(let i=0;i<2;i++){
  let on=Number(isB)===i,x=104+i*79
  rect(x,771,77,53,on?vert(771,53,'#a2dbff','#58a7e1'):'#30343a',4,'#090a0b',2)
  txt(i?'B':'A',x+38,798,26,on?'#101c2c':chalk,61,800)
 }
 txt('PROPORTIONAL  Q',W/2,860,14,accent,W-80,700,cond,2)
}else if(f==='AR'&&[34,77].includes(id)){
 let full=id===77;start(full?1170:880,380,'#543552','#ece3cf',chalk,true,true)
 notes='Four horizontal gain faders sit under the frequency selectors on the purple A-Range face. '+(full?'The six end filters have their own pushbutton block.':'This EQ-only variant leaves the filter bank to the separate Filters module.')
 badge(name,165,43,30,211,ivory,serif);strip('EQUALISATION',570,43,524)
 for(let i=0;i<4;i++){let x=146+i*197;knob(1+i*2,x,156,47,'','disc',black)
 strip(['LOW','LOW MID','HIGH MID','HIGH'][i],x,238,166);eqslider(2+i*2,x,289,148,i%2?'#bec3c8':ivory)
 txt('−15              0              +15',x,327,14,ink,161,600,cond)}
 if(full){rule(846,36,298);strip('HIGH PASS',980,81,206);strip('LOW PASS',980,212,206);for(let i=0;i<6;i++)button(i+9,915+i%3*65,i<3?128:259,['25','50','100','9k','12k','15k'][i],56);button(15,980,323,'EQ',70,'toggle')}
}else if(f==='1073'&&[4,5,30,75].includes(id)){
 let full=id===4||id===5,cls=id===75;start(full?1480:995,full?345:284,'#485865',chalk,paper,true,true)
 notes='A slate-blue 80-series cassette with nested frequency rings, pale gain knobs and a blue high-pass selector. '+(full?'The right-hand compressor is a separate 2254-derived section.':'This panel exposes the EQ section alone.')
 if(full)more=['2254']
 badge(name,194,41,28,280);strip('EQUALISER',645,42,510)
 if(full){knob(1,137,145,50,'Input','bar',red);knob(2,137,270,24,'Trim','bar',ivory)}
 let startX=full?320:153
 let vals=full?[[0,3,'12 kHz'],[4,5,'Mid'],[6,7,'Low']]:[[0,5,'12 kHz'],[3,4,'Mid'],[1,2,'Low']]
 vals.forEach(([n,g,l],i)=>{let x=startX+(full?181:222)*i
 if(n){knob(n,x,153,53,l,'flute',black);get(g);rotor(g,x,153,34,'bar','#acb1b4')}
 else knob(g,x,153,44,l,'bar','#afb4b5',['−','',0,'','+'])})
 if(cls||full){knob(full?8:6,full?860:811,152,41,'High Pass','bar','#206998');button(full?9:7,full?946:910,151,'EQ',51)}
 else{label('EQUALISER',842,145,168,18);label('HI  /  MID  /  LO',842,171,166,15)}
 if(full){button(10,949,257,'Color',62);rule(995,29,286);strip('COMPRESSOR',1220,42,386)
 group([[11,'Threshold'],[12,'Make Up']],1107,122,147,39,'disc');group([[13,'Ratio'],[14,'Recovery']],1107,257,147,39,'bar','#45769b');button(15,1380,164,'Comp',77,'toggle')}
}else if([37,38,42,7,57,62].includes(id)){
 let comp=id===7||id===57||id===62,all=id===7,lo=f==='Pink'?'#cf7398':f==='Brown'?'#744935':'#181b1c'
 if(id===62)name='Sub Master'
 start(all?1100:comp?742:378,857,'#6c7273',chalk,chalk,false)
 notes='4000-series signal flow, with color-coded HF, two mid bands and a '+({Pink:'pink G-series',Brown:'brown 02',Black:'black 242'}[f])+' low-frequency cap. '+(comp?'The adjacent compressor and gate sections are separated from the equalizer by module seams.':'A narrow upright cassette keeps the four bands in descending order.')
 if(comp)more=all?['Brown','Pink','G','4000']:['G']
 badge(name,W/2,45,29,W-74);strip('EQUALISER',187,94,304)
 let oo=all?1:0
 ;[[9,10,0,'HF',red],[6,7,8,'HMF','#317d56'],[3,4,5,'LMF','#2477a0'],[1,2,0,'LF',lo]].forEach(([fr,g,q,b,col],i)=>{
 let y=192+i*167
 if(i)line(23,y-84,353,y-84,'#464948')
 txt(b,47,y-63,13,ink,66)
 knob(fr,79,y,31,'Freq','rib',col);knob(g,191,y,36,'Gain','rib',col,['−','','0','','+'])
 if(q)knob(q,303,y,25,'Q','rib',col)
 else button((i?11:12)+oo,303,y,(id===42||id===62)?i?'÷3':'×3':'Bell',66)
 })
 if(comp){
 rule(371,78,746);strip('BUS COMPRESSOR',555,94,309)
 meter(556,206,256,133,'GR  dB','#ffdc98')
 group([[14+oo,'Threshold'],[15+oo,'Make Up']],485,378,141,39,'rib',ivory)
 group([[16+oo,'Attack'],[17+oo,'Release']],485,540,141,39,'rib',ivory)
 knob(18+oo,486,697,40,'Ratio','rib',ivory);button(19+oo,623,694,'Comp In',85)
 button(13+oo,95,794,'EQ In',80);button(20+oo,552,803,'Quality',112,'pad',yellow)
 if(all){button(11,202,794,'Model',101,'pad',yellow);button(32,291,794,'EQ Pre',65)
 rule(740,78,746);dyn(741,110,22)}
 }else label('PARAMETRIC  EQ',189,803,280,14)
 function dyn(x,y,n){
 strip('DYNAMICS',x+178,y,297)
 group([[n+1,'Ratio'],[n+2,'Threshold']],x+82,y+103,150,36,'rib',silver)
 knob(n+3,x+85,y+252,34,'Release','rib',silver);button(n+4,x+232,y+251,'Attack',86)
 button(n,x+306,y+185,'In',54);strip('EXPANDER',x+174,y+355,290)
 group([[n+5,'Threshold'],[n+6,'Range']],x+83,y+454,149,36,'rib',green)
 knob(n+7,x+84,y+592,32,'Release','rib',green);button(n+8,x+214,y+591,'Gate',61);button(n+9,x+290,y+591,'Attack',65)
 lampBar(x+311,y+384,10,14,3,true)
 }
}else if(f==='4000'||f==='Gate'){
 let gate=f==='Gate',off=id===3?1:0
 start(355,808,'#6e7474',chalk,chalk,false)
 notes=gate?'The E-series green expander controls sit beneath a filter pair. The small sidechain routing switch is specific to this combined module.':'Silver-gray compressor knobs and a green gate section are separated by two LED reduction ladders. Fast attack stays on a pushbutton.'
 badge(name,177,44,28,282)
 strip(gate?'FILTERS':'COMPRESSOR',177,98,296)
 if(gate){group([[1,'High Pass'],[2,'Low Pass']],93,199,164,42,'rib',black);button(8,177,308,'Routing',108,'pad',yellow)}
 else{group([[1+off,'Ratio'],[2+off,'Threshold']],89,187,147,37,'rib',silver)
 knob(3+off,89,325,37,'Release','rib',silver);button(4+off,234,308,'Fast Attack',110)
 lampBar(308,147,12,15,4,true);if(off)button(1,229,380,'In',77)}
 strip('EXPANDER  /  GATE',177,437,292)
 let n=gate?3:5+off;group([[n,'Threshold'],[n+1,'Range']],87,529,144,36,'rib',green)
 knob(n+2,88,681,35,'Release','rib',green);button(n+3,207,685,'Mode',66,'pad',yellow);button(n+4,282,685,'Attack',74)
 lampBar(311,474,11,14,3,true)
}else if([41,85].includes(id)){
 let full=id===85
 start(full?1360:1080,462,'#2a3867',yellow,chalk,true,true)
 notes='ISA 110 family. Gray gain controls and yellow frequency caps divide the two shelving sections from the two parametric bands. '+(full?'The right bay adds the two cutoff selectors.':'The original filter bay is available separately.')
 badge(name,171,48,34,236,yellow);strip('SHELVING',215,103,296);strip('PARAMETRIC',699,103,553)
 group([[3,'HF Freq'],[1,'LF Freq']],130,200,170,42,'rib',yellow);group([[4,'HF Gain'],[2,'LF Gain']],130,357,170,42,'rib',silver)
 rule(392,81,341)
 for(let i=0;i<2;i++){let n=i?5:9,x=487+i*313
 knob(n,x,200,42,'Frequency','rib',yellow);button(n+1,x+142,202,'Range',80)
 group([[n+2,'Gain'],[n+3,'Q']],x,356,142,40,'rib',silver)}
 if(full){rule(1034,78,342);strip('FILTERS',1180,103,241);knob(13,1145,203,39,'HPF','rib',yellow);knob(14,1145,355,39,'LPF','rib',yellow);button(15,1273,257,'EQ',75)}
}else if(f==='ATB'){
 let full=id===2
 start(385,full?1080:774,'#b5b4a7','#292d35','#171d23',false,true)
 notes='ATB channel fragment. The original vertical routing is retained, with paired black swept mids and blue shelf keys.'+(full?' Purple trim and separate mic gain sit at the top.':' The 100 Hz high-pass switch sits below the shelves.')
 badge(name,192,42,29,288)
 if(full){strip('INPUT',192,94,296);group([[3,'Line Gain'],[4,'Mic Gain']],102,178,169,38,'rib','#713b75');button(1,105,283,'Preamp',72);button(2,268,283,'Path',80,'pad',azure)}
 let y=full?374:95,n=full?6:1
 strip('EQUALISER',192,y,296)
 knob(n,106,y+88,39,'HF','rib');button(n+1,267,y+87,'Shelf',76,'key',azure)
 group([[n+2,'Hi Mid'],[n+3,'Freq']],106,y+233,161,39,'rib');group([[n+4,'Lo Mid'],[n+5,'Freq']],106,y+380,161,39,'rib')
 knob(n+6,106,y+518,39,'LF','rib');button(n+7,262,y+518,'Shelf',76,'key',azure);if(full)button(5,288,y+611,'EQ',75);else button(n+8,192,y+610,'100 Hz',89,'key',azure)
}else if(f==='130'){
 name=id===86?'ISA 130 Bus':'130'
 start(1070,318,'#303765',yellow,chalk,true,true)
 notes='The blue ISA 130 dynamics module supplies the yellow and gray caps and the reduction ladder. This version uses the compressor section alone, with room for the modeled input trim.'
 badge(name,164,54,39,220);label('DYNAMICS',162,93,203);lampBar(85,176,12,15,3);label('REDUCTION   dB',167,208,183,12);rule(286,28,258)
 group([[4,'Threshold','rib',yellow],[3,'Ratio','rib',silver],[1,'Input Trim','rib',red],[2,'Make Up','rib',silver]],386,96,162,42)
 group([[5,'Attack'],[6,'Release']],392,234,161,40,'rib',yellow);button(7,715,224,'Auto Release',123);extra(8,880,223,'Comp')
}else if(f==='Abbey'&&id!==54){
 let full=id===1,eq=id===35
 start(full?850:420,full?615:404,'#747674',ivory,chalk,false,true)
 if(full)name='Abbey Channel'
 notes='TG12345 cassette. Large winged switches, white etched markings and the muted gray panel follow the desk. '+(full?'The input and spread sit across the upper bay with the hold and EQ sections below.':eq?'Only the stepped bass and treble pair is shown.':'The dynamics selector sits above Hold and Recovery.')
 badge(name,W/2,42,32,W-90,paper,serif)
 if(full){strip('INPUT',422,99,655)
 group([[1,'Input','bar',black],[2,'Spread','bar',silver],[3,'Gain','bar',red]],193,199,228,54)
 rule(426,316,256);strip('DYNAMICS',219,326,343);strip('EQUALISER',634,326,343)
 knob(4,127,437,42,'Mode','bar');knob(5,296,437,44,'Hold','bar',silver);knob(6,214,547,25,'Recovery','bar')
 group([[7,'Treble'],[8,'Bass']],533,453,195,57,'bar',silver)
 }else if(eq){strip('EQUALISER',210,104,317);group([[1,'Treble'],[2,'Bass']],112,222,196,59,'bar',silver)}
 else{knob(1,210,141,40,'Mode','bar',black,['COMP','LIMIT']);group([[2,'Hold','bar',silver],[3,'Recovery','bar',black]],111,288,195,55)}
}else if(f==='737'){
 start(1650,443,'#c9c8c4','#202329','#202124',true,true)
 notes='The silver channel strip has a large input dial, illuminated mechanical meter, burgundy switches and a four-band valve EQ. Additional routing and quality controls follow their JSFX functions.'
 name='737 Response';badge(name,214,45,32,295,ink,serif)
 knob(2,158,179,78,'Gain','alloy');knob(7,303,179,36,'High Pass','alloy')
 ;[1,3,4,5,6].forEach((n,i)=>button(n,86+64*i,344,['Input','Hi Gain','Phase','Pad','Filter'][i],60,'key','#a73325'))
 rule(369,32,380);meter(603,116,306,153,'VU','#ffc27e',1)
 group([[8,'Threshold'],[9,'Ratio'],[10,'Attack'],[11,'Release']],435,265,109,31,'alloy')
 ;[12,13,14,15,16].forEach((n,i)=>button(n,426+i*85,367,['EQ Pre','Link','GR Meter','Fast','Comp'][i],73,'key',red))
 rule(842,32,380);strip('EQUALIZER',1140,47,496)
 ;[[17,18,0,0],[19,22,20,21],[23,26,24,25],[27,28,0,0]].forEach(([g,h,q,b],j)=>{
 let x=920+141*j;knob(g,x,128,38,['Bass','Lo Mid','Hi Mid','Treble'][j],'silver')
 knob(h,x,264,34,'Freq','silver');if(q){button(q,x-28,365,'Q',47,'pad',red);button(b,x+34,365,'×10',48,'key',red)}
 })
 button(29,920,364,'Sidechain',93,'key',red);button(30,1346,364,'EQ',74,'key',red)
 rule(1425,32,380);knob(31,1522,198,59,'Output','alloy');button(32,1520,353,'Power',87,'key',red)
}else if([33,72].includes(id)){
 start(640,326,'#454c41',paper,paper,true,true);font=serif
 notes='The green-board 610-A tone section has two broad stepped shelves. The large black fluted knobs and green-gray finish are drawn from the original tube console.'
 badge(name,320,48,33,405);group([[1,'100 cycles'],[2,'10 kilocycles']],178,172,278,71,'bake',black);extra(3,320,267,'EQ')
}else if([44,78].includes(id)){
 start(732,260,'#513650',ivory,ivory,true);badge(name,365,43,30,440,ivory,serif)
 notes='The original A-Range filter bank uses six independently selectable buttons. Two groups of three retain the marked high-pass and low-pass cutoffs.'
 for(let j=0;j<2;j++){let x=192+346*j;strip(j?'LOW PASS':'HIGH PASS',x,101,247);for(let i=0;i<3;i++)button(1+j*3+i,x-75+i*75,159,['25','50','100','9k','12k','15k'][j*3+i]+' Hz',65,'key',red)}
 extra(7,365,165,'In')
}else if([8,43,45,46,48,49,60,66,73,82].includes(id)){
 let nev=f==='1073',isa=f==='ISA',api=id===66,sel=id===60||id===8
 start(nev?336:525,sel?413:350,nev?'#495966':isa?'#303967':api?'#202329':'#717476',isa?yellow:api?'#6eb8ec':paper,chalk,false,true)
 badge(name,W/2,46,32,W-88);strip('FILTERS',W/2,92,W-81)
 if(nev){notes='Single blue high-pass selector from the lower 1073 cassette. The other EQ controls stay in their own module.';knob(1,168,194,57,'High Pass','bar','#185f98');extra(2,168,296)}
 else if(api){notes='The 2448 band-pass uses a single square pushbutton on a dark panel. Console links its availability to the 550 selector in 2448 mode.';button(1,262,197,'Band Pass',119,'key',yellow)}
 else{
 let cap=isa?yellow:f==='Black'?black:f==='Pink'?'#c07195':'#724a39'
 notes=isa?'The ISA cutoff pair keeps the yellow selector caps on the blue plate.':'The 4000 high- and low-pass pair is isolated from the EQ cassette. '+(sel?'The lower selector row handles model and processing quality.':'Cap color identifies the console revision.')
 group([[1,'High Pass'],[2,'Low Pass']],139,196,247,60,'rib',cap)
 if(sel){button(3,135,336,'Model',117,'pad',ivory);button(4,267,336,'Quality',120,'pad',ivory);extra(5,393,336,'Filters In');more=['Black','Pink']}
 if(id===82)extra(3,261,282,'In')
 }
}else{
 const map={
 '2448':['#202329','#6eb8ec','api',black,'The blue center and machined silver skirt follow the 2448 input module.'],
 '610':['#454d43',ivory,'bake',black,'Green-gray tube console panel with an oversized fluted level dial.'],
 '1073':['#485864',paper,'bar',red,'The prominent red gain selector comes from the top of the 1073 module.'],
 '8024':['#424e59',paper,'bar',red,'The 8024 desk supplies the red preamp cap and blue-gray metalwork.'],
 AR:['#583554',paper,'disc',black,'The purple A-Range input bay uses a black dial with a bright metal insert.'],
 Abbey:['#727670',ivory,'bar',red,'A red winged input trim on gray enamel follows the TG12345 input cassette.'],
 ISA:['#2e386d',yellow,'rib',yellow,'The yellow input cap and concentric switch marks follow the ISA input bay.'],
 Jensen:['#676d70',chalk,'rib',red,'The transformer has no front panel. Its host 4000 E input strip supplies the trim control and gray plate.']}
 if(!map[f])throw Error('Missing '+id)
 let [bg,ac,style,cap,d]=map[f],multi=par.length>1
 start(multi?548:346,376,bg,ac,chalk,false,true)
 if(id===70)name='4000 Jensen Input'
 notes=d+' '+(multi?'Color and processing selectors occupy a separate narrow bay.':'Only the modeled drive control is shown.')
 badge(name,W/2,49,28,W-76,ac,f==='610'||f==='Abbey'?serif:cond)
 strip('INPUT',W/2,96,W-82)
 knob(1,173,212,76,par[0][0].split(' (')[0],style,cap,Array.from({length:9},(_,i)=>fmt(par[0][2]+(par[0][3]-par[0][2])*i/8)))
 if(multi){rule(328,126,203);button(2,433,167,'Color',108,'toggle');button(3,433,275,par[2][0].includes('Quality')?'Quality':'Solver',144,'pad',yellow)}
}
finish()
if(item.left.length){
 let copy=document.createElement('canvas');copy.width=canvas.width;copy.height=canvas.height;copy.getContext('2d').drawImage(canvas,0,0)
 let h=H;H+=107;canvas.height=Math.round(H*res);c.drawImage(copy,0,0);c.scale(res,res);rect(0,h,W,107,'#24272a')
 let sp=W/(item.left.length+1)
 item.left.forEach((n,i)=>{let x=sp*(i+1);ink=chalk;if(par[n-1][5].length)button(n,x,h+45,par[n-1][0].replace('Input transformer','Transformer').replace('Transformer solver','Solver'),Math.min(129,sp*.95),'pad',ivory);else knob(n,x,h+43,20,par[n-1][0].split(' (')[0],'disc',black,null,sp*.95)})
 notes+=' The lower rail holds '+item.left.map(n=>par[n-1][0].split(' (')[0].toLowerCase()).join(', ')+'.'
 finish()
}
}

