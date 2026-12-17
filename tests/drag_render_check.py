from pathlib import Path
import sys
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tests/python-deps'))
from lupa.lua54 import LuaRuntime
s=(root/'Package/Scripts/Ehrin Stage Mixer/Ehrin Stage Mixer.lua').read_text(encoding='utf8')
frame=s[s.index('local function frame()'):]
assert frame.index('if drag then update_drag()') < frame.index('E.begin_frame()') < frame.index('draw_channel(')
assert frame.count('update_drag()')==1
lua=LuaRuntime()
lua.execute("""
local slots,configured,selected={},0,nil
local gfx={setfont=function(i,face,size,flags)
 assert(i>=1 and i<=16)
 if face then slots[i]=face..size..flags;configured=configured+1 end
 selected=slots[i]
end}
"""+s[s.index('local setfont\n'):s.index('local function text(str')]+"""
local function label(size,flags)
 setfont(1,'Segoe UI',size,flags)
 assert(selected=='Segoe UI'..size..flags)
end
for strip=1,50 do
 for i=10,15 do label(i,0);label(i,98) end
end
assert(configured==12)
for i=10,60 do label(i,0) end
label(10,98)
""")
print('PASS: drag precedes display reads, 600 simulated labels use 12 font configurations, resize eviction preserves style.')
