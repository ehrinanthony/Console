from pathlib import Path
import sys, hashlib
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tests/python-deps'))
from lupa.lua54 import LuaRuntime
lua=LuaRuntime(unpack_returned_tuples=True)
scripts=root/'Package/Scripts/Ehrin Stage Mixer'
for f in scripts.glob('*.lua'):
    lua.execute('assert(load(...))',f.read_text(encoding='utf-8-sig'))
lua.execute('''
local serial=0
master={fx={},ext={}}; channel={fx={},ext={}}; bus={fx={},ext={}}
tracks={channel,bus}; mode='4000'
R={}
function R.GetSetMediaTrackInfo_String(t,k,v,set)if set then t.ext[k]=v end;return true,t.ext[k] or '' end
function R.GetMasterTrack()return master end
function R.TrackFX_GetCount(t)return #t.fx end
function R.TrackFX_GetFXGUID(t,i)return t.fx[i+1].guid end
function R.TrackFX_GetNamedConfigParm(t,i,k)return true,t.fx[i+1][k] or '' end
function R.TrackFX_SetNamedConfigParm(t,i,k,v)t.fx[i+1][k]=v;return true end
function R.TrackFX_GetEnabled(t,i)return t.fx[i+1].enabled end
function R.TrackFX_SetEnabled(t,i,on)t.fx[i+1].enabled=on end
function R.TrackFX_GetParam(t,i,p)return t.fx[i+1].params[p] or 0 end
function R.TrackFX_SetParam(t,i,p,v)t.fx[i+1].params[p]=v end
function R.TrackFX_GetParamName()return false,'' end
function R.TrackFX_EndParamEdit()end
function R.TrackFX_Delete(t,i)table.remove(t.fx,i+1)end
function R.TrackFX_AddByName(t,name,rec,pos)
 if pos==0 then return -1 end
 serial=serial+1
 local i=pos<=-1000 and -pos-1000 or #t.fx
 table.insert(t.fx,i+1,{guid=tostring(serial),fx_ident=name:gsub('^JS: ',''),params={},enabled=true})
 return i
end
function R.GetProjExtState()return true,mode end
function R.SetProjExtState(p,s,k,v)mode=v end
function R.MarkProjectDirty()end
function R.SetMediaTrackInfo_Value()end
M={valid=function(t)return t~=nil end,name=function()return '' end,
 find=function()return -1 end,control_button=function()end,
 classics={ISA={'ISA110-EQ','ISA130-Bus'}},classic_owner=function()end,
 classic_stage=function()end,classic_allowed=function()return true end}
''')
lua.execute('return assert(load(...))()', (scripts/'console.lua').read_text())(lua.globals().M,lua.globals().R)
lua.execute('return assert(load(...))()', (scripts/'modes.lua').read_text())(lua.globals().M,lua.globals().R)
lua.execute('''
bus.ext['P_EXT:EhrinStageMixer.role']='bus'
function M.convert_sub(t)
 local i=R.TrackFX_AddByName(t,'JS: Ehrin/sub_master.jsfx',false,-1)
 R.TrackFX_SetNamedConfigParm(t,i,'renamed_name','Ehrin Sub Master');return i
end
local function switch(t,target)
 local job={target=target,previous=mode,project=0,tracks={t},snapshots={},index=1}
 M.mode_step(job);M.mode_finish(job);return job
end
for _,t in ipairs(tracks) do
 mode='4000'
 assert(M.input4000_read(t)==0 and not M.input4000_enabled(t) and #t.fx==0)
 R.TrackFX_AddByName(t,'Instrument',false,-1)
 M.begin_frame(); M.find_custom(t,'filters')
 M.input4000_write(t,18)
 assert(M.input4000_find(t)==0 and M.input4000_read(t)==18 and not M.input4000_enabled(t))
 M.ensure(t,'filters')
 assert(M.input4000_find(t)==0 and t.fx[2].fx_ident=='Ehrin/console_filters.jsfx')
 M.input4000_enable(t,true)
 assert(M.input4000_enabled(t))
 switch(t,'ISA');assert(not M.input4000_enabled(t))
 switch(t,'4000');assert(M.input4000_enabled(t) and M.input4000_read(t)==18)
 M.input4000_enable(t,false);switch(t,'ISA');switch(t,'4000')
 assert(not M.input4000_enabled(t))
 -- Duplicated tracks have new FX GUIDs but preserve the managed name.
 t.fx[1].guid='duplicate';assert(M.input4000_find(t)==0)
 local count=#t.fx;M.input4000_write(t,99);assert(#t.fx==count and M.input4000_read(t)==36)
 -- Existing manually reordered input stays where the user placed it.
 local input=table.remove(t.fx,1);table.insert(t.fx,input)
 M.input4000_write(t,12);assert(M.input4000_find(t)==#t.fx-1)
 for i=0,#t.fx-1 do R.TrackFX_SetEnabled(t,i,false)end
 M.set_plugins_enabled(t,true);assert(not M.input4000_enabled(t))
end
mode='4000';local fresh={fx={},ext={}}
switch(fresh,'4000');assert(M.input4000_find(fresh)==0 and not M.input4000_enabled(fresh))
local rollback={fx={},ext={}};local job=switch(rollback,'4000');M.mode_rollback(job)
assert(#rollback.fx==0)
''')
dsp=root/'Package/Effects/Ehrin Classics/4000-Jensen-Input.jsfx'
assert hashlib.sha256(dsp.read_bytes()).hexdigest()=='2459a4a03e7a337a968570b821b1a8c30547f69cda76e58bdf03cd22005f0eaa'
print('PASS: Lua syntax, lazy discovery, first-slot insertion, filter order, drive bounds, host bypass, mode recall, duplication, manual reorder, default-off staging, rollback, unchanged tested DSP.')
