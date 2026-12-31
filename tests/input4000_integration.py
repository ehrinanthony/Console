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
function R.ValidatePtr2(_,t)return t~=nil end
function R.GetTrackName(t)return true,t.name or 'Track' end
function R.TrackFX_CopyToTrack(t,i,d,j) table.insert(d.fx,j+1,table.remove(t.fx,i+1))end
local function clone(v)
 if type(v)~='table' then return v end
 local c={};for k,x in pairs(v)do c[k]=clone(x)end;return c
end
function R.GetTrackStateChunk(t)return true,clone(t)end
function R.SetTrackStateChunk(t,c)t.fx=c.fx;t.ext=c.ext;return true end
function R.GetMediaTrackInfo_Value()return 1 end
function R.GetPlayStateEx()return 0 end
function R.IsTrackSelected()return false end
reaper=R
''')
lua.globals().dir=scripts.resolve().as_posix()+'/'
lua.execute('''
M=dofile(dir..'engine.lua')
bus.ext['P_EXT:EhrinStageMixer.role']='bus'
local t={fx={},ext={}}
assert(M.input4000_read(t)==0 and #t.fx==0)
local job=M.mode_begin('4000',0,t)
M.mode_step(job)
assert(#t.fx==4 and M.input4000_find(t)==0 and not M.input4000_enabled(t))
M.input4000_write(t,99);M.input4000_enable(t,true)
assert(M.input4000_read(t)==36 and M.input4000_enabled(t))
M.dyn_write(t,0,1);M.dyn_write(t,2,-14)
M.dyn_write(t,12,1)
assert(M.dynamics_fx(t)>M.find(t,'eq') and M.dyn_read(t,2)==-14)
M.dyn_write(t,12,0)
assert(M.dynamics_fx(t)<M.find(t,'eq') and M.dyn_read(t,0)==1)
function R.SetMediaTrackInfo_Value(t,k,v)t[k]=v;return true end
function R.GetMediaTrackInfo_Value(t,k)return t[k] or 1 end
t.I_NCHAN=6
M.dyn_write(t,13,1)
assert(t.I_NCHAN==8 and M.stage_read(t,'4000','filters',5)==6 and M.stage_read(t,'4000','comp',12)==6)
M.dyn_write(t,12,1)
assert(M.find(t,'eq')<M.find(t,'filters') and M.find(t,'filters')+1==M.dynamics_fx(t))
M.toggle(t,'filters');assert(M.enabled(t,'filters'))
M.set_model(t,1);assert(t.fx[M.find(t,'eq')+1].fx_ident=='Ehrin/custom_eq_Black.jsfx')
assert(M.stage_read(t,'4000','filters',5)==6 and t.I_NCHAN==8)
M.dyn_write(t,0,0)
assert(M.stage_read(t,'4000','filters',5)==1 and M.stage_read(t,'4000','comp',12)==0)
M.dyn_write(t,0,1);assert(M.stage_read(t,'4000','comp',12)==6)
M.dyn_write(t,13,0);assert(M.stage_read(t,'4000','comp',12)==0)
M.set_model(t,0);assert(M.enabled(t,'filters'))
M.mode_rollback(job);assert(#t.fx==0)
''')
print('PASS: Jensen, 4000 dynamics, EQ Pre, color selection and rollback')
