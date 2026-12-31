"""Rebuild panel textures and layout metadata from the drawing source (Playwright + Chrome)."""
import base64,json,re
from pathlib import Path
from playwright.sync_api import sync_playwright
here=Path(__file__).parent
fx=here.parents[1]/'Package/Effects/Ehrin'
items=json.loads((here/'items.json').read_text())
previous=here/'layout.json'
saved=json.loads(previous.read_text()) if previous.exists() else {}
import sys
sys.path.insert(0,str(here.parent))
import eq_expansion
only_new='--eq-expansion' in sys.argv
layouts=saved.copy() if only_new else {}
with sync_playwright() as pw:
 browser=pw.chromium.launch(channel='chrome')
 page=browser.new_page()
 page.add_script_tag(content=(here/'art.js').read_text(encoding='utf8'))
 for item in items:
    path=fx/item['file']
    new=item['title'] in eq_expansion.models and item['file'].startswith('custom_eq_')
    if only_new and not new:continue
    src=eq_expansion.source(item['title']) if new else path.read_text(encoding='utf8')
    params=[];indices=[]
    for n,v,s,label in re.findall(r'^slider(\d+):([^<]+)<([^>]+)>(.*)$',src,re.M):
        if label.startswith('-') and int(n) not in saved.get(path.stem,{}).get('indices',[]):continue
        spec,_,opts=s.partition('{')
        params.append([label.lstrip('-'),float(v),*map(float,spec.rstrip(',').split(',')[:3]),opts.rstrip('}').split(',') if opts else []])
        indices.append(int(n))
    item['params']=params
    result=page.evaluate("""item=>{
      let plates=[],tiles=[],w=0,height=0
      for(let modelB of (item.file==='custom_eq_550.jsfx'?[false,true]:[false])){
        let c=document.createElement('canvas');item.modelB=modelB;render(item,c,1)
        let panel=item.panel
        panel.w=c.width;panel.h=c.height;panel.top=height
        tiles.push([c,0,height]);height+=c.height+4;w=Math.max(w,c.width)
        plates.push(panel)
      }
      let x=0,y=height,h=0
      w=Math.max(w,512)
      for(let plate of plates)for(let p of plate.parts){
        if(!p.tiles)continue
        let t=p.tiles[0],width=(t.width+4)*p.tiles.length
        if(x+width>w){x=0;y+=h;h=0}
        w=Math.max(w,width);Object.assign(p,{sx:x+2,sy:y+2,sw:t.width,sh:t.height,count:p.tiles.length})
        for(let tile of p.tiles){tiles.push([tile,x+2,y+2]);x+=t.width+4}
        h=Math.max(h,t.height+4);delete p.tiles
      }
      let a=document.createElement('canvas');a.width=w;a.height=y+h
      for(let [tile,x,y] of tiles)a.getContext('2d').drawImage(tile,x,y)
      return {plates,png:a.toDataURL().split(',')[1]}
    }""",item)
    for i,plate in enumerate(result['plates']):
        expected=set(range(1,len(params)+1))
        if len(result['plates'])==2:expected-=set(range(2,11) if i else range(11,21))
        got={p['n'] for p in plate['parts']}
        assert expected==got,(path,expected-got,got-expected)
        for p in plate['parts']:p['n']=indices[p['n']-1]
    layouts[path.stem]=dict(indices=indices,plates=result['plates'])
    path.with_suffix('.png').write_bytes(base64.b64decode(result['png']))
 browser.close()
(here/'layout.json').write_text(json.dumps(layouts,indent=1)+'\n')
print('Baked',len(layouts),'panels')
