"""Refinish only the 610 artwork. Run after baking the classic panels."""
from pathlib import Path
import sys,math
root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root/'tests/python-deps'),str(root/'research/libs')]
from PIL import Image,ImageDraw,ImageFont
from lupa.lua54 import LuaRuntime
dest=root/'Package/Scripts/Ehrin Stage Mixer/classic'
layouts=LuaRuntime().execute((dest/'layouts.lua').read_text())
for stem in ('610-input','610-bus'):
    L=layouts[stem];pages={}
    def tile(ref):
        i,x,y,w,h=ref.values()
        if i not in pages: pages[i]=Image.open(dest/f'{stem}-hd{i}.png').convert('RGBA')
        return pages[i],(x,y,x+w,y+h)
    base=Image.new('RGBA',(L.w*4,L.h*4));offset=0
    for ref in L.base.values():
        page,box=tile(ref);part=page.crop(box);base.paste(part,(0,offset));offset+=part.height
    # Extend the original vertical chassis edges and horizontal olive gradient
    # through the old paper rectangle, keeping the board continuous behind tape.
    y=L.name[2]*4
    base.paste(base.crop((0,base.height-2,base.width,base.height-1)).resize((base.width,base.height-y)),(0,y))
    # Extend the existing four-pixel printed rules into both perimeter strokes.
    for top in ([990] if stem=='610-input' else [564,952,1216]):
        for yy in range(top,top+4):
            ImageDraw.Draw(base).line((39,yy,400,yy),fill=base.getpixel((70,yy)))
    grain=base.crop((48,300,124,323))
    for c in L.controls.values():
        if c.name not in ('Routing','Plugins','Sends','Polarity','Compressor'): continue
        a,b,w,h=[int(v*4) for v in c.box.values()]
        comp=c.name=='Compressor'
        cut=94 if not comp else 90
        original=base.crop((a,b,a+w,b+h));seen=set()
        # Prioritize the two displayed states when baked frames share a tile.
        for index in [1,17,*range(2,17)]:
            ref=c.frames[index]
            page,box=tile(ref)
            if (ref[1],box) in seen: continue
            seen.add((ref[1],box))
            im=original.copy()
            for yy in range(0, h if comp else cut,grain.height):
                for xx in range(0,w,grain.width):
                    patch=grain.crop((0,0,min(w-xx,grain.width),min((h if comp else cut)-yy,grain.height)))
                    im.paste(patch,(xx,yy))
            hardware=Image.new('RGBA',im.size)
            draw=ImageDraw.Draw(hardware)
            cx=w//2;cy=48
            # Darkened hex mounting nut, narrow chrome rim and solder-black socket.
            for radius,col in ((30,'#161614'),(27,'#b1b3ac'),(23,'#747970')):
                draw.regular_polygon((cx,cy,radius),6,rotation=30,fill=col)
            draw.ellipse((cx-18,cy-18,cx+18,cy+18),fill='#c3c7c2',outline='#43463e',width=3)
            draw.ellipse((cx-13,cy-13,cx+13,cy+13),fill='#23241f')
            tip=cy+(-23 if index>=9 else 20)
            draw.line((cx+3,cy+1,cx+3,tip+3),fill='#20211c',width=11)
            draw.line((cx,cy,cx,tip),fill='#acb3ae',width=9)
            draw.line((cx-2,cy,cx-2,tip),fill='#dfe2db',width=2)
            draw.rounded_rectangle((cx-9,tip-7,cx+9,tip+7),radius=4,fill='#717773',outline='#b7bdb5',width=2)
            if comp and index<9:
                alpha=hardware.getchannel('A')
                hardware=Image.blend(hardware,Image.new('RGBA',hardware.size,'#454641'),.58)
                hardware.putalpha(alpha)
            im.alpha_composite(hardware)
            if comp:
                draw=ImageDraw.Draw(im)
                font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',24)
                for line,yy in [('COMP',104),('IN',136)]:draw.text((cx,yy),line,font=font,anchor='mm',fill='#dedccf')
            page.paste(im,box[:2])
            if index==1:base.paste(im,(a,b))
    offset=0
    for ref in L.base.values():
        page,box=tile(ref);hh=ref[5];page.paste(base.crop((0,offset,base.width,offset+hh)),box[:2]);offset+=hh
    # Keep the round collar, engraved ticks and knob face. The panel and
    # stationary shadow underneath already belong to the full-width base.
    for c in L.controls.values():
        if c.kind!='dial': continue
        bx,by,bw,bh=c.box.values();ax,ay,aw,ah=c.art.values()
        cx,cy=(bx+bw/2-ax)*4,(by+bh/2-ay)*4
        radius=bw*2
        mask=Image.new('L',(aw*4,ah*4))
        mask.putdata([round(255*min(1,max(0,radius+.5-math.hypot(x+.5-cx,y+.5-cy))))
                      for y in range(mask.height) for x in range(mask.width)])
        for ref in c.frames.values():
            page,box=tile(ref);sprite=page.crop(box);sprite.putalpha(mask)
            page.paste(sprite,box[:2])
    for i,page in pages.items():page.save(dest/f'{stem}-hd{i}.png')
