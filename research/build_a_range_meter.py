"""Build a LUFS scale inside the A-Range VU meter's original bezel."""
from pathlib import Path
import sys,math
root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root/'tests/python-deps'),str(root/'research/libs')]
from PIL import Image,ImageDraw,ImageFont
from lupa.lua54 import LuaRuntime
art=root/'Package/Scripts/Ehrin Stage Mixer/classic'
l=LuaRuntime().execute((art/'layouts.lua').read_text(encoding='utf-8'))['A-Range-input']
page,sx,sy,_,_=l.base[1].values();a,b,w,h=[int(n*4) for n in l.meters[1].values()]
im=Image.open(art/f'A-Range-input-hd{page}.png').convert('RGBA').crop((sx+a,sy+b,sx+a+w,sy+b+h))
# Reuse the VU's bezel and per-row cream shading, with matching bold print.
for yy in range(12,h-15):
 shade=im.getpixel((15,yy))
 for xx in range(12,w-12):im.putpixel((xx,yy),shade)
atlas=Image.new('RGBA',(w,h*2+88))
def arc(t):return (43+295*t,88-158*t+146*t*t)
for row,(title,labels) in enumerate([('LUFS',['-48','-36','-24','-12','0']),('GAIN REDUCTION',['20','15','10','5','0'])]):
 face=im.copy();d=ImageDraw.Draw(face)
 d.line([arc(j/100) for j in range(101)],fill='#61503a',width=4)
 d.line([arc(j/100) for j in range(76,101)],fill='#ad4433',width=7)
 for t,label in zip((0,.25,.5,.75,1),labels):
  x,y=arc(t)
  d.text((x,y-18),label,font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',24),anchor='mm',fill='#34312a')
 d.text((w/2,115),title,font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',24),anchor='mm',fill='#34312a')
 atlas.paste(face,(0,row*h))
# Mono uses precisely the same face dimensions and typography as Solo.
for active in (0,1):
 button=Image.new('RGBA',(120,88));d=ImageDraw.Draw(button)
 base=(225,174,104) if active else (222,215,190)
 d.rounded_rectangle((2,2,117,85),radius=6,fill='#252124')
 for yy in range(7,81):
  f=(yy-7)/73
  d.line((7,yy,112,yy),fill=tuple(min(255,round(v*(1.08-.16*f))) for v in base))
 d.rounded_rectangle((6,6,113,81),radius=3,outline='#bcb4a1',width=2)
 d.line((8,82,111,82),fill='#514b44',width=2)
 d.text((60,44),'Mono',font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',26),anchor='mm',fill='#292620')
 atlas.paste(button,(active*120,328))
atlas.save(art/'A-Range-meters.png')
