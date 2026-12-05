from pathlib import Path
import sys
root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root/'tests/python-deps'),str(root/'research/libs')]
from PIL import Image
import numpy as np
from lupa.lua54 import LuaRuntime
art=root/'Package/Scripts/Ehrin Stage Mixer/classic'
ls=LuaRuntime().execute((art/'layouts.lua').read_text(encoding='utf-8'))
for stem in ('ISA-input','ISA-bus'):
 c=next(c for c in ls[stem].controls.values() if c.name=='Plugins')
 p,x,y,w,h=c.frames[1].values();im=Image.open(art/f'{stem}-hd{p}.png').convert('RGBA').crop((x,y,x+w,y+h))
 pixels=np.array(im);rgb=pixels[:,:,:3].astype(float);mask=rgb.min(axis=2)>95
 for n,v in enumerate((245,195,65)):pixels[:,:,n]=np.where(mask,np.clip(rgb.mean(axis=2)/220*v,0,255),pixels[:,:,n]).astype(np.uint8)
 p,x,y,w,h=c.frames[17].values();target=art/f'{stem}-hd{p}.png';page=Image.open(target).convert('RGBA');page.paste(Image.fromarray(pixels),(x,y));page.save(target)
