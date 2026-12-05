"""Build transparent rotating hardware and alternate scales from the channel VU."""
from pathlib import Path
import math
import sys

root = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(root/'tests/python-deps'), str(root/'research/libs')]
from lupa.lua54 import LuaRuntime
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

dest = root/'Package/Scripts/Ehrin Stage Mixer/classic'
atlas = Image.new('RGBA', (1024, 890))
tile = 160
size = 480
center = size/2
radius = size*.35

# The approved photographic rotors are standalone assets in classic/.
back = Image.new('RGBA',(size,size))
mask = Image.new('L',back.size)
ImageDraw.Draw(mask).ellipse((center-radius*.94+5,center-radius*.94+13,
                              center+radius*.94+5,center+radius*.94+13),fill=190)
back.putalpha(mask.filter(ImageFilter.GaussianBlur(9)))
draw = ImageDraw.Draw(back)
for i in range(9):
    a = (i/8-.5)*math.pi*1.5
    def point(r): return center+r*math.sin(a),center-r*math.cos(a)
    draw.line([point(radius*1.23),point(radius*1.34)],fill=(98,166,190,255),width=4)
atlas.paste(back.resize((tile,tile),Image.Resampling.LANCZOS),(5*tile,0))

layout = LuaRuntime().execute((dest/'layouts.lua').read_text())['API-input']
page,sx,sy,_,_ = layout.base[1].values()
a,b,w,h = [4*v for v in layout.meters[1].values()]
face = Image.open(dest/f'API-input-hd{page}.png').convert('RGBA').crop((sx+a,sy+b,sx+a+w,sy+b+h))
# Curved printed scale. The runtime needle uses the same pivot and arc.
for x in range(12,352):
    upper,lower=face.getpixel((x,30)),face.getpixel((x,126))
    for y in range(26,130):
        f=(y-26)/104
        face.putpixel((x,y),tuple(round(v+(q-v)*f) for v,q in zip(upper,lower)))
for i,title in enumerate(('GAIN REDUCTION','MOMENTARY','SHORT-TERM','VU')):
    im=face.copy();d=ImageDraw.Draw(im)
    values=('20','15','10','5','0') if i==0 else ('-48','-36','-24','-12','0')
    points=[]
    for j in range(101):
        angle=math.radians(-62+124*j/100)
        points.append((182+155*math.sin(angle),128-75*math.cos(angle)))
    d.line(points,fill='#49341e',width=2)
    for n,value in enumerate(values):
        angle=math.radians(-62+124*n/4)
        px,py=182+155*math.sin(angle),128-75*math.cos(angle)
        d.line((px,py,px+5*math.sin(angle),py-6*math.cos(angle)),fill='#49341e',width=2)
        d.text((px+10*math.sin(angle),py-17),value,font=ImageFont.truetype('C:/Windows/Fonts/times.ttf',22),fill='#49341e',anchor='mm')
    d.text((182,114),title,font=ImageFont.truetype('C:/Windows/Fonts/times.ttf',19),fill='#49341e',anchor='mm')
    atlas.paste(im,((i%2)*w,160+(i//2)*h) if i<3 else (0,0))
# A single unlit moulding in two mechanical positions. The seated cap reveals
# the lip of the socket and hides the front wall and the raised cap's shadow.
for pressed in (False,True):
    key=Image.new('RGBA',(256,160))
    draw=ImageDraw.Draw(key)
    # A narrow cutout in the sheet metal, with only the cap standing proud.
    draw.rounded_rectangle((16,13,240,143),radius=11,fill='#121318')
    top=23 if pressed else 10
    bottom=136 if pressed else 129
    if not pressed:
        draw.rounded_rectangle((18,top+4,237,bottom+9),radius=10,fill='#79756b')
    mask=Image.new('L',key.size)
    ImageDraw.Draw(mask).rounded_rectangle((18,top,237,bottom),radius=12,fill=255)
    face=Image.new('RGBA',key.size)
    shade=ImageDraw.Draw(face)
    for y in range(top,bottom+1):
        u=(y-top)/(bottom-top)
        value=int((165 if pressed else 217)-18*u)
        if pressed and y<top+10: value-=int(25*(1-(y-top)/10))
        shade.line((18,y,237,y),fill=(value,value-4,value-13))
    key.paste(face,(0,0),mask)
    draw.rounded_rectangle((18,top,237,bottom),radius=12,
                           outline='#888276' if pressed else '#e8e2d3',width=3)
    atlas.paste(key.resize((128,80),Image.Resampling.LANCZOS),(364+128*pressed,312))

# Print the same Console utility symbols in light ink directly on dark metal.
script=(dest.parent/'Ehrin Stage Mixer.lua').read_text(encoding='utf-8-sig')
icons=LuaRuntime().execute('return '+script.split('local utilityIcons=',1)[1].split('local markAtlas=',1)[0])
for i,name in enumerate(('Polarity','Plugins','Sends','Routing')):
    symbol=Image.new('L',(128,128))
    if name=='Sends':
        source=Image.open(dest.parent/'monitor-sends.png').convert('RGBA')
        alpha=source.crop((64,32*40,119,32*40+40)).getchannel('A')
        symbol.paste(alpha.resize((128,93),Image.Resampling.LANCZOS),(0,17))
    else:
        pen=ImageDraw.Draw(symbol)
        for path in icons[name].paths.values():
            coords=[8*v for v in path.values()]
            pen.line(coords,fill=255,width=12,joint='curve')
            for xx,yy in zip(coords[::2],coords[1::2]):
                pen.ellipse((xx-6,yy-6,xx+6,yy+6),fill=255)
        if icons[name].rings:
            for ring in icons[name].rings.values():
                xx,yy,rr=[8*v for v in ring.values()]
                pen.ellipse((xx-rr-5,yy-rr-5,xx+rr+5,yy+rr+5),outline=255,width=10)
    ink=Image.new('RGBA',(64,64),(226,226,213))
    ink.putalpha(symbol.resize((64,64),Image.Resampling.LANCZOS))
    atlas.paste(ink,(364+i*64,400))
# Compressor face printing uses one continuous surface under all four caps.
bank=Image.new('RGBA',(432,224),(38,41,51,255))
ink=ImageDraw.Draw(bank)
legend_font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',24)
state_font=ImageFont.truetype('C:/Windows/Fonts/arialn.ttf',26)
lamps=[(231,73,56),(255,194,60),(79,215,109)]
for col,(title,states) in enumerate([('KNEE',['HARD','MED','SOFT']),
                                      ('THRUST',['LOUD','MED','NORM']),
                                      ('TYPE',['NEW','OLD']),('IN',[])]):
    left=108*col
    ink.text((left+54,192),title,font=legend_font,anchor='mm',fill='#ebebde')
    for row,label in enumerate(states):
        cy=22+32*row
        ink.text((left+29,cy),label,font=state_font,anchor='lm',fill='#ebebde')
    for row in range(max(1,len(states))):
        cx,cy=(left+18,22+32*row) if states else (left+54,86)
        ink.ellipse((cx-8,cy-8,cx+8,cy+8),fill='#131419')
        color=(lamps[row] if col<2 else lamps[1 if row==0 and col==2 else 2])
        ink.ellipse((cx-6,cy-6,cx+6,cy+6),fill=tuple(int(v*.31) for v in color))
atlas.paste(bank,(0,512))
for gold in range(2):
    for down in range(2):
        cap=Image.new('RGBA',(96,96))
        draw=ImageDraw.Draw(cap)
        draw.rounded_rectangle((10,10,86,87),radius=8,fill='#131418')
        top=15 if down else 9
        draw.rounded_rectangle((13,top,83,84),radius=6,fill='#5c5748' if gold else '#676864')
        mask=Image.new('L',cap.size)
        ImageDraw.Draw(mask).rounded_rectangle((14,top,82,80 if down else 76),radius=5,fill=255)
        surf=Image.new('RGBA',cap.size)
        face_draw=ImageDraw.Draw(surf)
        for y in range(9,83):
            v=(y-9)/74
            base=(196,155,56) if gold else (204,204,197)
            face_draw.line((10,y,84,y),fill=tuple(int(c*(1-.10*v-(.22 if down else 0))) for c in base))
        cap.paste(surf,(0,0),mask)
        atlas.paste(cap,(448+96*(gold*2+down),512))
for idx,color in enumerate(lamps):
    lamp=Image.new('RGBA',(32,32));draw=ImageDraw.Draw(lamp)
    for rad in range(13,0,-1):
        t=1-rad/13
        rgb=tuple(round(c*(.56+.44*t)+ (255-c)*t**3) for c in color)
        draw.ellipse((16-rad,16-rad,16+rad,16+rad),fill=rgb)
    draw.ellipse((10,8,14,11),fill=tuple((v+255)//2 for v in color))
    atlas.paste(lamp,(448+idx*32,624))
# Translucent square solo/mute lenses and the small round record lens.
for kind,(legend,off,on) in enumerate([
    ('Solo',(221,218,203),(255,202,59)),('Mute',(221,218,203),(255,103,92)),
    ('',(105,32,35),(255,66,62)),('Mono',(221,218,203),(255,202,59))]):
    for active in (0,1):
        art=Image.new('RGBA',(128,128))
        pen=ImageDraw.Draw(art)
        color=on if active else off
        if kind==2:
            pen.ellipse((12,12,116,116),fill='#13151a')
            for rad in range(43,0,-1):
                light=.74+.34*(1-rad/43)
                pen.ellipse((64-rad,64-rad,64+rad,64+rad),fill=tuple(min(255,round(v*light)) for v in color))
            pen.ellipse((44,36,58,43),fill=(255,174,164))
        else:
            pen.rectangle((5,5,122,123),fill='#151315')
            mask=Image.new('L',art.size)
            ImageDraw.Draw(mask).rectangle((11,10+3*active,116,114),fill=255)
            face=Image.new('RGBA',art.size);px=face.load()
            for yy in range(128):
                for xx in range(128):
                    soft=max(0,1-math.hypot((xx-62)/78,(yy-57)/85))
                    light=.89+.12*soft
                    px[xx,yy]=tuple(min(255,round(v*light+(255-v)*soft*(.36 if active else .12))) for v in color)+(255,)
            art.paste(face,(0,0),mask)
            # Hard clear lens: a polished perimeter, cut bevels, and a narrow reflection.
            t=11+3*active
            pen.rectangle((11,t,116,114),outline='#504640',width=2)
            bright=tuple(round(v*.53) for v in color)
            pen.line([(13,111),(13,t+2),(114,t+2)],fill=bright,width=3)
            pen.line([(115,t+3),(115,112),(14,112)],fill=tuple(int(v*.59) for v in color),width=4)
            pen.line((19,t+8,111,t+8),fill=tuple(round(v*.70) for v in color),width=2)
            pen.text((64,63+3*active),legend,font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',29),anchor='mm',fill='#2e2220')
        atlas.paste(art,(128*(kind*2+active),752))
# Brushed aluminum fader shoe with a dark upper edge and paired grip grooves.
shoe=Image.new('RGBA',(72,140))
pen=ImageDraw.Draw(shoe)
pen.rectangle((10,9,68,137),fill=(12,13,17,155))
pen.rectangle((4,2,64,131),fill='#25262a')
stops=[(0,65),(.12,84),(.23,129),(.35,172),(.48,204),(.52,224),(.55,157),(.68,146),(.83,114),(1,68)]
for y in range(5,129):
    f=(y-5)/123
    for (a,lo),(b,hi) in zip(stops,stops[1:]):
        if f<=b:
            v=round(lo+(hi-lo)*(f-a)/(b-a))
            break
    # Alternating chrome ridges and deep horizontal grip grooves.
    ridge=(y-8)%15
    if 12<=y<=121:
        v=[72,115,218,249,197,135,76,36,23,30,50,79,110,131,96][ridge]
    v=round(v*.42)  # Keep the grip texture below the bright runtime index line.
    pen.line((6,y,62,y),fill=(v,v,max(0,v-3)))
pen.line((6,6,6,127),fill='#4c4c49')
atlas.paste(shoe,(848,572))
atlas.save(dest/'2448-hardware.png')
