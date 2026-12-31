-- SSL channel-only switching. Never infer insert ownership from FX position.
return function(M,R,ext)
 local function flag(t,k)return ext(t,'4000_'..k)=='1'end
 local function mark(t,k,v)ext(t,'4000_'..k,v and '1' or '0')end
 local function index(t,guid)
  if guid~='' then
   for i=0,R.TrackFX_GetCount(t)-1 do
    if R.TrackFX_GetFXGUID(t,i)==guid and not M.fx_family(t,i) then return i end
   end
  end
 end
 function M.ssl_order(t,list)
  local post=flag(t,'pre') or flag(t,'dynmon')
  if flag(t,'sc') then
   if post then list[2],list[3],list[4]='eq','filters','comp' end
  elseif ext(t,'4000_split')=='0' then
   if post then list[2],list[3],list[4]='eq','filters','comp'
   else list[2],list[3],list[4]='comp','eq','filters' end
  elseif post then list[3],list[4]='eq','comp' end
 end
 local function insert(t)return index(t,ext(t,'4000_insert'))end
 function M.ssl_place(t)
  local f=insert(t)
  if not f then return end
  local q=M.stage_find(t,'4000','eq')
  if q<0 then return end
  local pre=flag(t,'insp')
  local target=q+(pre and 0 or 1)
  if f==target and not pre or f+1==target and pre then return end
  local ok,chunk=R.GetTrackStateChunk(t,'',false)
  if not ok then return end
  R.TrackFX_CopyToTrack(t,f,t,target,true)
  M.end_frame()
  f,q=insert(t),M.stage_find(t,'4000','eq')
  if f and f==q+(pre and -1 or 1) then return end
  -- Hosts differ on whether a forward move counts the removed slot.
  if f and f==q+(pre and 1 or 2) then
   R.TrackFX_CopyToTrack(t,f,t,f-1,true)
   M.end_frame()
   if insert(t)==M.stage_find(t,'4000','eq')+(pre and -1 or 1) then return end
  end
  R.SetTrackStateChunk(t,chunk,false);M.end_frame()
  R.MB('The insert could not be moved. Its original position was restored.','4000',0)
 end
 function M.ssl_choose(t,pre)
  local items,ids={'Clear Assignment'},{''}
  local current=insert(t)
  for i=0,R.TrackFX_GetCount(t)-1 do
   if not M.fx_family(t,i) and i~=R.TrackFX_GetInstrument(t) then
    local _,name=R.TrackFX_GetFXName(t,i,'')
    items[#items+1]=(current==i and '!' or '')..(i+1)..'. '..name:gsub('[|<>#!]',' ')
    ids[#ids+1]=R.TrackFX_GetFXGUID(t,i)
   end
  end
  if #ids==1 then R.TrackFX_Show(t,0,1);return end
  gfx.x,gfx.y=gfx.mouse_x,gfx.mouse_y
  local id=ids[gfx.showmenu(table.concat(items,'|'))]
  if id then
   if id~='' and pre~=nil then mark(t,'insp',pre)end
   ext(t,'4000_insert',id)
   if id~='' then M.ssl_place(t)end
  end
 end
 local function setparam(t,f,p,v)
  if f>=0 and R.TrackFX_GetParam(t,f,p)~=v then R.TrackFX_SetParam(t,f,p,v)end
 end
 local function byguid(g)
  if g~='' then
   for i=0,R.CountTracks(0)-1 do
    local t=R.GetTrack(0,i)
    if R.GetTrackGUID(t)==g then return t end
   end
  end
 end
 local function link(t)
  local peer=ext(t,'4000_peer')
  local other=byguid(peer)
  local id=0
  if peer=='' then
   local n=R.GetMediaTrackInfo_Value(t,'IP_TRACKNUMBER')
   for i=n,R.CountTracks(0)-1 do
    local tr=R.GetTrack(0,i)
    if R.GetMediaTrackInfo_Value(tr,'B_SHOWINMIXER')~=0 then other=tr;break end
   end
   if not other or M.view(0,other)~='4000' or M.is_bus(other) or ext(other,'4000_peer')~='' or M.dynamics_fx(other)<0 then
    R.MB('Link needs an unlinked 4000 input channel immediately to the right.','4000',0);return
   end
   -- Each link uses two four-word mailboxes in the named JSFX memory.
   local hash=0
   for c in R.GetTrackGUID(t):gmatch('.')do hash=(hash*131+c:byte())%999983 end
   id=2*(hash+1)
  elseif other and ext(other,'4000_peer')~=R.GetTrackGUID(t) then other=nil end
  local function bind(a,b,v)
   ext(a,'4000_peer',v~=0 and R.GetTrackGUID(b) or '')
   setparam(a,M.dynamics_fx(a),14,v)
  end
  bind(t,other,id)
  if other then bind(other,t,id~=0 and id+1 or 0) end
 end
 function M.ssl_state(t)
  local f=insert(t)
  local dyn=M.dyn_read(t,0)>.5
  local eq=M.enabled(t,'eq')
  local mon=tonumber(ext(t,'4000_monitor')) or 0
  return {split=ext(t,'4000_split')~='0',ins=f and R.TrackFX_GetEnabled(t,f) or false,
    assigned=f~=nil,insp=flag(t,'insp'),link=ext(t,'4000_peer')~='',pair=mon,
    dynmon=dyn and flag(t,'dynmon'),eqmon=eq and flag(t,'eqmon'),
    chin=dyn and not flag(t,'dynmon') and not flag(t,'pre'),
    chout=dyn and not flag(t,'dynmon') and flag(t,'pre'),ch=eq and not flag(t,'eqmon')}
 end
 local function monitor(t)
  local width=math.max(2,R.GetMediaTrackInfo_Value(t,'I_NCHAN'))
  local offset=tonumber(ext(t,'4000_monitor')) or width
  if offset==tonumber(ext(t,'4000_pair')) then offset=math.max(width,offset+2)end
  if offset+2>width then
   if offset>126 or not R.SetMediaTrackInfo_Value(t,'I_NCHAN',offset+2) then
    R.MB('Mon needs an available stereo pair.','4000',0);return false
   end
  end
  ext(t,'4000_monitor',tostring(offset))
  return true
 end
 function M.ssl_route(t)
  local mon=tonumber(ext(t,'4000_monitor')) or 0
  local eq=flag(t,'eqmon') and mon or 0
  local dyn=flag(t,'dynmon') and mon or 0
  local filter=0
  if flag(t,'sc') then filter=dyn elseif ext(t,'4000_split')=='0' then filter=eq end
  -- Pink and UV have no monitor-pair parameters.
  if M.model(t)<2 then
   setparam(t,M.find(t,'eq'),37,eq)
   setparam(t,M.find(t,'filters'),6,filter)
  end
  setparam(t,M.dynamics_fx(t),13,dyn)
  setparam(t,M.dynamics_fx(t),15,flag(t,'sc') and 1 or 0)
 end
 function M.ssl_press(t,k,desired)
  if t==R.GetMasterTrack(0) or M.view(0,t)~='4000' or M.is_bus(t) then return end
  M.end_frame()
  if k=='link' then link(t);return end
  if k=='ins' or k=='insp' then
   local f=insert(t)
   if not f then M.ssl_choose(t,k=='insp');return end
   if k=='ins' then R.TrackFX_SetEnabled(t,f,desired)
   else mark(t,k,desired);M.ssl_place(t)end
   return
  end
  if desired and (k=='dynmon' or k=='eqmon') and not monitor(t) then return end
  if k=='split' then mark(t,k,desired)
  elseif k=='ch' or k=='eqmon' then
   mark(t,'eqmon',desired and k=='eqmon')
   if M.enabled(t,'eq')~=desired then M.toggle(t,'eq')end
  else
   mark(t,'dynmon',desired and k=='dynmon')
   if desired and k~='dynmon' then mark(t,'pre',k=='chout')end
   R.TrackFX_SetEnabled(t,M.stage_ensure(t,'4000','comp'),desired)
  end
  M.stage_modules(t,'4000');M.route4000(t)
 end
end
