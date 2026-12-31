-- The stock LOSER processor stays in REAPER. Only stereo track sends are editable.
return function(M,R)
 local bands={'Low','Mid','High'}
 local colors={{106,210,228},{255,211,89},{255,152,128}}
 local pages=setmetatable({},{__mode='k'})
 local logRange=math.log(1101)
 function M.split_fraction(v)return math.log(1+v/20)/logRange end
 function M.split_hz(f)return 20*(1101^f-1)end
 function M.split_channels(t)
  if R.GetMediaTrackInfo_Value(t,'I_NCHAN')<6 then
   R.SetMediaTrackInfo_Value(t,'I_NCHAN',6)
   assert(R.GetMediaTrackInfo_Value(t,'I_NCHAN')>=6,'Could not enable six track channels')
  end
 end
 function M.split_linked(t,i)
  local _,guid=R.GetSetMediaTrackInfo_String(t,'P_EXT:EhrinStageMixer.custom_splitGUID','',false)
  return guid and guid~='' and guid==R.TrackFX_GetFXGUID(t,i)
 end
 function M.split_existing(t)
  local found
  for i=0,R.TrackFX_GetCount(t)-1 do
   local _,path=R.TrackFX_GetNamedConfigParm(t,i,'fx_ident')
   path=(path or ''):lower():gsub('\\','/'):gsub('^js: *',''):gsub('^.*/effects/','')
   if path=='loser/3bandsplitter' then
    assert(not found,'Multiple 3-Band Splitters found. Choose a track with one splitter.')
    found=R.TrackFX_GetFXGUID(t,i)
   end
  end
  return found
 end
 -- Resolve the actual FX pin pair. Never silently rewrite an existing pin map.
 local function pair(t,f,band,channels)
  local first
  for pin=0,1 do
   local lo,hi=R.TrackFX_GetPinMappings(t,f,1,2*band-2+pin)
   local bits=(lo&0xffffffff)|(hi<<32)
   if bits==0 or bits&(bits-1)~=0 then return end
   local channel=0
   while bits&1==0 do channel=channel+1;bits=bits>>1 end
   if pin==0 then first=channel elseif channel~=first+1 then return end
  end
  if first+2<=(channels or R.GetMediaTrackInfo_Value(t,'I_NCHAN')) then return first end
 end
 local function send(t,i,k)return R.GetTrackSendInfo_Value(t,0,i,k)end
 local function list(t,src)
  local rows={}
  for i=0,R.GetTrackNumSends(t,0)-1 do
   if send(t,i,'I_SRCCHAN')==src and send(t,i,'I_SENDMODE')~=1 then
    local dest=send(t,i,'P_DESTTRACK')
    if M.valid(dest) then rows[#rows+1]={index=i,dest=dest} end
   end
  end
  return rows
 end
 local function send_groups(t,f)
  local channels=R.GetMediaTrackInfo_Value(t,'I_NCHAN')
  local sources,groups={},{}
  for band=1,3 do
   local src=pair(t,f,band,channels)
   sources[band]=src
   if src then groups[src]=groups[src] or {} end
  end
  for i=0,R.GetTrackNumSends(t,0)-1 do
   local rows=groups[send(t,i,'I_SRCCHAN')]
   if rows and send(t,i,'I_SENDMODE')~=1 then
    local dest=send(t,i,'P_DESTTRACK')
    if M.valid(dest) then rows[#rows+1]={index=i,dest=dest}end
   end
  end
  return sources,groups
 end
 function M.narrow_split_routes(t,f,positions)
  local guid=R.TrackFX_GetFXGUID(t,f)
  local result={}
  local sources,groups=send_groups(t,f)
  for i=1,3 do
   local src=sources[i]
   local sends=groups[src] or {}
   local pos=math.min(positions[i],math.max(1,#sends))
   local current=sends[pos]
   local r=current and {index=current.index,dest=current.dest} or {}
   r.band,r.guid,r.src,r.count,r.pos=i,guid,src,#sends,pos
   r.pre=r.dest and M.send_pre(t,r) or false
   r.label=r.dest and M.name(r.dest) or src and 'No Send' or 'Pins'
   result[i]=r
  end
  return result
 end
 function M.split_check(t,d,r,add,remove)
  if not M.valid(t) then return false,'Source Unavailable' end
  local fx=M.drum_fx(t)
  if not fx.effect or R.TrackFX_GetFXGUID(t,fx.effect)~=r.guid or pair(t,fx.effect,r.band)~=r.src then
   return false,'Splitter Changed'
  end
  if r.index then
   if r.index>=R.GetTrackNumSends(t,0) or send(t,r.index,'P_DESTTRACK')~=r.dest
    or send(t,r.index,'I_SRCCHAN')~=r.src or send(t,r.index,'I_SENDMODE')==1 then
    return false,'Routing Changed'
   end
   if not add then
    for _,env in ipairs({'VOLENV','PANENV','MUTEENV'})do
     local ptr=send(t,r.index,'P_ENV:<'..env)
     if ptr and ptr~=0 then return false,'Automated Send – Use Routing Window' end
    end
   end
  end
  if remove then
   if add or not r.index then return false,'Select An Existing Send' end
   return true,'Disconnect '..bands[r.band]
  end
  local ok,reason=M.route_check(t,d,r.src)
  if not ok then return false,reason end
  return true,((add or not r.index) and 'Add ' or 'Move ')..bands[r.band]..' To '..M.name(d)
 end
 function M.split_route(t,d,r,add,remove)
  local ok,msg=M.split_check(t,d,r,add,remove)
  if not ok then return false,msg end
  if remove then
   if R.RemoveTrackSend(t,0,r.index) then return true,'Send Disconnected' end
   return false,'Could Not Disconnect Send'
  end
  local settings={I_SRCCHAN=r.src,I_DSTCHAN=0,I_SENDMODE=3,I_MIDIFLAGS=31,D_VOL=1,D_PAN=0,
   B_MUTE=0,B_PHASE=0,B_MONO=0}
  if r.index and not add then
   for k in pairs(settings)do settings[k]=send(t,r.index,k)end
   settings.D_PANLAW=send(t,r.index,'D_PANLAW')
   settings.I_AUTOMODE=send(t,r.index,'I_AUTOMODE')
   local out=settings.I_DSTCHAN
   if (out&1023)+(out&1024~=0 and 1 or 2)>R.GetMediaTrackInfo_Value(d,'I_NCHAN') then
    return false,'Destination Needs More Channels'
   end
  end
  local i=R.CreateTrackSend(t,d)
  if i<0 then return false,'Could Not Create Send' end
  local function rollback()
   R.RemoveTrackSend(t,0,i)
   return false,'Could Not Change Send'
  end
  -- Configure the replacement before removing the original.
  for k,v in pairs(settings)do
   if send(t,i,k)~=v and not R.SetTrackSendInfo_Value(t,0,i,k,v) then return rollback() end
  end
  if r.index and not add and not R.RemoveTrackSend(t,0,r.index) then return rollback() end
  pages[t]=pages[t] or {}
  pages[t][r.band]=math.max(1,#list(t,r.src)-1)
  return true,msg
 end
 local rowTop,pitch=220,97
 -- A single mirrored silhouette. Each side is a quarter circle tangent
 -- to both the upright and its horizontal arm. Blend the union once.
 local function forkDistance(x,y)
  local stem=math.max(x-2,math.abs(y-5)-25)
  local arm=math.max(18-x,x-30,math.abs(y+3)-2)
  if x<=18 and y<=15 then
   arm=math.min(arm,math.abs(math.sqrt((18-x)^2+(15-y)^2)-18)-2)
  end
  local up=math.max(y+19,(11*x-7*(y+30))/13.04)
  local side=math.max(29-x,(11*math.abs(y+3)-7*(40-x))/13.04)
  return math.min(stem,arm,up,side)
 end
 local forkScale,fork
 local function drawFork(cx,cy,z)
  if forkScale~=z then
   forkScale,fork=z,{}
   for j=-math.ceil(31*z),math.ceil(31*z)-1 do
    for i=0,math.ceil(41*z)-1 do
     local a=.5-z*forkDistance((i+.5)/z,(j+.5)/z)
     if a>0 then fork[#fork+1]={i,j,math.min(a,1)}end
    end
   end
  end
  cx,cy=math.floor(cx+.5),math.floor(cy+.5)
  for _,p in ipairs(fork)do
   gfx.set(182/255,185/255,187/255,p[3])
   gfx.rect(cx+p[1],cy+p[2],1,1,1)
   gfx.rect(cx-1-p[1],cy+p[2],1,1,1)
  end
  gfx.a=1
 end
 function M.split_face(top,text,line,x,y,z)
  drawFork(x+82*z,y+(top+60)*z,z)
  for band,name in ipairs(bands)do
   local y=top+rowTop+pitch*(band-1)
   text(name,82,y+10,44,14)
   line(8,y+91,156,y+91,{86,89,90})
  end
 end
 -- Draw after the cached face so changes in REAPER's routing window are live.
 function M.split_panel(t,f,top,rect,text,line,hit,preKey)
  local dark={26,30,33}
  local guid=R.TrackFX_GetFXGUID(t,f)
  local a,b=R.TrackFX_GetParam(t,f,0),R.TrackFX_GetParam(t,f,1)
  local l,h=8+148*M.split_fraction(math.min(a,b)),8+148*M.split_fraction(b)
  rect(8,top+210,l-8,4,colors[1]);rect(l,top+210,h-l,4,colors[2]);rect(h,top+210,156-h,4,colors[3])
  pages[t]=pages[t] or {}
  local page=pages[t]
  -- Snapshot the send list once per draw. Each visible row gets its own
  -- drag metadata, even if two pin pairs map to the same channels.
  local sources,groups=send_groups(t,f)
  for band,name in ipairs(bands)do
   local y,c=top+rowTop+pitch*(band-1),colors[band]
   local src=sources[band]
   local rows=groups[src] or {}
   local start=math.min(page[band] or 1,math.max(1,#rows-1))
   if #rows>2 then
    rect(105,y,51,20,dark)
    text(start..'/'..#rows..' >',130.5,y+10,48,12,nil,false,true)
    hit({key='splitPage'..band,kind='button',navigation=true,label='Next Send',
     click=function()page[band]=start+1>=#rows and 1 or start+1 end},105,y,51,20)
   end
   for j=start,math.min(start+1,math.max(1,#rows))do
    local route=rows[j]
    local row=route and {index=route.index,dest=route.dest} or {}
    local label=row.dest and M.name(row.dest) or src and 'No Send' or 'Check Output Pins'
    local py=y+23+(j-start)*32
    local height=#rows>1 and 29 or 46
    rect(8,py,148,height,dark)
    rect(8,py,3,height,c)
    for n=-1,1 do for x=16,20,4 do rect(x,py+height/2+n*4,2,2,c)end end
    text(label,row.dest and 70 or 88,py+height/2,row.dest and 89 or 124,14)
    if src then
     row.src,row.guid,row.band=src,guid,band
     hit({key='splitSend'..band..'_'..j,kind='routing',split=row,navigation=true,
      label=name..' Send',tooltip=true,help=name..' → '..label..(row.dest and '   Alt + Click To Remove' or '')},8,py,row.dest and 110 or 148,height)
     if row.dest then
      local pre=M.send_pre(t,row)
      preKey(119,py+height/2-9,pre)
      hit({key='splitPre'..band..'_'..j,kind='button',label='Pre',tooltip=true,
       help=label..(pre and ' · Pre-Fader' or ' · Post-Fader'),
       click=function()M.toggle_send_pre(t,row)end},119,py,37,height)
     end
    end
   end
  end

 end
end
