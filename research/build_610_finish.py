"""Generate the small, reusable material samples for the 610 faceplate."""
from pathlib import Path
import math
import random
import sys
sys.path.insert(0,str(Path(__file__).parent/'libs'))
from PIL import Image, ImageDraw, ImageFont
rng=random.Random(610)
image=Image.new('RGBA',(1140,1990)); pen=ImageDraw.Draw(image)
for i in range(4):
    top=i*104
    points=[(13+rng.randrange(8),top+y) for y in range(11,94,3)]+[(x,top+93+rng.randrange(-2,2)) for x in range(20,420,5)]+[(422+rng.randrange(8),top+y) for y in range(93,9,-3)]+[(x,top+10+rng.randrange(-2,2)) for x in range(420,16,-6)]
    mask=Image.new('L',(440,104));ImageDraw.Draw(mask).polygon([(x,y-top) for x,y in points],fill=255)
    pen.polygon([(x+1,y+3) for x,y in points],fill=(51,50,31,255))
    for y in range(104):
        for x in range(440):
            if mask.getpixel((x,y)):
                n=int(rng.gauss(0,4)+2*math.sin(x*.08+y*.21))
                image.putpixel((x,top+y),(223+n-i,207+n-i*2,172+n-i*2,255))
for j in range(810):
    x=rng.randrange(108);y=rng.randrange(88)
    if min(x,y,107-x,87-y)<7 or rng.random()<.12:
        pen.line((x,420+y,min(107,x+rng.randrange(1,5)),420+y),fill=rng.choice([(62,42,21,65),(244,218,160,72),(107,76,48,80)]))
# Reuse the input VU's bezel and optical shading at the original resolution.
dest=Path(__file__).resolve().parents[1]/'Package/Scripts/Ehrin Stage Mixer/classic'
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tests/python-deps'))
from lupa.lua54 import LuaRuntime
panel=LuaRuntime().execute((dest/'layouts.lua').read_text())['610-input']
page,sx,sy,_,_=panel.base[1].values()
x,y,w,h=[4*v for v in panel.meters[1].values()]
face=Image.open(dest/f'610-input-hd{page}.png').convert('RGBA').crop((sx+x,sy+y,sx+x+w,sy+y+h))
for x in range(14,w-12):
    upper,lower=face.getpixel((x,34)),face.getpixel((x,107))
    for y in range(35,107):
        t=(y-34)/73
        face.putpixel((x,y),tuple(round(a+(b-a)*t) for a,b in zip(upper,lower)))
gr_face=face.copy()
ink=ImageDraw.Draw(face)
scaleFont=ImageFont.truetype('C:/Windows/Fonts/times.ttf',22)
unitFont=ImageFont.truetype('C:/Windows/Fonts/times.ttf',29)
for n in range(41):
    x=35+round(n*310/40)
    ink.ellipse((x-1,67,x+2,70),fill='#745435')
for i,value in enumerate(('-48','-36','-24','-12','0')):
    ink.text((35+i*77.5,50),value,font=scaleFont,anchor='mm',fill='#923d25' if i==4 else '#443018')
ink.text((w/2,91),'LUFS',font=unitFont,anchor='mm',fill='#443018')
image.paste(face,(0,600))
gr_ink=ImageDraw.Draw(gr_face)
for n in range(41):
    x=35+round(n*310/40)
    gr_ink.ellipse((x-1,67,x+2,70),fill='#745435')
for i,value in enumerate(('20','15','10','5','0')):
    gr_ink.text((35+i*77.5,50),value,font=scaleFont,anchor='mm',fill='#443018')
gr_ink.text((190,94),'GAIN REDUCTION',font=scaleFont,anchor='mm',fill='#443018')
image.paste(gr_face,(120,420))
# A shortened master plate built from the channel's original rim and enamel.
base=Image.new('RGBA',(panel.w*4,panel.h*4));offset=0
def crop(ref):
    i,x,y,w,h=ref.values()
    return Image.open(dest/f'610-input-hd{i}.png').convert('RGBA').crop((x,y,x+w,y+h))
for ref in panel.base.values():
    part=crop(ref);base.paste(part,(0,offset));offset+=part.height
plate=Image.new('RGBA',(440,244*4))
plate.paste(base.crop((0,58*4,440,76*4)),(0,0))
plate.paste(base.crop((0,497*4,440,513*4)),(0,plate.height-64))
for y in range(72,plate.height-64):
    sy=294*4+(y%20)
    plate.paste(base.crop((0,sy,440,sy+1)),(0,y))
image.paste(plate,(0,768))
# Preserve both channel key states and their original bevels for the master.
solo=next(c for c in panel.controls.values() if c.name=='Solo')
for title,state,position in [('MONO',1,(0,1750)),('MONO',17,(108,1750)),('RESET',1,(440,1750))]:
    key=crop(solo.frames[state])
    key.paste(key.crop((9,12,10,72)).resize((90,60)),(9,12))
    ImageDraw.Draw(key).text((54,44),title,font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',26 if title=='RESET' else 29),anchor='mm',fill='#26251e')
    image.paste(key,position)
# Transparent pen strokes let the actual tape grain show through both states.
outline=[(8,63),(7,45),(8,28),(7,13),(19,11),(33,12),(41,21),
         (61,20),(84,21),(88,22),(86,39),(87,61),(68,63),(42,62),(20,64),(8,63)]
scribble=[(12,37),(22,20),(13,54),(32,18),(19,58),(39,25),
          (27,58),(49,26),(36,57),(58,25),(46,59),(67,26),
          (55,58),(77,26),(64,58),(82,33),(74,57),(82,47)]
for state in range(2):
    icon=Image.new('RGBA',(96,76))
    ink=ImageDraw.Draw(icon)
    if state:
        ink.line(scribble,fill=(48,43,34,218),width=4,joint='curve')
    ink.line(outline,fill=(43,38,31,245),width=5,joint='curve')
    ink.line([(9,65),(22,65),(30,64)],fill=(49,42,33,165),width=2)
    image.paste(icon,(state*96,1850))
# Closing mark for a nested folder on the top-level folder's continuous tape.
pen.line([(205,1857),(218,1858),(231,1856),(232,1874),(230,1894),
          (232,1914),(220,1915),(204,1917)],fill=(43,38,31,245),width=5,joint='curve')
# Transfer the two channel legends verbatim and print the other meter legends
# at the same artwork resolution, using the strip's bold Arial and ivory ink.
for row,(title,srcY) in enumerate([('LEVEL',306),('PAN',402)]):
    legend=base.crop((34*4,srcY*4,74*4,(srcY+11)*4))
    image.paste(legend,(240,1750+row*44))
legendFont=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',36)
def printed_meter_title(title):
    # Form a slightly softened ink edge at higher resolution. Keep the enamel
    # visible through small variations in coverage inside the lettering.
    scale=4
    mask=Image.new('L',(260*scale,44*scale))
    draw=ImageDraw.Draw(mask)
    font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',31*scale)
    tracking=1.25*scale
    widths=[font.getlength(c) for c in title]
    x=(mask.width-sum(widths)-tracking*(len(title)-1))/2
    for c,width in zip(title,widths):
        draw.text((x,22*scale),c,font=font,anchor='lm',fill=255,
                  stroke_width=2,stroke_fill=255)
        x+=width+tracking
    mask=mask.resize((260,44),Image.Resampling.LANCZOS)
    grain=random.Random(title)
    alpha=[round(a*(grain.uniform(.64,.80) if grain.random()<.08 else grain.uniform(.88,.98)))
           for a in mask.getdata()]
    mask.putdata(alpha)
    lettering=Image.new('RGBA',mask.size,(231,225,203))
    lettering.putalpha(mask)
    return lettering

for row,title in enumerate(('MOMENTARY','SHORT-TERM','INTEGRATED','TRUE PEAK')):
    image.paste(printed_meter_title(title),(440,44*row))
# Stack the two movement faces in a taller bridge, reclaiming the height by
# placing the gain legend beside the knob. The compressor below stays put.
bus=LuaRuntime().execute((dest/'layouts.lua').read_text())['610-bus']
pg,x,y,bw,bh=bus.base[1].values()
art=Image.open(dest/f'610-bus-hd{pg}.png').convert('RGBA').crop((x,y,x+bw,y+bh))
bridge=Image.new('RGBA',(440,564))
back=art.crop((0,0,440,232))
back.paste(back.crop((8,0,12,232)).resize((380,232)),(28,0))
bridge.paste(back.resize((440,340),Image.Resampling.LANCZOS),(0,0))
for yy,src in [(12,art.crop((28,32,408,192))),(172,gr_face)]:
    bridge.paste(src.resize((342,144),Image.Resampling.LANCZOS),(48,yy))
bridge.paste(art.crop((0,232,440,304)),(0,340))
for yy in range(412,564,12):
    bridge.paste(art.crop((0,548,440,548+min(12,564-yy))),(0,yy))
# Match the 3/4-scale dynamic gain sprite and its baked shadow exactly.
bridge.paste(art.crop((128,340,312,528)).resize((138,141),Image.Resampling.LANCZOS),(72,414))
bridge.paste(art.crop((160,304,272,344)),(240,432))
image.paste(bridge,(700,0))
image.save(Path(__file__).resolve().parents[1]/'Package/Scripts/Ehrin Stage Mixer/classic/610-finish.png')
