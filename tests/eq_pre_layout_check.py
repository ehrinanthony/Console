"""4000 physical routing, track ownership and independent channel recall."""
from pathlib import Path
import runpy
lua=runpy.run_path(str(Path(__file__).with_name('input4000_integration.py')))['lua']
lua.execute("""
local a,b=channel,{fx={},ext={}}
tracks={a,b,bus}
function R.GetTrack(_,i)return tracks[i+1]end
function R.CountTracks()return #tracks end
function R.GetTrackGUID(t)return tostring(t)end
function R.GetTrackFXName()return 'Insert' end
function R.TrackFX_GetInstrument()return -1 end
function R.TrackFX_GetFXName(t,f)return true,t.fx[f+1].fx_ident end
function R.MB(msg)error(msg)end
for i,t in ipairs({a,b})do
 t.IP_TRACKNUMBER=i;t.I_NCHAN=2
 M.mode_step(M.mode_begin('4000',0,t))
 M.toggle(t,'eq');M.toggle(t,'filters')
end
local function test(k,on)M.ssl_press(a,k,on);assert(M.ssl_state(a)[k]==on,k)end
local function order(s)
 local last=-1
 for k in s:gmatch('%w+')do
  local f=M.stage_find(a,'4000',k);assert(f>last,s);last=f
 end
end
test('chin',true);order('input filters comp eq')
test('split',false);order('input comp eq filters')
test('chout',true);order('input eq filters comp')
test('split',true);order('input filters eq comp')
test('chout',false);assert(M.dyn_read(a,0)==0)
test('dynmon',true);assert(a.I_NCHAN==4 and M.dyn_read(a,14)==0)
test('eqmon',true);test('split',false)
assert(M.stage_read(a,'4000','eq',37)==2 and M.stage_read(a,'4000','filters',6)==2)
M.dyn_write(a,13,1);order('input eq filters comp')
assert(a.I_NCHAN==6 and M.stage_read(a,'4000','comp',12)==4 and M.stage_read(a,'4000','comp',13)==2)
assert(M.stage_read(a,'4000','comp',15)==1)
test('ch',true);test('chin',true);order('input filters comp eq')
M.dyn_write(a,13,0);assert(M.stage_read(a,'4000','filters',6)==0)
assert(M.stage_read(a,'4000','comp',13)==0 and M.stage_read(a,'4000','eq',37)==0)
test('link',true);local port=M.stage_read(a,'4000','comp',14)
assert(port>=2 and port%2==0 and M.stage_read(b,'4000','comp',14)==port+1)
M.ssl_press(b,'link',false);assert(not M.ssl_state(a).link and M.stage_read(a,'4000','comp',14)==0)
local instrument=R.TrackFX_AddByName(a,'VSTi: Synth',false,-1000)
function R.TrackFX_GetInstrument()return 0 end
local f=R.TrackFX_AddByName(a,'VST: Test',false,-1)
local pl=a.fx[f+1]
gfx={showmenu=function(s)assert(not s:find('Synth'));return 2 end}
M.ssl_choose(a)
assert(a.fx[M.find(a,'eq')+2]==pl)
test('insp',true);assert(a.fx[M.find(a,'eq')]==pl)
test('ins',false);assert(not pl.enabled and a.fx[1].enabled)
test('insp',false);assert(a.fx[M.find(a,'eq')+2]==pl)
test('ins',true);assert(pl.enabled)
test('chout',true);assert(a.fx[M.find(a,'eq')+2]==pl)
assert(not M.ssl_state(b).assigned)
""")
print('PASS: CH In/Out, Mon, Split, SC, link, insert ownership, ordering and bypass')

lua.execute('''
local function change(t,mode)M.mode_step(M.mode_begin(mode,0,t))end
for _,role in ipairs({'normal','bus'})do
 local t={fx={},ext={['P_EXT:EhrinStageMixer.role']=role}}
 local function verify(m,filters)
  assert(M.model(t)==m,role..M.model(t))
  for _,key in ipairs({'eq','filters'})do
   local fx=t.fx[M.find(t,key)+1]
   local name=key=='filters' and filters or ({'Brown','Black','Pink','UV'})[m+1]
   assert(fx.fx_ident=='Ehrin/custom_'..key..'_'..name..'.jsfx',fx.fx_ident)
  end
 end
 change(t,'4000');verify(0)
 local comp=t.fx[M.dynamics_fx(t)+1]
 M.control_button(t,'eqBlack');verify(1)
 M.control_button(t,'eqBlack');verify(3,'Pink')
 assert(not M.uv_binding(t,12) and not M.uv_binding(t,13))
 M.control_button(t,'uvHMF')
 M.uv_binding(t,2).set(12);M.uv_binding(t,3).set(8)
 assert(M.uv_read(t,2)==6 and M.uv_read(t,3)==2)
 M.write(t,'filters',0,0,87)
 M.control_button(t,'eqPink');verify(2)
 change(t,'4000');verify(2)
 M.control_button(t,'eqBrown');verify(0)
 M.control_button(t,'eqPink');verify(2)
 M.control_button(t,'eqPink');verify(3,'Pink')
 assert(M.read(t,'filters',0,0)==87)
 -- Simulate a legacy UV track with a dormant Pink bank.
 local pink=t.fx[M.find(t,'filters')+1]
 pink.enabled=true;M.remember_modules(t,'4000');pink.enabled=false
 t.ext['P_EXT:EhrinStageMixer.4000_uv_filters']='1'
 assert(not M.stages_ready(t,'4000'))
 change(t,'4000');verify(3,'Pink')
 assert(M.stages_ready(t,'4000') and pink.enabled and M.read(t,'filters',0,0)==87)
 M.control_button(t,'eqBrown');verify(0)
 M.control_button(t,'eqBrown');verify(3,'Pink')
 M.control_button(t,'eqBlack');verify(1)
 assert(comp.guid==t.fx[M.dynamics_fx(t)+1].guid)
 change(t,'610');change(t,'4000');verify(0)
end
local legacy={fx={},ext={['P_EXT:EhrinStageMixer.role']='bus',['P_EXT:EhrinStageMixer.active_mode']='4000'}}
assert(M.model(legacy)==2)
''')
print('PASS: regular and bus EQ models, filter pairs, Pink recall, Brown default and compressor retention')
