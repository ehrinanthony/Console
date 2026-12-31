from pathlib import Path
import runpy
root=Path(__file__).resolve().parents[1]
ctx=runpy.run_path(str(root/'tests/input4000_integration.py'))
lua=ctx['lua'];scripts=ctx['scripts'];lua.globals().dir=scripts.resolve().as_posix()+'/'
lua.execute('''

function R.GetPlayStateEx()return 0 end
function R.CountTracks()return #tracks end
function R.GetTrack(_,i)return tracks[i+1]end
function R.GetTrackGUID(t)return tostring(t)end
local state=0
function R.GetProjectStateChangeCount()return state end
function R.MarkProjectDirty()state=state+1 end
function R.IsTrackSelected()return true end
function R.CountSelectedTracks()return #tracks end
function R.GetSelectedTrack(_,i)return tracks[i+1]end
function R.GetMediaTrackInfo_Value()return 1 end
function R.MB(message)error(message)end
local function switch(target,t)
 local job=M.mode_begin(target,0,t)
 while not M.mode_step(job)do end
 M.mode_finish(job);return job
end
local t={fx={},ext={}}
local manual=R.TrackFX_AddByName(t,'JS: Ehrin/custom_comp_Abbey.jsfx',false,-1)
switch('Abbey',t)
assert(#t.fx==5 and not M.fx_family(t,manual))
for i,slot in ipairs({'gain','filters','comp','eq'})do
 assert(t.fx[i+1].fx_ident=='Ehrin/custom_'..slot..'_Abbey.jsfx')
end
for i,v in ipairs({1,-3,5,2,35,4,2,-4})do
 local b=M.control_binding(t,'abbey_'..(i-1));b.set(v);assert(b.get()==v)
end
local gain=M.control_binding(t,'abbey_2')
assert(gain.lo==0 and gain.hi==12)
gain.set(-6);assert(gain.get()==0)
switch('Avalon',t)
for p,v in pairs({[1]=7,[11]=1,[18]=4,[28]=1,[31]=1})do
 M.response_write(t,p,v);assert(M.response_read(t,p)==v)
end
do
 local other={fx={},ext={}}
 switch('Avalon',other)
 local old=M.control_targets
 M.control_targets=function()return {t,other}end
 M.response_write(t,29,0);M.response_write(other,29,1)
 M.control_button(t,'response_29')
 assert(M.response_read(t,29)==1 and M.response_read(other,29)==1)
 M.control_button(t,'response_29')
 assert(M.response_read(t,29)==0 and M.response_read(other,29)==0)
 M.control_targets=old
end
assert(M.stage_read(t,'Avalon','filters',1)==8.5)
assert(M.stage_read(t,'Avalon','comp',18)==4)
assert(M.stage_find(t,'Avalon','eq')<M.response_find(t))
assert(M.stage_find(t,'Avalon','output')>M.response_find(t))
local function atbDefaults()
 for n,v in pairs{[0]=1,[1]=1,[4]=1,[6]=1,[12]=0,[13]=0}do
  assert(M.atb_binding(t,n).get()==v,'ATB default '..n)
 end
end
atbDefaults()
switch('ATB',t);atbDefaults()
M.atb_binding(t,1).set(0)
M.atb_binding(t,6).set(0)
M.atb_binding(t,13).set(1)
M.stage_modules(t,'ATB')
assert(M.atb_binding(t,1).get()==0 and M.atb_binding(t,6).get()==0)
assert(M.stage_find(t,'ATB','filters')==-1 and M.stage_read(t,'ATB','eq',13)==1 and M.atb_comp_find(t)<0)
M.set_bus(t,true);M.atb_comp_set(t,nil,true);assert(M.atb_comp_find(t)>=0)
switch('80',t)
for p,v in pairs({[0]=8,[1]=2,[2]=4,[5]=2,[7]=3,[10]=-8,[14]=1})do
 M.write80(t,p,v);assert(M.read80(t,p)==v)
end
assert(M.stage_read(t,'80','comp',3)==-8)
switch('ISA',t)
M.classic_write(t,'ISA',1,16,8);M.classic_write(t,'ISA',1,17,-4)
assert(M.stage_read(t,'ISA','input',0)==8 and M.stage_read(t,'ISA','input',3)==-4)
assert(M.stage_read(t,'ISA','eq',17)==0)
switch('API',t)
assert(M.stage_find(t,'API','filters')==-1)
assert(M.module_chain(t,'API').eq=='custom_eq_560')
local band=M.control_binding(t,'api560_9')
band.set(-3.5)
M.classic_write(t,'API',1,9,1)
assert(band.get()==-3.5 and not M.control_binding(t,'classic_1_9'))
M.set_bus(t,false);switch('API',t)
assert(M.module_chain(t,'API').eq=='custom_eq_550' and not M.control_binding(t,'api560_9'))
M.classic_write(t,'API',1,9,1)
for _,variant in ipairs({1,0})do
 M.classic_write(t,'API',1,0,variant)
 assert(M.stage_read(t,'API','eq',9)==1 and M.stage_read(t,'API','eq',0)==variant)
end
M.set_bus(t,true);switch('API',t)
assert(M.control_binding(t,'api560_9').get()==-3.5)
switch('Abbey',t)
assert(M.control_binding(t,'abbey_3').get()==2 and t.fx[1].enabled)
function R.GetTrackName(t)return true,'Track' end
''')
print('PASS: Shared mode routing, Abbey recall, ATB bus, 737 EQ Pre, sidechain and 550')
