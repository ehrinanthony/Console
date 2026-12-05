"""Make ISA LUFS artwork using the native ISA VU bezel and face shading."""
from pathlib import Path
import sys
root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root/'tests/python-deps'),str(root/'research/libs')]
from PIL import Image,ImageDraw,ImageFont
from lupa.lua54 import LuaRuntime
art=root/'Package/Scripts/Ehrin Stage Mixer/classic'
l=LuaRuntime().execute((art/'layouts.lua').read_text(encoding='utf-8'))['ISA-input']
p,sx,sy,_,_=l.base[1].values();a,b,w,h=[int(v*4) for v in l.meters[1].values()]
im=Image.open(art/f'ISA-input-hd{p}.png').convert('RGBA').crop((sx+a,sy+b,sx+a+w,sy+b+h))
for yy in range(12,150):
 shade=im.getpixel((15,yy))
 for xx in range(12,w-12):im.putpixel((xx,yy),shade)
d=ImageDraw.Draw(im)
def arc(t):return (43+299*t,88-158*t+146*t*t)
d.line([arc(i/100) for i in range(101)],fill='#665239',width=4)
d.line([arc(i/100) for i in range(76,101)],fill='#b04431',width=7)
for i,label in enumerate(('-48','-36','-24','-12','0')):
 x,y=arc(i/4);d.text((x,y-18),label,font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',24),anchor='mm',fill='#292724')
d.text((w/2,115),'LUFS',font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',26),anchor='mm',fill='#292724')
# Preserve Solo's bevel and face shading for master action buttons.
atlas=Image.new('RGBA',(396,244));atlas.paste(im,(0,0))
solo=next(c for c in l.controls.values() if c.name=='Solo')
for column,(title,state) in enumerate((('Mono',1),('Mono',17),('Reset',1))):
 page,bx,by,bw,bh=solo.frames[state].values()
 button=Image.open(art/f'ISA-input-hd{page}.png').convert('RGBA').crop((bx,by,bx+bw,by+bh))
 for row in range(15,bh-12):
  shade=button.getpixel((10,row))
  for col in range(8,bw-8):button.putpixel((col,row),shade)
 pen=ImageDraw.Draw(button)
 pen.text((bw/2,bh/2),title,font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',28),anchor='mm',fill='#1c2635')
 atlas.paste(button,(column*132,164))
atlas.save(art/'ISA-meters.png')
