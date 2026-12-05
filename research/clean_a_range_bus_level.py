"""Remove the neutral panel matte from every A-Range bus Level frame."""
from pathlib import Path
import sys
root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root/'tests/python-deps'),str(root/'research/libs')]
from PIL import Image
import numpy as np
from lupa.lua54 import LuaRuntime
art=root/'Package/Scripts/Ehrin Stage Mixer/classic'
layout=LuaRuntime().execute((art/'layouts.lua').read_text(encoding='utf-8'))['A-Range-bus']
control=next(c for c in layout.controls.values() if c.name=='Bus level')
pages={};seen=set()
for ref in control.frames.values():
 page,x,y,w,h=ref.values()
 if (page,x,y) in seen:continue
 seen.add((page,x,y))
 if page not in pages:pages[page]=Image.open(art/f'A-Range-bus-hd{page}.png').convert('RGBA')
 pixels=np.array(pages[page].crop((x,y,x+w,y+h)))
 rgb=pixels[:,:,:3].astype(float)
 back=(rgb[:,0,:]+rgb[:,-1,:])/2
 distance=np.max(np.abs(rgb-back[:,None,:]),axis=2)
 alpha=np.clip((distance-5)/30,0,1)*255
 matte=(rgb.max(axis=2)-rgb.min(axis=2)<15)&(rgb[:,:,0]>110)
 pixels[:,:,3]=np.where(matte,0,np.minimum(pixels[:,:,3],alpha.astype(np.uint8)))
 pages[page].paste(Image.fromarray(pixels),(x,y))
for page,image in pages.items():image.save(art/f'A-Range-bus-hd{page}.png')
print(f'Cleaned {len(seen)} bus Level frames.')
