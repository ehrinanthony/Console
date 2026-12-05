-- Managed classic inserts have their own names and GUIDs. Manually inserted
-- copies of the same JSFX stay independent of mode selection and rollback.
return function(M,R,dir)
local defs=dofile(dir..'classic/specs.lua')
local families={['610']={'610A-EQ','176-Bus'},API={'2448-EQ','2500-Bus'},['A-Range']={'A-Range-EQ','CB9146-Bus'},ISA={'ISA110-EQ','ISA130-Bus'}}
M.classics=families
function M.classic_bus(t)
 return t~=R.GetMasterTrack(0) and (M.is_bus(t) or M.name(t)=='Sub-Master')
end
local function tag(id)return 'Console / '..id end
local function guid(t,id,value)
 local _,s=R.GetSetMediaTrackInfo_String(t,'P_EXT:EhrinStageMixer.classic.'..id,value or '',value~=nil)
 return s
end
local owners={}
for mode,ids in pairs(families) do for _,id in ipairs(ids) do owners[id]=mode end end
function M.classic_owner(t,i,ident,name)
 local id=ident:match('Ehrin Classics/([^/]+)%.jsfx$')
 if owners[id] and (name==tag(id) or guid(t,id)==R.TrackFX_GetFXGUID(t,i)) then return owners[id],id end
end
function M.classic_find(t,id)
 local saved=guid(t,id)
 for i=0,R.TrackFX_GetCount(t)-1 do
  local matchesGUID=saved~='' and R.TrackFX_GetFXGUID(t,i)==saved
  local _,name=R.TrackFX_GetNamedConfigParm(t,i,'renamed_name')
  if matchesGUID or name==tag(id) then
   local _,ident=R.TrackFX_GetNamedConfigParm(t,i,'fx_ident')
   if (ident or ''):gsub('\\','/'):match('Ehrin Classics/([^/]+)%.jsfx$')==id then return i end
  end
 end
 return -1
end
local function ensure(t,id)
 local i=M.classic_find(t,id)
 if i>=0 then return i end
 i=R.TrackFX_AddByName(t,'JS: Ehrin Classics/'..id..'.jsfx',false,-1)
 assert(i>=0,'Missing Console effect: '..id)
 guid(t,id,R.TrackFX_GetFXGUID(t,i))
 R.TrackFX_SetNamedConfigParm(t,i,'renamed_name',tag(id))
 return i
end
function M.classic_stage(t,mode)
 local ids=families[mode]
 ensure(t,ids[1])
 if M.classic_bus(t) then ensure(t,ids[2]) end
end
function M.classic_reduction(t,fx,enableParam)
 if fx<0 or R.GetMediaTrackInfo_Value(t,'I_FXEN')==0 or not R.TrackFX_GetEnabled(t,fx) or R.TrackFX_GetParam(t,fx,enableParam or 10)<.5 then return 0 end
 local ok,v=R.TrackFX_GetNamedConfigParm(t,fx,'GainReduction_dB')
 return ok and math.abs(tonumber(v) or 0) or 0
end
-- The managed EQ exposes its pre-processing input peak in a hidden meter.
function M.classic_input_db(t,fx)
 if fx<0 or R.GetMediaTrackInfo_Value(t,'I_FXEN')==0 or not R.TrackFX_GetEnabled(t,fx) then return -120 end
 if R.TrackFX_GetNumParams(t,fx)<26 then return -120 end
 return R.TrackFX_GetParam(t,fx,25)
end
function M.classic_allowed(t,mode,i)
 local ids=families[mode]
 if not ids or M.classic_bus(t) then return true end
 local _,ident=R.TrackFX_GetNamedConfigParm(t,i,'fx_ident')
 return not (ident or ''):gsub('\\','/'):find('/'..ids[2]..'.jsfx',1,true)
end
-- Input gain range is shared on channel and bus strips; ISA retains its range.
defs['610A-EQ'][5]={lo=0,hi=20,step=5,default=0}
defs['2448-EQ'][23]={lo=0,hi=20,step=.1,default=0}
defs['A-Range-EQ'][17]={lo=0,hi=20,step=.1,default=0}
function M.classic_spec(mode,unit,p)return defs[families[mode][unit]][p+1] end
function M.classic_write(t,mode,unit,p,v)
 if M.track_mode(t)~=mode or (unit==2 and not M.classic_bus(t)) then return end
 local fx=ensure(t,families[mode][unit])
 local s=M.classic_spec(mode,unit,p)
 local n=s.lo+math.floor((v-s.lo)/s.step+.5)*s.step
 R.TrackFX_SetParam(t,fx,p,math.max(s.lo,math.min(s.hi,n)))
end
end
