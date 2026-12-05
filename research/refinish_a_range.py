"""Build the A-Range Plugins illuminated state from its original button cap."""
from pathlib import Path
import sys
root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root/'tests/python-deps'),str(root/'research/libs')]
from lupa.lua54 import LuaRuntime
from PIL import Image
art=root/'Package/Scripts/Ehrin Stage Mixer/classic'
layouts=LuaRuntime().execute((art/'layouts.lua').read_text(encoding='utf-8'))
# Give the baked panel and control tiles the same plum surface as runtime fills.
# Keep light printing, hardware, meter faces, and neutral shadows intact.
import numpy as np
for path in art.glob('A-Range-*-hd*.png'):
 image=Image.open(path).convert('RGBA');pixels=np.array(image)
 rgb=pixels[:,:,:3].astype(np.int16);r,g,b=rgb[:,:,0],rgb[:,:,1],rgb[:,:,2]
 panel=(r>=40)&(r<=120)&(r-g>=5)&(b-g>=4)&(np.abs(r-b)<=18)&(pixels[:,:,3]>0)
 pixels[panel,:3]=(81,69,78)
 Image.fromarray(pixels).save(path)

for stem in ('A-Range-input','A-Range-bus'):
 c=next(c for c in layouts[stem].controls.values() if c.name=='Plugins')
 page,x,y,w,h=c.frames[1].values()
 source=Image.open(art/f'{stem}-hd{page}.png').convert('RGBA').crop((x,y,x+w,y+h))
 pixels=source.load()
 for yy in range(h):
  for xx in range(w):
   r,g,b,a=pixels[xx,yy]
   # Preserve the dark plug symbol, socket, and bevel; illuminate the cap.
   if min(r,g,b)>95:
    pixels[xx,yy]=tuple(min(255,round(v*((r+g+b)/3)/215)) for v in (225,174,104))+(a,)
 page,x,y,w,h=c.frames[17].values()
 target=art/f'{stem}-hd{page}.png';atlas=Image.open(target).convert('RGBA')
 atlas.paste(source,(x,y));atlas.save(target)
 print(target)

# Complete rectangular button faces; the original footer sprites cut off the
# bottom bevel. Draw the polarity mark separately with a lighter stroke.
from PIL import ImageDraw,ImageFont
for stem in ('A-Range-input','A-Range-bus'):
 pages={}
 for c in layouts[stem].controls.values():
  if c.name not in ('Solo','Mute','REC','Polarity'):continue
  for state in (1,17):
   page,x,y,w,h=c.frames[state].values()
   if page not in pages:pages[page]=Image.open(art/f'{stem}-hd{page}.png').convert('RGBA')
   button=Image.new('RGBA',(w,h));d=ImageDraw.Draw(button)
   active=state==17
   base=(225,174,104) if active else ((82,77,73) if c.name=='Mute' else (222,215,190))
   if c.name=='REC' and active:base=(220,116,97)
   d.rounded_rectangle((2,2,w-3,h-3),radius=6,fill='#252124')
   for yy in range(7,h-7):
    f=(yy-7)/max(1,h-15)
    rgb=tuple(min(255,round(v*(1.08-.16*f))) for v in base)
    d.line((7,yy,w-8,yy),fill=rgb)
   d.rounded_rectangle((6,6,w-7,h-7),radius=3,outline='#bcb4a1',width=2)
   d.line((8,h-6,w-9,h-6),fill='#514b44',width=2)
   ink='#eee7d1' if c.name=='Mute' and not active else '#292620'
   if c.name=='Polarity':
    cx,cy=w/2,h/2;r=min(w,h)*.23
    d.ellipse((cx-r,cy-r,cx+r,cy+r),outline=ink,width=3)
    d.line((cx-r*1.15,cy+r*1.22,cx+r*1.15,cy-r*1.22),fill=ink,width=3)
   else:
    label={'Solo':'Solo','Mute':'Cut','REC':'REC'}[c.name]
    d.text((w/2,h/2),label,font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',int(h*.30)),anchor='mm',fill=ink)
   pages[page].paste(button,(x,y))
 for page,image in pages.items():image.save(art/f'{stem}-hd{page}.png')

# Remove the baked panel from Pan sprites so the same hardware can sit on
# the channel, bus, and master surfaces without a rectangular matte.
for stem in ('A-Range-input','A-Range-bus'):
 c=next(c for c in layouts[stem].controls.values() if c.name=='Pan')
 pages={};seen=set()
 for ref in c.frames.values():
  page,x,y,w,h=ref.values()
  if (page,x,y) in seen:continue
  seen.add((page,x,y))
  if page not in pages:pages[page]=Image.open(art/f'{stem}-hd{page}.png').convert('RGBA')
  sprite=pages[page].crop((x,y,x+w,y+h));pixels=np.array(sprite)
  rgb=pixels[:,:,:3].astype(np.float32)
  back=(rgb[:,0,:]+rgb[:,-1,:])/2
  distance=np.max(np.abs(rgb-back[:,None,:]),axis=2)
  alpha=np.clip((distance-3)/12,0,1)*255
  pixels[:,:,3]=np.minimum(pixels[:,:,3],alpha.astype(np.uint8))
  pages[page].paste(Image.fromarray(pixels),(x,y))
 for page,image in pages.items():image.save(art/f'{stem}-hd{page}.png')

# Silver EQ slider caps, and clean frequency knob rotors for the marked sweep.
for stem in ('A-Range-input','A-Range-bus'):
 pages={};seen=set()
 for c in layouts[stem].controls.values():
  freq=c.name.endswith(' frequency')
  slider=c.name in ('High gain','High mid gain','Low mid gain','Low gain')
  if not (freq or slider):continue
  refs=[c.frames[9]] if freq else list(c.frames.values())
  for ref in refs:
   page,x,y,w,h=ref.values()
   if (page,x,y) in seen:continue
   seen.add((page,x,y))
   if page not in pages:pages[page]=Image.open(art/f'{stem}-hd{page}.png').convert('RGBA')
   pixels=np.array(pages[page].crop((x,y,x+w,y+h)))
   rgb=pixels[:,:,:3].astype(float)
   if freq:
    # Reuse the actual Pan hardware rather than approximating its silhouette.
    pan=next(control for control in layouts[stem].controls.values() if control.name=='Pan')
    pp,px,py,pw,ph=pan.frames[9].values()
    rotor=Image.open(art/f'{stem}-hd{pp}.png').convert('RGBA').crop((px,py,px+pw,py+ph))
    rgba=np.array(rotor);colors=rgba[:,:,:3].astype(int)
    matte=(colors.max(axis=2)-colors.min(axis=2)<15)&(colors[:,:,0]>110)
    rgba[:,:,3]=np.where(matte|(rgba[:,:,3]<180),0,rgba[:,:,3])
    rotor=Image.fromarray(rgba)
    # Pan's center index points up; the EQ atlas reference points 45 degrees right.
    rotor=rotor.rotate(-45,Image.Resampling.BICUBIC,expand=False)
    pixels=np.array(rotor.resize((w,h),Image.Resampling.LANCZOS))
   else:
    mask=(rgb[:,:,0]>100)&(rgb[:,:,1]>90)&(rgb[:,:,2]<rgb[:,:,0]-5)
    gray=np.clip(rgb.mean(axis=2)*1.04,0,255).astype(np.uint8)
    for channel in range(3):pixels[:,:,channel]=np.where(mask,gray,pixels[:,:,channel])
   pages[page].paste(Image.fromarray(pixels),(x,y))
 for page,img in pages.items():img.save(art/f'{stem}-hd{page}.png')
