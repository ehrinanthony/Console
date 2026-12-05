"""Reproduce switching between classic artwork and cached 80 panel textures."""
from pathlib import Path
import sys
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tests/python-deps'))
from lupa.lua54 import LuaRuntime
path=root/'Package/Scripts/Ehrin Stage Mixer/ui80.lua'
source=path.read_text(encoding='utf-8-sig')

def check(text):
    lua=LuaRuntime(unpack_returned_tuples=True)
    lua.execute('assert(load(...))',text)
    # Exercise the real panel renderer without launching REAPER.
    prefix=text[:text.index('local function button(')]
    lua.execute('''
images={}; blits={}; gfx={dest=-1}
function gfx.setimgdim(slot,w,h)if w<0 then images[slot]=nil else images[slot]='80 panel'end end
function gfx.blit(slot)assert(images[slot]=='80 panel','Panel replaced by '..tostring(images[slot]));blits[#blits+1]=slot end
gfx.set=function()end;gfx.rect=function()end;gfx.line=function()end
A={R={},E={},gradient=function()end,text=function()end}
''')
    factory=lua.execute(prefix+'\nreturn panel\nend')
    panel=factory(lua.globals().A)
    panel(0,0,140,940);panel(140,0,190,940)
    lua.execute("for i=295,309 do if i~=300 then images[i]='classic artwork '..i end end")
    panel(0,0,140,940);panel(140,0,190,940)
    # Resizing through the eviction threshold must not erase other modes.
    for width in range(141,151):panel(0,0,width,940)
    lua.execute("for i=295,309 do if i~=300 then assert(images[i]=='classic artwork '..i,'Classic image evicted')end end")

old=source.replace('local panelFirst,panelLast=700,707','local panelFirst,panelLast=300,307')
try: check(old)
except Exception as e:
    assert 'Panel replaced by classic artwork 301' in str(e),str(e)
else: raise AssertionError('Regression did not reproduce the old collision')
check(source)
print('PASS: old 301 collision reproduced; corrected channel/bus cache survives classic mode switches and resize eviction.')
