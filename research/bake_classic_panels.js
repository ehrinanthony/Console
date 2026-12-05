// Executed inside each approved preview by build_classic_panels.ps1.
function bake(mode, bus, four) {
 const bank=document.querySelector('.bank');
 if(four) bank.querySelectorAll('[data-model="1"]').forEach(b=>b.click());
 const template=bus?bank.lastElementChild:bank.firstElementChild;
 const H=template.offsetHeight,W=template.offsetWidth;
 document.head.insertAdjacentHTML('beforeend','<style>html,body,main,.bank,.desk,.frame{margin:0!important;padding:0!important;border:0!important;max-width:none!important;overflow:visible!important}.bank{gap:0!important}.meter i,.vu i,.vu svg i,.meter:after{visibility:hidden!important}.vu path:last-child,.vu i{visibility:hidden!important}h1,footer,.hint,.rail{display:none}output,.dial small,.gain small,.comp-control small,.band .read{color:transparent!important}.band .read::first-line{color:transparent!important} .variable{display:none!important}.empty-throw .throw .handle,.empty-throw .throw input::-webkit-slider-thumb{opacity:0!important}</style>');
 // Cast the shadow from the stationary housing so the lighting stays above left.
 document.head.insertAdjacentHTML('beforeend', `<style>
 .dial .collar,.dial .rotor,.body-knob,.comp-control [role=slider],.pair {
   filter:drop-shadow(0 .65px .45px #08090bce) drop-shadow(1.2px 2px 1.25px #06070999)
 }
 .throw .handle,.throw input::-webkit-slider-thumb,.gain input::-webkit-slider-thumb {
   filter:drop-shadow(0 .7px .45px #0a0a0bd9) drop-shadow(1.3px 2.4px 1.3px #080809a8)
 }
 </style>`);
 const layout={w:W,h:H,controls:[],meters:[]};
 const copies=[];
 for(let frame=0;frame<=17;frame++){
  const ch=template.cloneNode(true);ch.style.height=H+'px';copies.push(ch);
 }
 bank.replaceChildren(...copies);
 for(const [frame,ch] of copies.entries()){
  if(frame===17)ch.classList.add('empty-throw');
  const origin=ch.getBoundingClientRect();
  function box(el,pad=0){
   if(!el)return null;const r=el.getBoundingClientRect();
   return [Math.floor(r.x-origin.x-pad),Math.floor(r.y-origin.y-pad),Math.ceil(r.width+2*pad),Math.ceil(r.height+2*pad)];
  }
  for(const el of ch.querySelectorAll('input[type=range],[role=slider]')){
   if(!el.getBoundingClientRect().height||el.closest('.variable'))continue;
   const api=el.hasAttribute('role'), q=frame/16;
   if(api){el.dataset.index=Math.round(q*el.getAttribute('aria-valuemax'));paint(el)}
   else{el.value=+el.min+q*(el.max-el.min);paint(el)}
   const parent=el.parentElement;
   const art=api?el:parent.querySelector('.collar,.rotor')||el;
   const read=api?(el.closest('.comp-control')?.querySelector('small')||el.closest('.band')?.querySelector('.read')):parent.querySelector('small');
   const name=el.getAttribute('aria-label');
   const vertical=el.matches('.throw')||parent.matches('.throw');
   const horizontal=parent.matches('.gain');
   let region=box(art,api&&el.matches('.outer,.inner')?2:0);
   if(vertical){region=box(api?el:parent)}
   if(horizontal){region[1]-=6;region[3]+=12}
   
   if(!frame){
    let thumb=null;
    if(vertical){
     if(api)thumb=box(el.querySelector('.handle'));
     else{
      const r=box(el),width=mode==='A-Range'?24:22,height=mode==='A-Range'?45:29;
      thumb=[Math.round(r[0]+(r[2]-width)/2),r[1]+r[3]-height,width,height];
     }
    }
    const paintBox = [...region];
    if(!vertical){paintBox[0]-=2;paintBox[1]-=2;paintBox[2]+=6;paintBox[3]+=7}
    let valueBox=box(read);
    if(!valueBox){
     const [x,y,w,h]=region;
     if(vertical)valueBox=[2,y+h-12,26,10];
     else if(bus && (name==='Pan'||name==='Level'))valueBox=[x-2,y+h-1,w+4,9];
     else valueBox=[Math.min(W-29,x+w+2),y+h-10,27,10];
    }
    layout.controls.push({name,kind:vertical?'fader':horizontal?'horizontal':'dial',box:region,art:paintBox,read:valueBox,chip:!read,thumb});
   }
  }
  for (const b of ch.querySelectorAll('button')){
   const name=b.dataset.action||b.dataset.selector||(b.dataset.model==='1'?'B':'A');
   if(b.dataset.selector){
    const options=b.dataset.choices.split('|'),i=Math.round(frame/16*(options.length-1));
    b.querySelector('.mode-value').textContent=options[i];b.querySelectorAll('em').forEach((e,n)=>e.classList.toggle('lit',i===n));
   } else if(b.hasAttribute('aria-pressed')) b.setAttribute('aria-pressed',String(frame>=8));
   if(!frame)layout.controls.push({name,kind:'button',box:box(b)});
  }
  ch.querySelector('output').textContent='\u00a0';
  if(!frame){
   layout.name=box(ch.querySelector('output'));layout.meters=Array.from(ch.querySelectorAll('.meter,.vu'),el=>box(el)).filter(r=>r[2]>0);
  }
 }
 document.title='LAYOUT'+JSON.stringify(layout)+'ENDLAYOUT';
}
