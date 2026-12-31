-- Console Tape. No inserts on draw or view changes. Native FX state is authoritative.
return function(R)
 local M={}
 local path='Ehrin/Console_Tape.jsfx'
 local states={}
 M.labels={'A800','A820','ATR-102','J37','MM-1200','B77','388','Dragon','B215','244','424 MkIII','WM-D6C','MM-1200','388','424 MkIII','Dragon','Dragon','B77','The Mic','The Mic','The Mic','The Mic'}
 M.speeds={'15','30','30','15','15','15','7.5','1.875','1.875','3.75','3.75','1.875','30','7.5','1.875','1.875','1.875','7.5','1.875','1.875','1.875','1.875'}
 M.stocks={'2″ 24 Trk','½″ Stereo','½″ Ext LF','1″ 4 Trk','2″ 16 Trk','621','¼″ 8 Trk','ZX Metal','HX-S','Type II','Type II','Metal','2″ 16 Trk','¼″ dbx','Type II','EX-II','SX','621','Normal','Chrome','Concert Master','Concert Copy'}
 M.tracks={24,2,2,4,16,2,8,2,2,4,4,2,16,8,4,2,2,2,2,2,2,2}
 local motion={.022,.015,.014,.045,.025,.025,.035,.017,.027,.055,.035,.032,.025,.035,.044,.017,.017,.04,.105,.105,.105,.105}
 local portableKeys={'mic','limiter','encode','decode','battery','blend'}
 function M.portable(m)return m>=19 and m<=22 end
 function M.switchOn(s,k)
  local v=s[k]
  if v~=0 then return v==2 end
  return ((k=='mic' or k=='encode') and s.machine>=21) or (k=='decode' and s.machine==21)
 end
 local params={'machine','input','output','mix','bias','low','high','wow','flutter','noise','crosstalk','physical','nr','wear','position','monitor','auto','group','track','stereo','link','cal','memory','seed'}
 local flag={localBleed=true,economy=true,noise=true,crosstalk=true,physical=true,auto=true,stereo=true,link=true}
 local offset={machine=true,nr=true,monitor=true}
 -- A group can span multiple physical banks. Only the transport and
 -- machine configuration follow every bank. Individual electronics stay put.
 local linked={'localBleed','economy','noise','crosstalk','machine','physical','wear','position','wow','flutter','memory'}
 local channel={'input','output','mix','low','high','monitor','auto','link','nr','bias','cal','dbxMask'}
 local index,common={localBleed=39,economy=38,reel=25,bank=26,dbxMask=27,ring=28},{}
 for i,k in ipairs(params)do index[k]=i-1 end
 for i,k in ipairs(portableKeys)do
  index[k]=28+i
  linked[#linked+1]=k
 end
 for _,k in ipairs(linked)do common[k]=true end
 -- One entry per live profile, including alternate speeds and stocks.
 local models={'A800','A820','ATR','J37','MM1200','B77','388','Dragon','B215',
               '244','424','D6C','MM1200','388','424','Dragon','Dragon','B77','550','550','550','550'}
 -- Reel multitrack, stereo reel, stereo cassette, cassette multitrack.
 M.faces={1,2,2,1,1,2,1,3,3,4,4,3,1,1,4,3,3,2,3,3,3,3}
 M.sync={[1]=true,[2]=true,[3]=true,[4]=true,[5]=true,[13]=true}
 local stereoMonitor={B77=true,Dragon=true,B215=true,D6C=true,['550']=true}
 function M.scope(machine,k,v)
  local model=models[machine]
  if common[k] then return 'group' end
  if k=='nr' or k=='dbxMask' then return 'bank' end
  if k=='monitor' and (stereoMonitor[model] or (model=='A800' and v==3))then return 'bank' end
  if model=='D6C' and (k=='input' or k=='output')then return 'bank' end
  return 'channel'
 end
 M.defaults={localBleed=false,economy=false,mic=0,limiter=0,encode=0,decode=0,battery=100,blend=0,dbxMask=0,bank=0,page=1,revision=0,machine=1,track=1,group=0,enabled=false,input=0,output=0,
 link=true,monitor=3,cal=0,bias=0,mix=100,wow=.022,flutter=.011,low=0,high=0,
 nr=1,wear=0,position=35,memory=100,physical=false,noise=false,crosstalk=false,auto=false,stereo=false}
 local nativeID='com.ehrin.console.tape'
 local engines={native='CLAP: Console Tape Native',jsfx='JS: '..path}
 local engineKey='P_EXT:EhrinStageMixer.tapeEngine'
 local available
 function M.nativeAvailable()
  if available==nil then
   available=false
   if R.EnumInstalledFX then
    for i=0,65535 do
     local ok,_,id=R.EnumInstalledFX(i)
     if not ok or ok==0 then break end
     if id==nativeID then available=true;break end
    end
   end
  end
  return available
 end
 local function kind(t,i)
  local _,id=R.TrackFX_GetNamedConfigParm(t,i,'fx_ident')
  if id==nativeID then return 'native' end
  if (id or ''):gsub('\\','/'):lower():sub(-#path)==path:lower()then return 'jsfx' end
 end
 function M.find(t)
  for i=R.TrackFX_GetCount(t)-1,0,-1 do
   if kind(t,i)then return i end
  end
 end
 -- Do not split a shared reel between two engines. Older projects keep their
 -- current engine until a stopped, explicit project-wide conversion.
 function M.jsfxAvailable()
  return not R.file_exists or not R.GetResourcePath or R.file_exists(R.GetResourcePath()..'/Effects/'..path)
 end
 function M.engine()
  if not M.nativeAvailable()then return 'jsfx' end
  if not M.jsfxAvailable() then return 'native' end
  local master=R.GetMasterTrack(0)
  local _,choice=R.GetSetMediaTrackInfo_String(master,engineKey,'',false)
  if engines[choice]then return choice end
  for n=0,R.CountTracks(0)-1 do
   local t=R.GetTrack(0,n)
   local i=M.find(t)
   if i then return kind(t,i) end
  end
  return 'native'
 end
 local function value(s,k)
  if flag[k] then return s[k] and 1 or 0 end
  return s[k]-(offset[k] and 1 or 0)
 end
 -- An explicit profile survives even before an effect has been inserted.
 -- Existing group 1 projects retain their master assignments. A standalone
 -- effect from an older project is an override, never a blank new track.
 local choiceKey='P_EXT:EhrinStageMixer.tapeChoice'
 local function choose(s,follow)
  s.follow=follow
  local choice=follow and 'master' or tostring(s.machine)
  if s.choice~=choice then R.GetSetMediaTrackInfo_String(s.t,choiceKey,choice,true)end
  s.choice=choice;s.revision=s.revision+1
 end
 local stereoKey='P_EXT:EhrinStageMixer.tapeStereo'
 local function rememberStereo(s)
  R.GetSetMediaTrackInfo_String(s.t,stereoKey,s.stereo and '1' or '',true)
 end
 local exclusionKey='P_EXT:EhrinStageMixer.excludeTape'
 M.excludedWidth=87
 function M.width(t)
  local _,flagValue=R.GetSetMediaTrackInfo_String(t,exclusionKey,'',false)
  local excluded=flagValue=='1'
  local s=states[R.GetTrackGUID(t)]
  if s and s.t==t and s.excluded~=excluded then s.next=nil end
  return excluded and M.excludedWidth or 164
 end
 local function exclusion(s,v)
  R.GetSetMediaTrackInfo_String(s.t,exclusionKey,v and '1' or '',true)
  s.excluded=v;s.revision=s.revision+1
 end
 -- Older versions expose host Bypass at index 38. Never write that slot.
 local function hasQualityOptions(t,f)
  return not R.TrackFX_GetNumParams or R.TrackFX_GetNumParams(t,f)>=43
 end
 local function refresh(s,f)
  local _,flagValue=R.GetSetMediaTrackInfo_String(s.t,exclusionKey,'',false)
  local excluded=flagValue=='1'
  local changed=s.fx~=f or excluded~=s.excluded
  s.excluded=excluded
  if f then
   for i,k in ipairs(params)do
    local v=R.TrackFX_GetParam(s.t,f,i-1)
    if flag[k] then v=v>=.5 elseif offset[k] then v=math.floor(v+.5)+1 end
    if k=='monitor' and v==2 and not M.sync[s.machine]then v=3 end
    if s[k]~=v then changed=true;s[k]=v end
   end
  end
  if f then
   local supported=hasQualityOptions(s.t,f)
   local localBleed=supported and R.TrackFX_GetParam(s.t,f,index.localBleed)>=.5
   if s.localBleed~=localBleed then s.localBleed=localBleed;changed=true end
   local eco=supported and R.TrackFX_GetParam(s.t,f,index.economy)>=.5
   if s.economy~=eco then s.economy=eco;changed=true end
  end
  if f and M.portable(s.machine) then
   for _,k in ipairs(portableKeys)do
    local v=R.TrackFX_GetParam(s.t,f,index[k])
    if v~=s[k]then s[k]=v;changed=true end
   end
  end
  if not f then
   if s.fx then s.group=0 end
   local _,saved=R.GetSetMediaTrackInfo_String(s.t,stereoKey,'',false)
   if s.stereo~=(saved=='1') then s.stereo=saved=='1';changed=true end
  end
  local _,choice=R.GetSetMediaTrackInfo_String(s.t,choiceKey,'',false)
  local follow=not excluded and (s.group==1 or (s.group==0 and (choice=='master' or (not f and choice==''))))
  if follow~=s.follow or s.choice~=choice then changed=true end
  s.follow=follow;s.choice=choice
  if not f and not follow and M.labels[tonumber(choice)] and tonumber(choice)~=s.machine then
   s.machine=tonumber(choice);s.wow=motion[s.machine];s.flutter=s.wow/2;changed=true
  end
  local bank=f and R.TrackFX_GetParam(s.t,f,index.bank) or 0
  local mask=f and R.TrackFX_GetParam(s.t,f,index.dbxMask) or 0
  if s.bank~=bank or s.dbxMask~=mask then changed=true end
  s.bank=bank;s.dbxMask=mask
  if f then s.reel=R.TrackFX_GetParam(s.t,f,index.reel) else s.reel=0 end
  local on=f~=nil and R.TrackFX_GetEnabled(s.t,f)
  if changed or on~=s.enabled then s.revision=s.revision+1 end
  s.enabled=on;s.fx=f
 end
 function M.state(guid,t)
  local s=states[guid]
  if not s or s.t~=t then
   local hash=7
   for i=1,#guid do hash=(hash*31+guid:byte(i))%65534 end
   s=setmetatable({t=t,seed=hash+1},{__index=M.defaults});states[guid]=s
  end
  local now=R.time_precise()
  if not s.next or now>=s.next then refresh(s,M.find(t));s.next=now+.18 end
  return s
 end
 local function members(s)
  local a={}
  if s.fx and s.group>0 then
   for i=0,R.CountTracks(0)-1 do
    local t=R.GetTrack(0,i)
    if t~=s.t then
     local f=M.find(t)
     if f and R.TrackFX_GetParam(t,f,index.group)==s.group then
      local other=M.state(R.GetTrackGUID(t),t);refresh(other,f);a[#a+1]=other
     end
    end
   end
  end
  return a
 end
 local alphabet='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/'
 local function encode(data)
  local result={}
  for i=1,#data,3 do
   local a,b,c=data:byte(i,i+2)
   local n=(a<<16)|((b or 0)<<8)|(c or 0)
   for shift=18,0,-6 do
    local k=((n>>shift)&63)+1
    result[#result+1]=(shift==0 and not c or shift==6 and not b)and '=' or alphabet:sub(k,k)
   end
  end
  return table.concat(result)
 end
 -- Match Console Tape Native state v64801. REAPER queues ordinary CLAP
 -- parameter writes until processing, which can be indefinitely bypassed.
 local function snapshot(t,f)
  local p={}
  for k=0,39 do
   p[k+1]=k==24 and -90 or (k==35 or k==36)and -1 or k==37 and -90 or R.TrackFX_GetParam(t,f,k)
  end
  return p
 end
 local function loadNative(t,f,p)
  local data=encode(string.pack('<'..string.rep('d',41),64801,table.unpack(p)))
  if not R.TrackFX_SetNamedConfigParm(t,f,'clap_chunk',data)then return false end
  local ok,readback=R.TrackFX_GetNamedConfigParm(t,f,'clap_chunk')
  return ok and readback==data
 end
 local function write(s,k)
  if not s.fx or not index[k] then return end
  if index[k]>=38 then
   if not hasQualityOptions(s.t,s.fx) then return end
  elseif index[k]>=29 and not M.portable(s.machine)then return end
  if k=='blend' and s.blend>0 and R.TrackFX_SetPinMappings then
   -- Reserve the third input only on opt-in. Keep existing wider buses intact.
   if R.GetMediaTrackInfo_Value(s.t,'I_NCHAN')<4 then
    R.SetMediaTrackInfo_Value(s.t,'I_NCHAN',4)
   end
   local lo,hi=R.TrackFX_GetPinMappings(s.t,s.fx,0,2)
   if lo==0 and hi==0 then R.TrackFX_SetPinMappings(s.t,s.fx,0,2,4,0)end
  end
  if s.initial then s.initial[index[k]+1]=value(s,k);return end
  if R.TrackFX_GetEnabled and not R.TrackFX_GetEnabled(s.t,s.fx) and kind(s.t,s.fx)=='native' then
   local p=snapshot(s.t,s.fx)
   p[index[k]+1]=value(s,k)
   if loadNative(s.t,s.fx,p)then return end
  end
  R.TrackFX_SetParam(s.t,s.fx,index[k],value(s,k))
 end
 -- REAPER may process anticipative tracks several blocks apart. Keep this
 -- opt-in limited to the shared reel and preserve any existing user flag.
 local flagKey='P_EXT:EhrinStageMixer.bleedNoAnticipation'
 local function schedule(t,active)
  local _,owned=R.GetSetMediaTrackInfo_String(t,flagKey,'',false)
  local bits=math.floor(R.GetMediaTrackInfo_Value(t,'I_PERFFLAGS'))
  if active and bits&2==0 then
   R.SetMediaTrackInfo_Value(t,'I_PERFFLAGS',bits|2)
   R.GetSetMediaTrackInfo_String(t,flagKey,'1',true)
  elseif not active and owned=='1' then
   R.SetMediaTrackInfo_Value(t,'I_PERFFLAGS',bits&(~2))
   R.GetSetMediaTrackInfo_String(t,flagKey,'',true)
  end
 end
 local function reelID()
  local h=17
  for c in R.genGuid():gmatch('%x')do h=(h*31+tonumber(c,16))%16777215 end
  return h+1
 end
 local function route(s,others)
  if not s.fx then return end
  local id=0
  if s.group>0 then
   id=others[1] and others[1].reel or s.reel
   if not id or id<1 then id=reelID()end
  end
  local function bind(o)
   o.reel=id;write(o,'reel')
   schedule(o.t,id>0 and o.enabled and o.crosstalk and not o.localBleed)
  end
  bind(s)
  for _,o in ipairs(others)do bind(o)end
 end
 local function moveLast(s)
  local last=R.TrackFX_GetCount(s.t)-1
  if s.fx and s.fx<last then R.TrackFX_CopyToTrack(s.t,s.fx,s.t,last,true);s.fx=M.find(s.t) end
 end
 function M.knobDefault(s,k)
  if k=='wow' then return motion[s.machine]end
  if k=='flutter' then return motion[s.machine]/2 end
  return M.defaults[k]
 end
 -- Check changed projects in batches, including hidden and bypassed strips.
 -- New followers join an already configured master bypassed. Never scan
 -- or insert on the master itself.
 local syncFollowers
 local scan={}
 function M.maintain(project,tracks)
  local now=R.time_precise()
  if scan.project~=project then scan={project=project}end
  if now<(scan.due or 0)then return end
  scan.due=now+.10
  if R.GetPlayStateEx(project)&4~=0 then return end
  local revision=R.GetProjectStateChangeCount(project)
  if not scan.cursor then
   if scan.revision==revision then return end
   scan.cursor=0;scan.revision=revision
  end
  local count=R.CountTracks(project)
  if scan.tracks~=tracks or count~=scan.count then
   scan.tracks=tracks;scan.count=count
   syncFollowers(scan,tracks,count)
  end
  for i=scan.cursor,math.min(count,scan.cursor+8)-1 do
   local t=tracks and tracks[i+1] or R.GetTrack(project,i)
   if R.TrackFX_GetCount(t)>1 then
    -- instantiate=0 is a lookup only. Verify identity before moving.
    local found=R.TrackFX_AddByName(t,'JS: '..path,false,0)
    if found and found<0 and M.nativeAvailable() then
     found=R.TrackFX_AddByName(t,engines.native,false,0)
    end
    local f=found and found>=0 and found<R.TrackFX_GetCount(t)-1 and M.find(t)
    if f and f<R.TrackFX_GetCount(t)-1 then
     local _,excluded=R.GetSetMediaTrackInfo_String(t,exclusionKey,'',false)
     if excluded~='1' then
      local s=M.state(R.GetTrackGUID(t),t)
      s.fx=f;moveLast(s);s.next=nil;s.revision=s.revision+1
     end
    end
   end
  end
  scan.cursor=scan.cursor+8
  if scan.cursor>=count then scan.cursor=nil end
 end
 -- The master is a controller only. Group 1 contains the project reels.
 local masterKey='P_EXT:EhrinStageMixer.tapeMachine'
 local function configured()
  if not R.GetMasterTrack then return end
  local _,id=R.GetSetMediaTrackInfo_String(R.GetMasterTrack(0),masterKey,'',false)
  return tonumber(id)
 end
 M.configured=configured
 local function current(t)
  local s=M.state(R.GetTrackGUID(t),t)
  refresh(s,M.find(t))
  return s
 end
 local function insert(s)
  if R.GetMasterTrack and s.t==R.GetMasterTrack(0)then return false end
  if s.fx then return true end
  local f=R.TrackFX_AddByName(s.t,engines[M.engine()],false,-1)
  if f<0 then return false end
  s.fx=f;R.TrackFX_SetEnabled(s.t,f,false)
  if s.follow then choose(s,true)end
  if kind(s.t,f)=='native' then s.initial=snapshot(s.t,f) end
  for _,k in ipairs(params)do write(s,k)end
  write(s,'economy');write(s,'localBleed')
  write(s,'dbxMask')
  if M.portable(s.machine)then for _,k in ipairs(portableKeys)do write(s,k)end end
  if s.initial then
   local p=s.initial;s.initial=nil
   if not loadNative(s.t,f,p)then R.TrackFX_Delete(s.t,f);s.fx=nil;return false end
  end
  return true
 end
 local function enable(s,on)
  if s.excluded then return true end
  if on and not insert(s) then return false end
  if s.fx then
   if on then moveLast(s)end
   R.TrackFX_SetEnabled(s.t,s.fx,on)
   schedule(s.t,on and s.group>0 and s.crosstalk and not s.localBleed)
  end
  s.enabled=on;s.revision=s.revision+1
  return true
 end
 local function failure()
  R.MB('Console Tape could not be inserted. Check the Tape installation and undo the last action if necessary.','Console Tape',0)
 end
 -- Give extra banks their own bleed rings. Each group already owns 24.
 -- Keep group 1's historical overflow locations for saved sessions.
 local function allocateRings()
  local extra,first={},192
  for i=0,R.CountTracks(0)-1 do
   local t=R.GetTrack(0,i)
   local f=M.find(t)
   if f then
    local group=R.TrackFX_GetParam(t,f,index.group)
    local bank=R.TrackFX_GetParam(t,f,index.bank)
    if group==1 then first=math.max(first,192+bank)
    elseif group>1 and bank>0 then
     local width=M.tracks[1+R.TrackFX_GetParam(t,f,index.machine)]
     if width and bank+width>24 then
      extra[group]=extra[group] or {}
      local b=extra[group][bank] or {width=width}
      extra[group][bank]=b
      b[#b+1]={t,f}
     end
    end
   end
  end
  for group=2,8 do
   local banks=extra[group]
   if banks then
    local order={}
    for offset in pairs(banks)do order[#order+1]=offset end
    table.sort(order)
    for _,offset in ipairs(order)do
     local b=banks[offset]
     for _,item in ipairs(b)do
      local start=math.min(first,340)
      if R.TrackFX_GetParam(item[1],item[2],index.ring)~=start then
       R.TrackFX_SetParam(item[1],item[2],index.ring,start)
      end
     end
     first=first+b.width
    end
   end
  end
 end
 local function bankPreset(s)
  return {nr=s.nr,dbxMask=s.dbxMask,monitor=s.monitor,input=s.input,output=s.output}
 end
 local function applyBank(s,machine,preset)
  for k,v in pairs(preset)do
   if M.scope(machine,k)=='bank' and s[k]~=v then s[k]=v;write(s,k)end
  end
 end
 -- Preserve the prefix and all per-channel electronics. A pair never
 -- straddles two banks. A bank's monitor/NR switches stay with that bank.
 local function resizeStrip(s,stereo)
  local width=M.tracks[s.machine]
  local tail,banks={},{}
  local cursor,found=0,false
  for i=0,R.CountTracks(0)-1 do
   local t=R.GetTrack(0,i)
   local f=M.find(t)
   if f and R.TrackFX_GetParam(t,f,index.group)==s.group then
    local o=current(t)
    if not o.excluded then
     banks[o.bank]=banks[o.bank] or bankPreset(o)
     if t==s.t then found=true end
     if found then tail[#tail+1]=o
     else cursor=math.max(cursor,o.bank+o.track+(o.stereo and 1 or 0))end
    end
   end
  end
  if not found or s.stereo==stereo then return end
  for i,o in ipairs(tail)do
   local pair=o.stereo
   if i==1 then pair=stereo end
   if pair and cursor%width==width-1 then cursor=cursor+1 end
   local bank=cursor-cursor%width
   local slot=cursor%width+1
   if o.bank~=bank or o.track~=slot or o.stereo~=pair then
    if o.bank~=bank then
     banks[bank]=banks[bank] or bankPreset(o)
     applyBank(o,s.machine,banks[bank])
     o.bank=bank;write(o,'bank')
    end
    if o.track~=slot then o.track=slot;write(o,'track')end
    if o.stereo~=pair then o.stereo=pair;write(o,'stereo');rememberStereo(o)end
    o.revision=o.revision+1
   end
   cursor=cursor+(pair and 2 or 1)
  end
  allocateRings()
 end
 local function assign(machine,group)
  local masterAssignment=group==nil
  group=group or 1
  local list,source,banks={},nil,{}
  for i=0,R.CountTracks(0)-1 do
   local s=current(R.GetTrack(0,i))
   if not s.excluded and ((masterAssignment and s.follow) or (not masterAssignment and s.group==group))then
    list[#list+1]=s
    if s.group==group and s.fx then
     source=source or s
     if s.machine==machine and not banks[s.bank] then
      banks[s.bank]=bankPreset(s)
     end
    end
   end
  end
  if #list==0 then
   if masterAssignment then R.GetSetMediaTrackInfo_String(R.GetMasterTrack(0),masterKey,tostring(machine),true)end
   return
  end
  local settings={}
  for _,id in ipairs(linked)do settings[id]=(source or M.defaults)[id]end
  if not source or settings.machine~=machine then
   if M.portable(machine)then
    for _,k in ipairs(portableKeys)do settings[k]=M.defaults[k]end
   end
   settings.machine=machine;settings.wow=motion[machine];settings.flutter=motion[machine]/2
  end
  local sameReel=source and source.machine==machine and source.reel>0
  local reel,slot,bank,width=sameReel and source.reel or reelID(),1,0,M.tracks[machine]
  for _,s in ipairs(list)do
   if not insert(s)then failure();return end
   local size=s.stereo and 2 or 1
   if slot+size-1>width then slot=1;bank=bank+width end
   local preset=banks[bank]
   if not preset then
    local same=s.machine==machine
    preset={nr=same and s.nr or 1,dbxMask=same and s.dbxMask or 0,
            monitor=s.monitor,input=s.input,output=s.output}
    banks[bank]=preset
   end
   applyBank(s,machine,preset)
   if s.monitor==2 and not M.sync[machine]then s.monitor=3;write(s,'monitor')end
   s.group=group;s.track=slot;s.bank=bank;s.reel=reel
   if masterAssignment then choose(s,true)end
   for _,id in ipairs(linked)do s[id]=settings[id];write(s,id)end
   for _,id in ipairs({'bank','track','reel','group'})do write(s,id)end
   moveLast(s);schedule(s.t,s.enabled and s.crosstalk and not s.localBleed)
   s.revision=s.revision+1
   slot=slot+size
  end
  allocateRings()
  if masterAssignment then
   R.GetSetMediaTrackInfo_String(R.GetMasterTrack(0),masterKey,tostring(machine),true)
  end
 end
 local controller
 -- The old and new effects have different GUIDs. Reject automation and
 -- parameter modulation rather than silently detaching it from the source.
 function M.switchEngine(destination)
  if R.GetPlayStateEx(0)~=0 then return false,'Stop playback before switching Tape engines.' end
  if not engines[destination] or (destination=='native' and not M.nativeAvailable())then
   return false,'Console Tape Native is unavailable. Check the CLAP scan in REAPER.'
  end
  local jobs={}
  for n=0,R.CountTracks(0)-1 do
   local t=R.GetTrack(0,n)
   local found=false
   for i=0,R.TrackFX_GetCount(t)-1 do
    local src=kind(t,i)
    if src then
     if found then return false,'Track '..(n+1)..' has more than one Tape instance.' end
     found=true
     if src~=destination then
      if R.TrackFX_GetOffline(t,i) or R.TrackFX_GetNumParams(t,i)~=43 then
       return false,'Check the offline or outdated Tape instance on track '..(n+1)..'.'
      end
      for k=0,42 do
       if R.GetFXEnvelope(t,i,k,false)then
        return false,'Tape automation on track '..(n+1)..' needs the original engine.'
       end
       for _,option in ipairs({'plink.active','lfo.active','acs.active','learn.midi1','learn.osc'})do
        local _,v=R.TrackFX_GetNamedConfigParm(t,i,'param.'..k..'.'..option)
        if v and v~='' and v~='0' then
         return false,'Tape modulation or MIDI learn on track '..(n+1)..' needs the original engine.'
        end
       end
      end
      jobs[#jobs+1]={t=t,old=i,enabled=R.TrackFX_GetEnabled(t,i)}
     end
    end
   end
  end
  R.Undo_BeginBlock2(0)
  R.PreventUIRefresh(1)
  local ok,err=pcall(function()
   -- Stage every replacement bypassed before removing any original.
   for _,j in ipairs(jobs)do
    local t,old=j.t,j.old
    local new=R.TrackFX_AddByName(t,engines[destination],false,-1)
    assert(new>=0,'Could not load '..engines[destination])
    j.new=new
    R.TrackFX_SetEnabled(t,new,false)

    assert(kind(t,new)==destination and R.TrackFX_GetNumParams(t,new)==43,'Incompatible Tape version')
    local values=snapshot(t,old)
    if destination=='native' then
     assert(loadNative(t,new,values),'Could not verify native Tape state')
    else
     for k=0,39 do
      if k~=24 and (k<35 or k>37)then
       assert(R.TrackFX_SetParam(t,new,k,values[k+1]),'Could not copy Tape parameter '..k)
       assert(math.abs(R.TrackFX_GetParam(t,new,k)-values[k+1])<.00001,'Mismatch copying Tape parameter '..k)
      end
     end
    end
    for output=0,1 do
     for pin=0,2-output do
      for _,offset in ipairs({0,0x1000000})do
       local lo,hi=R.TrackFX_GetPinMappings(t,old,output,pin+offset)
       R.TrackFX_SetPinMappings(t,new,output,pin+offset,lo,hi)
      end
     end
    end
    for k=41,42 do assert(R.TrackFX_SetParam(t,new,k,(R.TrackFX_GetParam(t,old,k)))) end
   end
   for _,j in ipairs(jobs)do
    assert(R.TrackFX_Delete(j.t,j.old),'Could not replace Tape')
    j.committed=true
    local pos=j.new-1
    if pos~=j.old then R.TrackFX_CopyToTrack(j.t,pos,j.t,j.old,true) end
    R.TrackFX_SetEnabled(j.t,j.old,j.enabled)
    assert(kind(j.t,j.old)==destination,'Could not restore the FX chain position')
   end
   R.GetSetMediaTrackInfo_String(R.GetMasterTrack(0),engineKey,destination,true)
  end)
  local rollback=false
  if not ok then
   for _,j in ipairs(jobs)do
    if j.committed then rollback=true
    elseif j.new then R.TrackFX_Delete(j.t,j.new) end
   end
  end
  R.PreventUIRefresh(-1)
  R.Undo_EndBlock2(0,'Switch Console Tape Engine',-1)
  if rollback then R.Undo_DoUndo2(0) end
  for _,s in pairs(states)do s.next=nil;s.revision=s.revision+1 end
  if controller then controller.next=nil;controller.revision=controller.revision+1 end
  return ok,err
 end
 syncFollowers=function(scan,tracks,count)
  local machine=configured()
  if not machine then scan.known=nil;return end
  local known,added={},false
  for i=1,count do
   local t=tracks and tracks[i] or R.GetTrack(0,i-1)
   local guid=R.GetTrackGUID(t)
   known[guid]=true
   if not added and (not scan.known or not scan.known[guid])then
    local _,choice=R.GetSetMediaTrackInfo_String(t,choiceKey,'',false)
    if choice=='' or choice=='master' then
     local s=current(t)
     if s.follow and (not s.fx or s.group~=1 or s.machine~=machine or scan.known)then added=true end
    end
   end
  end
  scan.known=known
  if added then
   assign(machine)
   if controller then controller.next=nil end
  end
 end
 function M.controller(t)
  local s=controller
  local now=R.time_precise()
  if s and s.t==t and s.next and now<s.next then return s end
  local id=configured()
  local leader,count,on,banks=nil,0,0,0
  local mixed={}
  if id then
   for i=0,R.CountTracks(0)-1 do
    local track=R.GetTrack(0,i)
    local f=M.find(track)
    if f and R.TrackFX_GetParam(track,f,index.group)==1 then
     if not leader then leader=current(track)
     else
      for _,k in ipairs(channel)do
       if not mixed[k] then
        local raw=R.TrackFX_GetParam(track,f,index[k])
        if k=='monitor' and raw==1 and not M.sync[leader.machine]then raw=2 end
        if math.abs(raw-value(leader,k))>0.00001 then mixed[k]=true end
       end
      end
     end
     count=count+1
     if R.TrackFX_GetEnabled(track,f)then on=on+1 end
     banks=math.max(banks,1+R.TrackFX_GetParam(track,f,index.bank)//M.tracks[leader.machine])
    end
   end
  end
  s=s or setmetatable({master=true},{__index=M.defaults})
  local changed=false
  local function update(k,v)if s[k]~=v then changed=true;s[k]=v end end
  for _,k in ipairs(linked)do update(k,(leader or M.defaults)[k])end
  for _,k in ipairs(channel)do
   update(k,(leader or M.defaults)[k])
   if mixed[k]~=(s.mixed or {})[k]then changed=true end
  end
  s.mixed=mixed
  update('configured',id)
  update('machine',id or 1)
  update('t',t);update('count',count);update('on',on);update('banks',banks)
  update('group',1);update('enabled',count>0 and count==on)
  if changed then s.revision=s.revision+1 end
  s.next=now+.25;controller=s
  return s
 end
 -- Adjust the linked trim separately for each channel, even on master edits.
 local function adjust(s,k,v)
  if k=='monitor' and v==2 and not M.sync[s.machine]then v=3 end
  if k=='nr' then
   s.dbxMask=0;write(s,'dbxMask')
   if models[s.machine]=='244' then v=1 end
  elseif k=='dbxMask' then
   s.nr=1;write(s,'nr')
  elseif (k=='input' or k=='output') and s.link then
   local id=k=='input' and 'output' or 'input'
   s[id]=math.max(-12,math.min(12,s[id]+s[k]-v));write(s,id)
  end
  s[k]=v;write(s,k);s.revision=s.revision+1
 end
 local function control(s,k,v)
  if k=='machine' then assign(v);return end
  if s.count==0 then
   if not configured() and k~='enabled' then R.MB('Choose a machine first.','Console Tape',0);return end
   assign(s.machine)
  end
  for i=0,R.CountTracks(0)-1 do
   local t=R.GetTrack(0,i)
   local f=M.find(t)
   if f and R.TrackFX_GetParam(t,f,index.group)==1 then
    local member=current(t)
    if k=='enabled' then enable(member,v)
    elseif common[k]then M.set(member,k,v);return
    else adjust(member,k,v)end
   end
  end
 end
 function M.set(s,k,v)
  if not R.ValidatePtr2(0,s.t,'MediaTrack*') then return end
  if controller then controller.next=nil;controller.revision=controller.revision+1 end
  s.revision=s.revision+1
  if k=='page' then
   -- New strips inherit the Console page. Refresh cached strips too.
   M.defaults.page=v
   for _,strip in pairs(states)do
    if strip~=s then strip.revision=strip.revision+1 end
   end
   return
  end
  if s.master then control(s,k,v);return end
  if R.GetMasterTrack and s.t==R.GetMasterTrack(0)then return end
  local f=M.find(s.t);s.fx=f
  if k=='exclude' then
   refresh(s,f)
   local masterID=configured()
   local follow=s.group==1 and masterID
   if f and not R.TrackFX_Delete(s.t,f)then
    R.MB('Could not remove Console Tape.','Console Tape',0);return
   end
   schedule(s.t,false)
   rememberStereo(s)
   exclusion(s,true)
   s.fx=nil;s.group=0;s.bank=0;s.reel=0;s.enabled=false;s.track=1
   if follow then assign(masterID)end
   return
  end
  if s.excluded then
   if k~='group' and k~='follow' then return end
   exclusion(s,false)
  end
  if k=='follow' or (k=='group' and v==1)then
   if s.follow and s.group==1 and configured()==s.machine then return end
   if s.group>1 then M.set(s,'group',0)end
   choose(s,true)
   if configured()then assign(configured())end
   return
  end
  if k=='enabled' and configured() and s.follow and s.group~=1 then
   assign(configured())
  end
  if k=='machine' and s.follow then
   -- Picking even the current profile explicitly makes this strip local.
   M.set(s,'group',0)
  end
  if k=='enabled' then
   if R.IsTrackSelected and R.IsTrackSelected(s.t) and R.CountSelectedTracks(0)>1 then
    for i=0,R.CountSelectedTracks(0)-1 do
     if not enable(current(R.GetSelectedTrack(0,i)),v) then failure();return end
    end
   elseif not enable(s,v)then failure();return end
   return
  end
  if k=='stereo' and f then
   refresh(s,f)
   if s.group>0 then resizeStrip(s,v);return end
  end
  if k=='machine' and s.group>1 then assign(v,s.group);return end
  if k=='group' and v>0 and not f then
   if not insert(s)then failure();return end
   f=s.fx
  end
  if k=='group' and v~=s.group then s.bank=0 end
  if not common[k] and k~='track' and k~='stereo' and k~='group' then
   adjust(s,k,v)
   if M.scope(s.machine,k,v)=='bank' then
    for _,other in ipairs(members(s))do
     if other.bank==s.bank then adjust(other,k,v)end
    end
   end
   return
  end
  local prev=s[k];s[k]=v
  local others=(common[k] or k=='track' or k=='stereo' or k=='group') and members(s) or {}
  if k=='group' and others[1] then
   for _,id in ipairs(linked)do s[id]=others[1][id] end
  end
  if k=='machine' or k=='group' or k=='track' or k=='stereo' then
   local max=M.tracks[s.machine];local used={}
   for _,o in ipairs(others)do
    if o.bank==s.bank then used[o.track]=true;if o.stereo then used[o.track+1]=true end end
   end
   local function free(i)return i>=1 and i<=max and not used[i] and (not s.stereo or (i<max and not used[i+1]))end
   local slot=s.track
   if k=='group' or k=='machine' or (k=='stereo' and v) then
    if not free(slot) then for i=1,max do if free(i) then slot=i;break end end end
   end
   local overflow=false
   for i in pairs(used)do if i>max then overflow=true end end
   if k=='group' and v>0 and not free(slot) and v~=prev then
    for bank=1,#others+1 do
     s.bank=bank*max;used={}
     for _,o in ipairs(others)do
      if o.bank==s.bank then used[o.track]=true;if o.stereo then used[o.track+1]=true end end
     end
     for i=1,max do if free(i)then slot=i;break end end
     if free(slot)then break end
    end
   end
   if not free(slot) or overflow then
    s[k]=prev;refresh(s,f);R.MB('Choose a free track or a machine with more tracks.','Console Tape',0);return
   end
   if k=='group' and prev~=v then s.reel=0 end
   write(s,'bank')
   s.track=slot;write(s,'track')
   if k=='machine' then
    if M.portable(v)then
     for _,k in ipairs(portableKeys)do s[k]=M.defaults[k]end
    end
    s.wow=motion[v];s.flutter=motion[v]/2;adjust(s,'nr',1)
   elseif k=='group' and v>0 then
    for _,o in ipairs(others)do
     if o.bank==s.bank then
      for _,id in ipairs(channel)do
       if M.scope(s.machine,id)=='bank' then s[id]=o[id];write(s,id)end
      end
      break
     end
    end
   end
   if s.monitor==2 and not M.sync[s.machine]then adjust(s,'monitor',3)end
   for _,id in ipairs(linked)do write(s,id)end
  end
  write(s,k)
  if k=='machine' or k=='group' then choose(s,false)end
  if k=='stereo' then rememberStereo(s)end
  if common[k] then
   for _,o in ipairs(others)do
    o[k]=s[k];write(o,k)
    o.revision=o.revision+1
   end
  end
  if k=='group' then allocateRings()end
  if k=='group' or ((k=='crosstalk' or k=='localBleed') and s.group>0) then route(s,others)end
  if k=='group' and prev==1 and configured()then assign(configured())end
 end
 return M
end
