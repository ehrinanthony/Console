local R=reaper
local home=debug.getinfo(1,'S').source:sub(2):match('^(.*[/\\])')..'../.cache/'
assert(R.GetResourcePath():find('Console%-REAPER%-Test') and R.CountTracks(0)==0)
R.Main_SaveProjectEx(0,home.."blank-native.rpp",0)
local f=assert(io.open(home..'native-fxpreview.log','w'))
local function log(...)f:write(table.concat({...},' '),'\n');f:flush()end
local function wait(n)coroutine.yield(n)end
local function size(w)
 local ok,x,y,r,b=R.JS_Window_GetClientRect(w)
 assert(ok)
 return r-x,b-y
end
local function save(w,name)
 local width,height=size(w)
 assert(width>100 and height>60)
 local bmp=R.JS_LICE_CreateBitmap(true,width,height)
 local dc=R.JS_LICE_GetDC(bmp)
 local orig=R.JS_GDI_GetClientDC(w)
 R.JS_GDI_Blit(dc,0,0,orig,0,0,width,height)
 R.JS_GDI_ReleaseDC(w,orig)
 R.JS_LICE_WritePNG(home..'panels/'..name..'.png',bmp,false)
 R.JS_LICE_DestroyBitmap(bmp)
 log(name,width,height)
end
local function editor(w)
 local n,ids=R.JS_Window_ListAllChild(w)
 for addr in ids:gmatch('[^,]+') do
  local h=R.JS_Window_HandleFromAddress(addr)
  if R.JS_Window_GetTitle(h)=='Console Editor' then return h end
 end
end
local function click(h,x,y)
 R.JS_WindowMessage_Send(h,'WM_MOUSEMOVE',0,0,x,y)
 R.JS_WindowMessage_Send(h,'WM_LBUTTONDOWN',1,0,x,y)
 R.JS_WindowMessage_Send(h,'WM_LBUTTONUP',0,0,x,y)
end
local function run()
 R.InsertTrackAtIndex(0,false)
 local t=R.GetTrack(0,0)
 local names={}
 for i=0,65535 do
  local ok,name,id=R.EnumInstalledFX(i)
  if not ok then break end
  local stem=id:match('^com%.ehrin%.console%.fx%.(.+)')
  if stem then names[stem]=name end
 end
 R.RecursiveCreateDirectory(home..'panels',0)
 local plan={}
 for stem in pairs(names) do
  local src=assert(io.open(home..'../Package/Effects/Ehrin/'..stem..'.jsfx','rb'))
  if src:read('*a'):find('@gfx',1,true) then plan[#plan+1]=stem end
  src:close()
 end
 table.sort(plan)
 assert(#plan==78)
 for _,stem in ipairs(plan)do
  for _,kind in ipairs({'native','jsfx'})do
   local id=kind=='native' and assert(names[stem]) or 'JS: Ehrin/'..stem..'.jsfx'
   local index=R.TrackFX_AddByName(t,id,false,-1)
   assert(index>=0,id)
   R.TrackFX_Show(t,index,3)
   wait(.12)
   local w=assert(R.TrackFX_GetFloatingWindow(t,index),id)
   local h=w
   if kind=='native' then
    for retry=1,20 do h=editor(w);if h then break end;wait(.1) end
    assert(h,'missing child '..stem)
   end
   local ww,hh=size(h)
   local ok,x,y,r,b=R.JS_Window_GetRect(w)
   R.JS_Window_SetPosition(w,20,20,r-x,b-y)
   wait(.09)
   save(h,stem..'-'..kind)
   if kind=='native' and stem=='custom_comp_True_Peak_Limit' then
    local z=math.min(ww/740,hh/420)
    local function tap(x,y)click(h,math.floor(ww/2+(x-370)*z),math.floor(hh/2+(y-210)*z))end
    tap(118,383);tap(118,383)
    for _,ch in ipairs{45,54,13}do R.JS_WindowMessage_Send(h,'WM_CHAR',ch,0,0,0)end
    wait(.14)
    log('Typed threshold',(R.TrackFX_GetParam(t,index,0)))
    assert(R.TrackFX_GetParam(t,index,0)==-6)
    tap(650,310);wait(.13)
    log('Reset',(R.TrackFX_GetParam(t,index,3)))
    assert(R.TrackFX_GetParam(t,index,3)==1)
   elseif kind=='native' and stem=='custom_comp_G-Bus' then
    local z=math.min(ww/466,(hh-25)/830)
    local x,y=math.floor(ww/2-85*z),math.floor((hh-25)/2+3*z)
    R.JS_WindowMessage_Send(h,'WM_LBUTTONDOWN',1,0,x,y)
    R.JS_WindowMessage_Send(h,'WM_MOUSEMOVE',1,0,x,y-40)
    wait(.09)
    R.JS_WindowMessage_Send(h,'WM_LBUTTONUP',0,0,x,y-40)
    wait(.14)
    log('G Bus drag',(R.TrackFX_GetParam(t,index,16)))
    assert(R.TrackFX_GetParam(t,index,16)>0)
   elseif kind=='native' and stem=='Roominator' then
    local scale=math.min(ww/520,hh/326)
    click(h,math.floor(ww/2+170*scale),math.floor(hh/2-141*scale))
    wait(.15)
    log('Self Destruct',R.TrackFX_GetParam(t,index,4))
    assert(R.TrackFX_GetParam(t,index,4)==1)
    click(h,math.floor(ww/2+170*scale),math.floor(hh/2-141*scale))
    wait(.1)
    assert(R.TrackFX_GetParam(t,index,4)==0)
   end
   if stem=='Roominator' or stem=='custom_comp_True_Peak_Limit' or stem=='custom_comp_G-Bus' then
    for _,screen in ipairs{{1920,1080},{1366,768},{1280,720}}do
     R.JS_Window_SetPosition(w,0,0,screen[1],screen[2])
     wait(.14)
     save(h,stem..'-'..kind..'-'..screen[1]..'x'..screen[2])
    end
   end
   R.TrackFX_Show(t,index,2)
   R.TrackFX_Delete(t,index)
  end
 end
 log('PASS',#plan)
end
local co=coroutine.create(run)
local function step()
 local ok,err=coroutine.resume(co)
 if ok and coroutine.status(co)~='dead' then
  local due=R.time_precise()+err
  local function nextstep()if R.time_precise()<due then R.defer(nextstep)else step()end end
  R.defer(nextstep);return
 end
 if not ok then log(tostring(err))else log('done')end
 f:close()
 R.Main_SaveProjectEx(0,home..'native-fxpreview.rpp',0)
 R.Main_openProject('noprompt:'..home..'blank-native.rpp')
 R.Main_OnCommand(40004,0)
end
step()
