-- Managed classic inserts have their own names and GUIDs. Manually inserted
-- copies of the same JSFX stay independent of mode selection and rollback.
return function(M,R,dir)
local defs=dofile(dir..'classic/specs.lua')
local families={['610']={'610A-EQ','176-Bus'},API={'2448-EQ','2500-Bus'},['A-Range']={'A-Range-EQ','CB9146-Bus'},ISA={'ISA110-EQ','ISA130-Bus'}}
M.classics=families
function M.classic_bus(t)
 return t~=R.GetMasterTrack(0) and (M.is_bus(t) or M.name(t)=='Sub-Master')
end
function M.classic_find(t,id)
 for mode,ids in pairs(families) do
  if ids[1]==id then return M.stage_find(t,mode,'eq') end
  if ids[2]==id then return M.stage_find(t,mode,'comp') end
 end
 return -1
end
function M.classic_reduction(t,fx,enableParam)
 if fx<0 or R.GetMediaTrackInfo_Value(t,'I_FXEN')==0 or not R.TrackFX_GetEnabled(t,fx) or R.TrackFX_GetParam(t,fx,enableParam or 10)<.5 then return 0 end
 return (R.TrackFX_GetParam(t,fx,12))
end
-- The managed EQ exposes its pre-processing input peak in a hidden meter.
function M.classic_input_db(t,fx)
 if fx<0 or R.GetMediaTrackInfo_Value(t,'I_FXEN')==0 or not R.TrackFX_GetEnabled(t,fx) then return -120 end
 if R.TrackFX_GetNumParams(t,fx)<26 then return -120 end
 return R.TrackFX_GetParam(t,fx,25)
end
-- Input gain range is shared on channel and bus strips; ISA retains its range.
defs['610A-EQ'][5]={lo=0,hi=20,step=5,default=0}
defs['2448-EQ'][23]={lo=0,hi=20,step=.1,default=0}
defs['A-Range-EQ'][17]={lo=0,hi=20,step=.1,default=0}
function M.classic_spec(mode,unit,p)return defs[families[mode][unit]][p+1] end
-- Panel indices are zero-based. The named stage owns each parameter.
local inputs={
 ['610']={[4]=0,[3]=1,[6]=2}, API={[22]=0,[21]=1,[24]=2},
 ['A-Range']={[16]=0,[15]=1,[18]=2},ISA={[16]=0,[15]=1,[18]=2,[17]=3}}
local filters={['A-Range']={[8]=0,[9]=1,[10]=2,[11]=3,[12]=4,[13]=5},ISA={[12]=0,[13]=1}}
local function target(mode,unit,p)
 if unit==2 then return 'comp',p end
 if inputs[mode][p] then return 'input',inputs[mode][p] end
 if filters[mode] and filters[mode][p] then return 'filters',filters[mode][p] end
 return 'eq',p
end
function M.classic_read(t,mode,unit,p)
 local role,index=target(mode,unit,p)
 return M.stage_read(t,mode,role,index,M.classic_spec(mode,unit,p).default)
end
function M.classic_write(t,mode,unit,p,v)
 if (M.is_effect and M.is_effect(t)) or M.track_mode(t)~=mode or (unit==2 and not M.classic_bus(t)) then return end
 -- Linked 550 gestures must never address a bus graphic EQ.
 if mode=='API' and unit==1 and p<=20 and M.classic_bus(t) then return end
 local spec=M.classic_spec(mode,unit,p)
 local n=spec.lo+math.floor((v-spec.lo)/spec.step+.5)*spec.step
 local role,index=target(mode,unit,p)
 M.stage_write(t,mode,role,index,math.max(spec.lo,math.min(spec.hi,n)))
end
end
