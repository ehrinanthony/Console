from pathlib import Path
import sys
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tests/python-deps'))
from lupa.lua54 import LuaRuntime
s=(root/'Package/Scripts/Ehrin Stage Mixer/Ehrin Stage Mixer.lua').read_text(encoding='utf8')
LuaRuntime().execute("""
local function noop()end
local rect,line,draw_meter,draw_name,button,monitor_button,polarity_button,record_button,routing_row=noop,noop,noop,noop,noop,noop,noop,noop,noop
local R,E,gfx,channels,colors,panelCache={},{},{},{},{},{eq=noop}
local hitLimit,headerH=5000,27
local value,cx,cy,shown,readout,edited
function R.GetTrackGUID()return 'bus' end
function R.GetMediaTrackInfo_Value(_,k)return k=='D_PAN' and value or 0 end
E.color,E.amp_db,E.plugin_lamp=noop,noop,noop
E.has_sends=noop
E.amp_db=function()return 0 end
function draw_compressor(_,_,_,w)return 275*w/166 end
function knob(k,_,x,y)if k=='buspan' then cx,cy=x,y end end
function text(str,x,y,w)if cy and str~="L" and str~="R" then shown=str;assert(math.abs(cx-x-w/2)<.01 and y>cy+21*zoom)end end
function edit_pan(t)edited=t end
function hit(h,x,y,w,height)if h.key=='buspanText' then readout=h;assert(y>cy+21*zoom and y+height<gfx.h-18-102*zoom)end end
""" + s[s.index('function panelCache.footer4000('):s.index('local dynamicsView=')] + """
for _,z in ipairs({.5,.75,1,1.5,2}) do
 zoom=z;gfx.h=headerH+24+(46+176/346*1190+275+344)*zoom
 for _,v in ipairs({-1,-.32,0,.67,1})do
  value=v;cy=nil;shown=nil;edited=nil;readout=nil
  draw_sub('track',20,170*z-2)
  assert(shown==string.format('%.0f',100*v))
  readout.doubleClick();assert(edited=='track')
 end
end
print('PASS: 4000 bus pan value, alignment, footer clearance and double-click editing at five scales')
""")
