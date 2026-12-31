-- Tape machine controls. Changing pages never inserts an effect.
return function(dir,R,nativeFX)
 local M=dofile(dir..'tape_engine.lua')(R)
 M.vintage=dofile(dir..'vintage_tape.lua')(dir,M)
 local atlas,loaded=991,false

 local machines=M.labels
 local sections={
    {'Open Reel',{1},{2},{3},{4},{5,13},{6,18},{7,14}},
    {'Cassette',{8,16,17},{9},{12},{19,20,21,22}},
    {'Portastudio',{10},{11,15}}}
 local variants={}
 for _,section in ipairs(sections)do
  for n=2,#section do
   local ids=section[n]
   if #ids>1 then for _,id in ipairs(ids)do variants[id]=ids end end
  end
 end
 local function profileLabel(i)
  return M.speeds[i]..' IPS  /  '..M.stocks[i]
 end
 local black={9,10,11}
 function M.draw(s,x,y,z,rect,text,hit,grad,line,disc,back,tint,setfont)
  local function art(a,b,w,h,u,v,dw,dh)
   if not loaded then
    loaded=gfx.loadimg(atlas,dir..'classic/Tape-UI.png')>=0
   end
   if not loaded then return end
   gfx.mode=0;gfx.a=1
   gfx.blit(atlas,1,0,a*2,b*2,w*2,h*2,x+u*z,y+v*z,(dw or w)*z,(dh or h)*z)
  end
  local following=s.follow and not s.master
  local function set(k,v)
   M.set(s,k,v)
  end
  local function target(id,label,a,b,w,h,fn)
   hit({key=id=='console' and 'viewTape' or 'tape_'..id,kind='button',navigation=id=='console' or id=='trims' or id=='deckControls' or id:match('^page') or (not s.master and not s.fx and id~='enabled' and id~='assign' and id~='machine' and id~='profile'),tooltip=true,label=label,
    help=label,click=fn},a,b,w,h)
  end
  local profiles=not following and (not s.master or s.configured) and variants[s.machine]
  local function profileMenu()
   local rows={}
   for i,id in ipairs(profiles)do
    rows[i]=(id==s.machine and '!' or '')..profileLabel(id)
   end
   gfx.x,gfx.y=gfx.mouse_x,gfx.mouse_y
   local id=profiles[gfx.showmenu(table.concat(rows,'|'))]
   if id and id~=s.machine then set('machine',id)end
  end
  local function profileTarget(a,b,w,h,color)
   if not profiles then return end
   for i=0,3 do rect(a+w-12+i,b+h/2-2+i,8-2*i,1,color)end
   target('profile','Select '..machines[s.machine]..' Profile',a,b,w,h,profileMenu)
  end
  local function machineMenu()
   local rows,ids={},{}
   if not s.master then
    rows[1]=(following and '!' or '')..'Follow Master';ids[1]=-1
   end
   -- Submenu titles do not consume a gfx.showmenu result. Disabled
   -- category rows do. Keep leaf IDs aligned with the original profiles.
   local current=not following and (not s.master or s.configured) and s.machine
   for _,section in ipairs(sections)do
    rows[#rows+1]='#'..section[1];ids[#ids+1]=0
    for n=2,#section do
     local profiles=section[n]
     local model=machines[profiles[1]]
     local nested=#profiles>1
     if nested then rows[#rows+1]='>'..model end
     for j,i in ipairs(profiles)do
      local label=nested and profileLabel(i) or model
      rows[#rows+1]=(nested and j==#profiles and '<' or '')..(current==i and '!' or '')..label
      ids[#ids+1]=i
     end
    end
   end
   if s.machine==1 and not s.physical and (s.fx or (s.master and s.configured)) then
    rows[#rows+1]=(s.economy and '!' or '')..'A800 Economy'
    ids[#ids+1]=-2
   end
   if s.fx or (s.master and s.configured) then
    rows[#rows+1]=(s.localBleed and '!' or '')..'Stereo Bleed Only'
    ids[#ids+1]=-3
   end
   if s.master and M.nativeAvailable() and M.jsfxAvailable() then
    local engine=M.engine()
    rows[#rows+1]='#Project Tape Engine';ids[#ids+1]=0
    rows[#rows+1]=(engine=='native' and '!' or '')..'Native C++';ids[#ids+1]=-4
    rows[#rows+1]=(engine=='jsfx' and '!' or '')..'JSFX';ids[#ids+1]=-5
   end
   if s.master and nativeFX and nativeFX.menu(rows) then
    ids[#ids+1]=-6;ids[#ids+1]=-7
   end
   gfx.x,gfx.y=gfx.mouse_x,gfx.mouse_y
   local id=ids[gfx.showmenu(table.concat(rows,'|'))]
   if id==-6 or id==-7 then nativeFX.choose(id==-6)
   elseif id==-4 or id==-5 then
    local ok,err=M.switchEngine(id==-4 and 'native' or 'jsfx')
    if not ok then R.MB(tostring(err),'Console Tape',0) end
   elseif id==-3 then set('localBleed',not s.localBleed)
   elseif id==-2 then set('economy',not s.economy)
   elseif id==-1 then set('follow',true)
   elseif id and id>0 then set('machine',id)end
  end
  local function nr(b,draw)
   local m=s.machine
   if m==10 then return draw('dbx','Always On')end
   local studio=m==7 or m==14
   local porta=m==11 or m==15
   local dolby=m==8 or m==9 or m==12 or m==16 or m==17
   if not studio and not porta and not dolby then return end
   local opts={{'Auto','nr',1},{'Off','nr',2}}
   if dolby then
    opts[3]={'Dolby B','nr',4};opts[4]={'Dolby C','nr',5}
   else
    opts[3]={'All On','nr',3}
    if studio then
     opts[4]={'1-4','dbxMask',15};opts[5]={'5-8','dbxMask',240}
     opts[6]={'1-7','dbxMask',127};opts[7]={'5-7','dbxMask',112}
    else opts[4]={'Tracks 1-3','dbxMask',7}end
   end
   local mixed=s.mixed and (s.mixed.nr or s.mixed.dbxMask)
   local active=s.dbxMask>0 and 'dbxMask' or 'nr'
   local choices,label={},'Auto'
   for i,opt in ipairs(opts)do
    local selected=not mixed and active==opt[2] and s[active]==opt[3]
    if selected then label=opt[1]end
    choices[i]=(selected and '!' or '')..opt[1]
   end
   local function selectNR()
    gfx.x,gfx.y=gfx.mouse_x,gfx.mouse_y
    local opt=opts[gfx.showmenu(table.concat(choices,'|'))]
    if opt then set(opt[2],opt[3])end
   end
   local kind=dolby and 'Dolby' or 'dbx'
   label=mixed and 'Mixed' or label
   return draw(kind,label,selectNR)
  end
  local function assignment()
   local choices={(not s.excluded and not following and s.group==0 and '!' or '')..'Independent'}
   choices[2]=(following and '!' or '')..'Follow Master'
   for i=2,8 do choices[i+1]=(s.group==i and '!' or '')..'Shared '..i end
   gfx.x,gfx.y=gfx.mouse_x,gfx.mouse_y
   choices[10]=(s.excluded and '!' or '')..'Exclude'
   local n=gfx.showmenu(table.concat(choices,'|'))
   if n==10 then
    if not s.excluded then set('exclude',true)end
   elseif n>0 then set('group',n-1)end
  end
   return M.vintage.draw(s,x,y,z,rect,text,hit,grad,line,disc,art,target,machineMenu,profileTarget,assignment,nr,back,tint,setfont)
 end
 local scale={-20,-10,-7,-5,-3,-1,0,2,3}
 -- Each track can render a different distance ahead of the speakers.
 -- Keep the two timestamped taps in a bounded per-strip history. Select
 -- by project time, so changing device latency or play rate needs no trim.
 local function audibleVU(s,reading)
  local cursor=R.GetPlayPositionEx(0)
  local now=R.time_precise()
  local q=s.vuHistory
  if not q or q.fx~=s.fx or q.machine~=s.machine or now-q.time>1
     or cursor-q.cursor>math.max(.25,5*(now-q.time)) then
   q={fx=s.fx,machine=s.machine,head=0,stamps={},levels={}}
   s.vuHistory=q
  end
  -- Sample at the midpoint of the displayed frame. Don't advance while
  -- REAPER holds the cursor still to prime its output buffers.
  local horizon=cursor+math.min(.016,math.max(0,cursor-(q.cursor or cursor))*.5)
  q.time,q.cursor=now,cursor
  local stamp=R.TrackFX_GetParam(s.t,s.fx,35)
  if stamp~=q.last then
   q.last=stamp
   local i=q.head
   q.stamps[i]=R.TrackFX_GetParam(s.t,s.fx,36)
   q.levels[i]=R.TrackFX_GetParam(s.t,s.fx,37)
   q.stamps[i+1],q.levels[i+1]=stamp,reading
   q.head=(i+2)%256
  end
  local latest,value=cursor-1,-90
  for j=1,256 do
   local i=(q.head-j)%256
   local p=q.stamps[i]
   if not p then break end
   if p<=horizon and p>latest then
    latest,value=p,q.levels[i]
    -- A loop can wrap in the FX before the audible cursor wraps.
    if j%2==1 and cursor-p<.05 then break end
   end
  end
  return value
 end
 -- Two cascaded 50 ms lags give the pointer inertia without overshoot.
 -- Integrate in dial space using actual elapsed time, including slow frames.
 local function needle(s,target)
  local now=R.time_precise()
  local dt=now-(s.needleTime or now)
  s.needleTime=now
  if not s.needle or dt<0 or dt>1 then
   s.needleDrive,s.needle=target,target
  else
   local t=dt/.05
   local decay=math.exp(-t)
   local offset=s.needleDrive-target
   s.needleDrive=target+offset*decay
   s.needle=target+(s.needle-target+t*offset)*decay
   if math.abs(s.needle-target)<.002 and math.abs(s.needleDrive-target)<.002 then
    s.needleDrive,s.needle=target,target
   end
  end
  return s.needle
 end
 function M.live(s,line,rect,text,l,r)
  if s.excluded then s.vuHistory=nil;return end
  if s.master then
   local time=R.GetPlayStateEx(0)&1~=0 and R.GetPlayPositionEx and R.GetPlayPositionEx(0) or 0
   rect(61,524,138,44,black)
   text(('%02d:%02d.%d'):format(math.floor(time/60)%100,math.floor(time)%60,math.floor(time*10)%10),130,546,128,30,{250,235,213},true)
   return
  end
  local peak=math.max(l,r)
  local vu=peak+18
  local params=s.enabled and s.fx and R.TrackFX_GetNumParams(s.t,s.fx) or 0
  if params>=28 then
   -- Prefer this strip's calibrated Tape output. A suspended effect can
   -- leave its meter at the floor while the track still passes signal.
   local reading=R.TrackFX_GetParam(s.t,s.fx,24)
   local playing=R.GetPlayStateEx(0)&1~=0
   -- REAPER appends three host parameters after the JSFX sliders.
   if playing and params>=41 and R.GetPlayPositionEx then
    vu=audibleVU(s,reading)
   else
    s.vuHistory=nil
    if reading and reading>-90 then vu=reading end
    if peak<-85 and not playing then vu=-90 end
   end
  else s.vuHistory=nil end
  local n=0
  for i=1,8 do n=n+math.min(1,math.max(0,(vu-scale[i])/(scale[i+1]-scale[i]))) end
  local a=-.88+1.76*needle(s,n)/8
   line(100,218,100+78*math.sin(a),218-78*math.cos(a),{37,20,13})
   rect(90,215,20,5,{48,33,21})
 end
 return M
end
