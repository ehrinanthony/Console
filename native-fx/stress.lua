-- Portable Dummy Audio only. First pair feeds the next silent stereo pair.
-- Its next neighbor should remain silent (no regeneration).
local R=reaper
local home=debug.getinfo(1,'S').source:sub(2):match('^(.*[/\\])')..'../.cache/'
assert(R.GetResourcePath():find('Console%-REAPER%-Test') and R.CountTracks(0)==0)
R.Main_SaveProjectEx(0,home.."blank-native.rpp",0)
local f=assert(io.open(home..'native-fxstress.log','w'))
local function log(...)f:write(table.concat({...},' '),'\n');f:flush()end
local function finish()
 f:close()
 R.Main_SaveProjectEx(0,home..'native-fxstress.rpp',0)
 R.Main_openProject("noprompt:"..home.."blank-native.rpp")
 R.Main_OnCommand(40004,0)
end
local function fx(t,name)
 local i=R.TrackFX_AddByName(t,name,false,-1)
 assert(i>=0,name)
 return i
end
local function probe(t,name)return fx(t,'JS: ConsoleNativeTest/'..name..'.jsfx')end
local room
local master=R.GetMasterTrack(0)
local rows={'ET','ET','AGT','AGT','T','ET','AGT','ET','ET','AGT','AGT','AGT','ET','AGT','AGT','T','T','T','AT','ET','T','T','T','ET','T','E','T','T','T','T','T','T','E'}
local stereo={[1]=1,[2]=1,[6]=1,[8]=1,[9]=1,[13]=1,[16]=1,[18]=1,[19]=1,[20]=1,[24]=1}
local names={A='custom_gain_80',G='custom_filters_Gate_Exp',E='custom_eq_7-Band_Parametric_EQ'}
R.gmem_attach('NativeTapeTest')
local tapes={}
local G,L,S,link,src,receiver
local M=dofile(home..'../Package/Scripts/Ehrin Stage Mixer/native_fx.lua')(R)
local function add(t,stem)
 local i=M.add(t,'JS: Ehrin/'..stem..'.jsfx',false,-1)
 assert(i>=0 and select(2,R.TrackFX_GetNamedConfigParm(t,i,'fx_ident'))=='com.ehrin.console.fx.'..stem,stem)
 return i
end
local function setup()
 assert(M.switch(true))
 local bank,slot=0,1
 for n,row in ipairs(rows)do
  R.InsertTrackAtIndex(n-1,false)
  local t=R.GetTrack(0,n-1)
  R.SetMediaTrackInfo_Value(t,'I_PERFFLAGS',2)
  local item=R.AddMediaItemToTrack(t)
  R.SetMediaItemInfo_Value(item,'D_LENGTH',120)
  local gen=probe(t,'tone')
  R.TrackFX_SetParam(t,gen,1,n)
  R.TrackFX_SetParam(t,gen,0,stereo[n] or 0)
  for key in row:gmatch('.') do
   if key=='T' then
    if slot+(stereo[n] or 0)>24 then slot=1;bank=bank+24 end
    local id=fx(t,'CLAP: Console Tape Native')
    assert(R.TrackFX_GetNumParams(t,id)==43)
    for k,v in pairs({[5]=1.74,[11]=1,[18]=1,[19]=slot,[20]=stereo[n] or 0,[22]=1.3,[26]=6123000,[27]=bank})do
     assert(R.TrackFX_SetParam(t,id,k-1,v))
    end
    slot=slot+1+(stereo[n] or 0)
    tapes[#tapes+1]={t,id}
    if n==2 or n==3 then R.TrackFX_SetParam(t,probe(t,'monitor'),0,n)end
   else add(t,names[key])end
  end
 end
 assert(#tapes==31)
 receiver=R.GetTrack(0,3);src=R.GetTrack(0,4)
 link=add(receiver,'custom_comp_4000')
 local send=add(src,'custom_comp_4000')
 for _,v in ipairs{{src,send,100},{receiver,link,101}}do
  for k,value in pairs({[1]=8,[2]=-20,[14]=v[3]})do M.set(v[1],v[2],k,value)end
 end
 S=add(src,'custom_eq_901_II')
 M.set(src,S,34,1)
 room=add(master,'Roominator')
 G=add(master,'custom_comp_G-Bus')
 M.set(master,G,16,-8)
 L=add(master,'custom_comp_True_Peak_Limit')
 M.set(master,L,0,-20)
 M.set(master,L,1,-1)
 probe(master,'clock')
end
local start,pass=0,0
local success=true
local function launch()
 pass=pass+1
 if pass==4 then log(success and 'done' or 'FAILED');finish();return end

 if pass>1 then for _,id in ipairs({room,G,L})do R.TrackFX_Show(master,id,pass==2 and 3 or 2) end end
 R.SetEditCurPos(0,false,false)
 R.OnPlayButton();start=R.time_precise()
 local function collect()
  local elapsed=R.time_precise()-start
  if elapsed<7 then R.defer(collect);return end
  local open=0
  for _,id in ipairs({room,G,L}) do if R.TrackFX_GetFloatingWindow(master,id) then open=open+1 end end
  log('floating editors',open)
  success=success and open==(pass==2 and 3 or 0)
  local n=math.floor(R.gmem_read(0))
  local a,late={},0
  for j=math.max(15,n-999),n-1 do
   local x=R.gmem_read(100+j%1000)
   a[#a+1]=x;if x>1.5 then late=late+1 end
  end
  table.sort(a)
  local _,pdc=R.TrackFX_GetNamedConfigParm(tapes[1][1],tapes[1][2],'pdc')
  log('pass',pass,'state',R.GetPlayState(),'blocks',n,'size',R.gmem_read(1),'rate',R.gmem_read(2),'elapsed',elapsed,'position',R.GetPlayPosition(),'p95',a[math.ceil(.95*#a)] or -1,'long',late,'pdc',pdc)
  for i=2,3 do log('track',i,'peak',R.gmem_read(i*10),'quietBlocks',R.gmem_read(i*10+1),'total',R.gmem_read(i*10+2))end
  local max=0
  for k=41,113 do max=math.max(max,(R.TrackFX_GetParam(src,S,k)))end
  log('spectrum',max,'link',R.TrackFX_GetParam(receiver,link,10),'G',R.TrackFX_GetParam(master,G,22),'L',R.TrackFX_GetParam(master,L,7),'peak',R.TrackFX_GetParam(master,L,6),'LUFS',(R.TrackFX_GetParam(master,L,4)))
  success=success and n>100 and R.GetPlayState()==1 and R.gmem_read(21)==0 and R.gmem_read(20)>1e-6
    and R.gmem_read(30)<1e-10 and max>0 and R.TrackFX_GetParam(receiver,link,10)>0
    and R.TrackFX_GetParam(master,G,22)>0 and R.TrackFX_GetParam(master,L,7)>0
    and R.TrackFX_GetParam(master,L,6)<=-1 and R.TrackFX_GetParam(master,L,4)>-100
  R.OnStopButton()
  R.defer(launch)
 end
 R.defer(collect)
end
local ok,err=pcall(setup)
if not ok then log(err);finish() else
 local then_=R.time_precise()
 local function ready()if R.time_precise()-then_>.7 then launch()else R.defer(ready)end end
 R.defer(ready)
end
