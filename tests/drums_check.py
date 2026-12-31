"""Exercise real Drums callbacks and mode transactions in a mocked REAPER host."""
import runpy,re
from pathlib import Path
root=Path(__file__).resolve().parents[1]
lua=runpy.run_path(str(root/'tests/channel_modes_check.py'))['lua']
specs=lua.table()
for path in [*(root/'Package/Effects/Ehrin').glob('custom_*.jsfx'),*(root/'Package/Effects/Ehrin').glob('return_*.jsfx'),root/'Package/Effects/Ehrin/Tape.jsfx',root/'Package/Effects/Ehrin/Roominator.jsfx']:
    params=lua.table()
    for n,d,lo,hi in re.findall(r'^slider(\d+):([^<]+)<([^,]+),([^,>]+)',path.read_text(),re.M):
        params[int(n)-1]=lua.table_from([float(d),float(lo),float(hi)])
    if path.name=='Roominator.jsfx':assert [params[i][1] for i in range(5)]==[5.66,30,50,24,0]
    specs['Ehrin/'+path.name]=params
lua.globals().specs=specs
source=(root/'Package/Scripts/Ehrin Stage Mixer/Ehrin Stage Mixer.lua').read_text(encoding='utf8')
lua.globals().editor=source[source.index('local function edit_control(h)'):source.index('local function editor_key(key)')]
lua.globals().mouse_handler=source[source.index('local function interact()'):source.index("dofile(dir..'plugin_bypass.lua')")]
lua.globals().faces=source[source.index('local knobSprites,knobSlot'):source.index('local function normalize(v,lo,hi,log)')]
lua.execute("""
R.time_precise=R.time_precise or os.clock
R.GetPlayStateEx=R.GetPlayStateEx or function()return 0 end
function R.SetProjExtState(_,_,k,v)if k=='console_mode' then mode=v end end
local orig=R.TrackFX_GetParam
function R.TrackFX_GetParam(t,i,p)
 local f=t.fx[i+1]
 local data=specs[f.fx_ident]
 if not data then return orig(t,i,p)end
 local s=assert(data[p],f.fx_ident..p)
 return f.params[p] or s[1],s[2],s[3]
end
local function switch(target)
 local j=M.mode_begin(target,0)
 while not M.mode_step(j)do end
 M.mode_finish(j)
end
assert(M.mode_label('Drums')=='Custom')
switch('Drums')
assert(M.view(0,master)=='Drums' and not next(M.drum_fx(master).all))
function R.GetTrackStateChunk(t)return true,'snapshot' end
function R.TrackFX_GetOffline()return false end
for _,t in ipairs({channel,bus})do
 local f=M.drum_fx(t)
 assert(M.drum_ready(t))
 if t==bus then assert(f.busEQ and R.TrackFX_GetEnabled(t,f.busEQ))
 else assert(not next(f.all) and not next(f.models))end
 M.drum_stage(t)
 assert(M.drum_fx(t).busEQ==f.busEQ)
 for _,id in ipairs({'gain_80','filters_Brown','comp_Stressor','eq_550'})do
  local d=M.drum_id('Ehrin/custom_'..id..'.jsfx')
  if t~=bus or d.slot=='comp' or d.slot=='eq' then
   M.custom_select(t,d.slot,d)
   if d.slot=='comp' or d.slot=='eq' then R.TrackFX_SetEnabled(t,M.drum_fx(t)[d.slot],false)end
  end
 end
 f=M.drum_fx(t)
 if t==bus then
   assert(f.busEQ<f.comp and f.comp<f.eq and not f.gain and not f.filters)
  else assert(f.gain<f.filters and f.filters<f.comp and f.comp<f.eq) end
 assert(M.drum_ready(t) and not R.TrackFX_GetEnabled(t,f.comp) and not R.TrackFX_GetEnabled(t,f.eq))
end
local function noop()end
R.Undo_BeginBlock2=noop;R.Undo_EndBlock2=noop
gfx=setmetatable({texth=12,getimgdim=function()return 32,44 end,measurestr=function(s)return #s*6 end},{__index=function()return noop end})
function R.Track_GetPeakInfo()return .5 end
function R.GetToggleCommandState()return 0 end
function R.GetMediaTrackInfo_Value(t,k)return t[k] or 0 end
function R.SetMediaTrackInfo_Value(t,k,v)t[k]=v end
R.TrackList_AdjustWindows=noop;R.TrackList_UpdateAllExternalSurfaces=noop
function M.amp_db(v)return -6 end
function M.meter_read()return {i=-14,m=-12,s=-15,peak=-2}end
function M.color(t)return t==channel and {220,110,70} or {29,90,110}end
function M.input_name()return 'Kick' end
local origin=0
local hits,icons,scale
gfx.loadimg=function(i)return i end
local graphics={R=R,E=M,setfont=noop,customCaps=function(fn)M.custom80cap=fn end}
dofile(dir..'ui80.lua')(graphics)
local art=dofile(dir..'classic_ui.lua')(graphics,dir).art
local ssl=assert(load('local function clamp(v,a,b)return math.max(a,math.min(v,b))end; local function color(c,a)gfx.set(c[1]/255,c[2]/255,c[3]/255,a or 1)end; '..faces..' return draw_knob'))()
local draw=dofile(dir..'drums_ui.lua')({R=R,E=M,art=art,ssl=ssl,lens=dofile(dir..'lenses.lua')(dir),hit=function(h,x,y,w,height)
 assert(x>=origin and y>=0 and x+w<=origin+((M.tapeView() and M.tapeSpan(h.track,h.track==master) or M.drum_width(h.track,h.track==master))+.01)*scale and y+height<=1000.01*scale,h.key)
 if h.kind=='knob' and h.tooltip and h.help then
  assert(utf8.len(h.help) and not h.help:find('Ã',1,true) and not h.help:find('â',1,true),h.help)
  if h.shown and h.help:find('    ',1,true) and h.help:find('•',1,true) then
   assert(h.help:find(' • '..h.shown..'    ',1,true),h.help)
  end
 end
 h.x=x;h.y=y;h.w=w;h.h=height;hits[h.key:sub(#R.GetTrackGUID(h.track)+1)]=h
 end,icon=function(k,x,y,size,light,fg)icons[k]=fg end,monitor=function(x,y,size,fg)icons.Mon=fg end,setfont=noop,sendsOpen=noop,routing=noop,input=noop})
local narrow=dofile(dir..'../../../tests/narrow_effect_check.lua')(dir,M,R,art)
local function render(t,z)
 scale=z or 1
 hits={};icons={}
 assert(draw(t,0,0,scale,t==master)==1000*scale)
 if hits.busIn then
  local b=hits.busIn
  assert(math.abs(b.x-134*scale)<.01 and math.abs(b.y+21*scale-hits.busCurve.y)<.01)
  assert(b.w==27*scale and b.h==19*scale)
 end
 if M.tapeView() then
  if t==master then assert(hits.viewTape and hits.tape_machine and hits.tape_enabled)end
  assert(not hits.volume and not hits.pan and (t==master or hits.select))
  assert((hits.tape_page1~=nil)==(t~=master) and (hits.tape_page2~=nil)==(t~=master))
  return
 end
 assert(hits.volume and hits.pan and hits.select.y>hits.volume.y)
 if t~=master and M.custom_sub(t) and not M.tapeView() then
  assert(M.drum_width(t,false)==328 and hits.volume.kind=='fader')
  assert(hits.volume.travel==267*scale and math.abs(hits.volume.x-246*scale)<.001)
  assert(math.abs(hits.volume.y-621*scale)<.001 and hits.pan.x>=164*scale)
  assert(hits.pan.y<hits.routing.y and hits.routing.x+hits.routing.w<hits.volume.x)
  assert(not hits.customPre and not hits.eqAcustomPre)
  if M.drum_fx(t).busEQ then assert(hits.busCurve and math.abs(hits.busCurve.w-158*scale)<.001 and hits.busCurve.h==77*scale and math.abs(hits.busCurve.y-23*scale)<.01) else assert(not hits.busCurve and not hits.busIn)end
  local filterIn=hits.customInfilters
  if filterIn then
   assert(math.abs(filterIn.x-80*scale)<.01 and math.abs(filterIn.y-621*scale)<.01)
   assert(filterIn.w==27*scale and filterIn.h==19*scale)
   for key,h in pairs(hits)do
    if h.y>=619*scale and h.y<719*scale and h.x<110*scale and h~=filterIn then
     assert(h.x>=-.01 and (h.y>=640*scale-.01 or h.x+h.w<=filterIn.x+.01),key)
    end
   end
  end
  assert(not M.custom_section(t,200,700) and M.custom_section(t,100,900)=='compB')
  for _,key in ipairs({'routing','plugins','sends','monitor','polarity','record','solo','mute'})do
   assert(hits[key].y+hits[key].h<hits.select.y)
  end
  return
 end
 assert(hits.volume.travel==267*scale and math.abs(hits.volume.y-621*scale)<.001)
 if t==master then
  assert(hits.mono and not hits.record and hits.pan.y+hits.pan.h<hits.volume.y)
  return
 end
 assert(icons.Routing and icons.Sends and icons.Plugins and icons.Mon and icons.Polarity)
 assert(hits.pan.y<hits.routing.y)
 for _,k in ipairs({'routing','plugins','sends','monitor','polarity','record','solo','mute'})do
  assert(hits[k].x+hits[k].w<hits.volume.x,k)
 end
 if hits.customIncomp and hits.customIneq then assert(hits.customIncomp.x==hits.customIneq.x)end
end
function R.TrackFX_GetNumParams()return 4 end
function R.TrackFX_GetEQParam()return true,2,0,0 end
function R.TrackFX_GetEQBandEnabled()return true end
function R.TrackFX_GetFormattedParamValue(t,f,p)return true,({'1 kHz','6 dB','1'})[p+1]end
-- Dedicated returns use tag + path, never a matching manual insert.
do
 local t={fx={},ext={}}
 local oldTracks=tracks
 tracks={t}
 local manual=R.TrackFX_AddByName(t,'JS: sstillwell/delay_tempo',false,-1)
 M.toggle_effect(t,{t,master})
 assert(M.is_effect(t) and M.is_bus(t) and not M.is_effect(master))
 assert(M.custom_section(t,82,101)=='busEQ' and M.custom_section(t,82,102)=='effect')
 assert(M.custom_section(t,82,618)=='effect' and not M.custom_section(t,82,619))
 local empty=M.drum_fx(t)
 assert(#t.fx==2 and not empty.effect and not empty.models.effect and M.custom_pre(t,empty,'busEQ'))
 -- Even when another REAPER action arms a disabled return, its name
 -- stays visible and double-click still edits the track name.
 do
  local inputName=M.input_name
  M.input_name=function()error('Unexpected Monitor Only input selector')end
  t.I_RECARM=1;t.I_RECMODE=2
  for _,size in ipairs({{1920,1080},{1366,768},{1280,720}})do
   render(t,(size[2]-40)/1000)
   assert(hits.select.doubleClick)
  end
  M.input_name=inputName
  t.I_RECMODE=0
  render(t,1)
  assert(not hits.select.doubleClick)
  t.I_RECARM=nil;t.I_RECMODE=nil
 end
 local eqGUID=R.TrackFX_GetFXGUID(t,empty.busEQ)
 local function returnMenu(track,name)
  return function(menu)
   local current=M.drum_fx(track).models.effect
   local group,choice,checked
   local rows={root={},Compressor={},Delay={},Modulation={},Reverb={}}
   local i=0
   for label in menu:gmatch('[^|]+')do
    local header=label:match('^>(.+)')
    if header then
     assert(not group and rows[header])
     group=header
     table.insert(rows.root,header)
    else
     i=i+1
     local leaf=label:gsub('^<?!?','')
     table.insert(rows[group or 'root'],leaf)
     if label:find('!',1,true)then assert(not checked);checked=leaf end
     if leaf==name then choice=i end
     if label:sub(1,1)=='<' then assert(group);group=nil end
    end
   end
   assert(checked==(current and current.name or 'No Module'))
   assert(table.concat(rows.root,'|')=='3-Band Splitter|Compressor|Custom Click|Delay|Exciter|Modulation|Reverb|No Module')
   assert(table.concat(rows.Modulation,'|')=='ADT|Chorus|Dimension|Ensemble|Grey Flange|Mistress|Rotary Speaker|Script Phase|UniVibe')
   assert(table.concat(rows.Delay,'|')=='Delay|Duck Delay|Slapback Delay')
   assert(table.concat(rows.Reverb,'|')=='Dark Reverb|DrumVerb|Hall Reverb|Plate Reverb|Room Reverb|Roominator')
   assert(#rows.Compressor==27)
   local function natural(s)return (s:lower():gsub('%d+',function(v)return ('%08d'):format(tonumber(v))end))end
   for j=2,#rows.Compressor do assert(natural(rows.Compressor[j-1])<natural(rows.Compressor[j]))end
   return assert(choice,'Missing return '..name)
  end
 end
 local function selectReturn(name,post)
  gfx.showmenu=returnMenu(t,name)
  M.custom_menu(t,'effect')
  local f=M.drum_fx(t)
  assert(not f.comp and not f.filters and not f.eq and not f.gain)
  assert(f.busEQ and M.drum_ready(t) and not M.fx_family(t,manual))
  for id,index in pairs(f.all)do
   assert(R.TrackFX_GetEnabled(t,index)==(index==f.busEQ or index==f.effect),id)
  end
  if name=='No Module' then assert(not f.effect);return end
  assert(f.models.effect.name==name and (f.effect>f.busEQ)==(not post))
  return f.effect
 end
 do
  local old={}
  local function mock(key,fn)old[key]=R[key] or false;R[key]=fn end
  mock('TrackFX_SetPinMappings',function(tr,i,output,pin,lo,hi)
   assert(output==1 and hi==0);tr.fx[i+1][pin]=lo;return true
  end)
  mock('TrackFX_GetPinMappings',function(tr,i,output,pin)return tr.fx[i+1][pin] or 1<<pin,0 end)
  mock('GetParentTrack',noop)
  mock('GetTrackNumSends',function(tr,cat)return cat==0 and #(tr.sends or {}) or 0 end)
  mock('GetTrackSendInfo_Value',function(tr,cat,i,k)return tr.sends[i+1][k] or 0 end)
  mock('CreateTrackSend',function(tr,d)
   tr.sends=tr.sends or {}
   table.insert(tr.sends,{P_DESTTRACK=d});return #tr.sends-1
  end)
  mock('SetTrackSendInfo_Value',function(tr,cat,i,k,v)
   if tr.fail==k then return false end
   tr.sends[i+1][k]=v;return true
  end)
  mock('RemoveTrackSend',function(tr,cat,i)return table.remove(tr.sends,i+1)~=nil end)
  specs['loser/3BandSplitter']={[0]={200,0,22000},{2000,0,22000}}
  local s={fx={},ext={},I_NCHAN=2}
  tracks={s}
  M.toggle_effect(s,{s})
  gfx.showmenu=returnMenu(s,'3-Band Splitter')
  M.custom_menu(s,'effect')
  local f=assert(M.drum_fx(s).effect)
  assert(s.I_NCHAN==6 and s.fx[f+1][5]==32 and M.drum_ready(s))
  narrow(s)
  local a,b,c={name='Lead Low',I_NCHAN=2},{name='Lead Mid',I_NCHAN=2},{name='Lead High',I_NCHAN=2}
  for _,size in ipairs({{1920,1080},{1366,768},{1280,720}})do
   render(s,(size[2]-40)/1000)
   local lo,hi=hits.effectcustom_effect_0,hits.effectcustom_effect_1
   assert(lo.shown=='200 Hz' and hi.shown=='2000 Hz')
   assert(math.abs(lo.fromFraction(lo.toFraction(200))-200)<.01)
   lo.set(3000);assert(R.TrackFX_GetParam(s,f,0)==1999);lo.set(200)
   hi.set(40);assert(R.TrackFX_GetParam(s,f,1)==201);hi.set(2000)
   for n=1,3 do
    local r=hits['splitSend'..n..'_1']
    assert(r.split.src==2*n-2 and r.y>lo.y+lo.h and not hits.splitDisconnect)
   end
  end
  local function row(n,j)render(s);return hits['splitSend'..n..'_'..(j or 1)].split end
  assert(M.split_route(s,a,row(1)))
  assert(s.sends[1].I_SENDMODE==3 and s.sends[1].I_MIDIFLAGS==31)
  render(s);hits.splitPre1_1.click();assert(s.sends[1].I_SENDMODE==0)
  render(s);hits.splitPre1_1.click();assert(s.sends[1].I_SENDMODE==3)
  assert(M.split_route(s,b,row(2)) and M.split_route(s,c,row(3)))
  assert(not M.split_route(s,s,row(1)))
  assert(not M.split_route(s,a,row(1),true))
  assert(M.split_route(s,b,row(1),true) and #s.sends==4)
  assert(row(1,2).dest==b and row(1).dest==a)
  s.sends[1].D_VOL=.4;s.sends[1].D_PAN=-.5
  local stale=row(1)
  s.fail='D_VOL';assert(not M.split_route(s,c,stale) and #s.sends==4);s.fail=nil
  assert(M.split_route(s,c,stale) and #s.sends==4)
  assert(s.sends[4].D_VOL==.4 and s.sends[4].D_PAN==-.5 and row(1,2).dest==c)
  assert(not M.split_route(s,a,stale))
  assert(M.split_route(s,nil,row(1),false,true) and row(1).dest==c and #s.sends==3)
  a.sends={{P_DESTTRACK=s}}
  assert(not M.split_route(s,a,row(1)))
  a.sends={}
  local env=setmetatable({E=M,R=R,gfx=gfx,previousCap=0,viewW=1920,headerH=0,zoom=1,
   line=noop,rect=noop,color=noop,text=noop,single=function(_,fn)fn()end,
   channels={{track=s,x=0,w=164,mode='Drums',z=1},{track=a,x=164,w=164},{track=b,x=328,w=164}}},
   {__index={math=math,ipairs=ipairs}})
  local interact=assert(load(mouse_handler..' return interact',nil,'t',env))()
  mock('time_precise',function()return 1 end)
  gfx.mouse_wheel=0;gfx.mouse_hwheel=0;gfx.w=1920;gfx.h=1080
  local function gesture(shift,x,disconnect)
   render(s)
   local h=hits.splitSend1_1
   env.hits={h}
   gfx.mouse_x=48;gfx.mouse_y=h.y+8;gfx.mouse_cap=disconnect and 17 or shift and 9 or 1;interact()
   assert(env.routeDrag and env.routeDrag.split)
   gfx.mouse_x=x
   interact();gfx.mouse_cap=0;interact()
   assert(not env.routeDrag)
  end
  gesture(true,210);assert(#s.sends==4 and row(1,2).dest==a)
  gesture(false,400);assert(#s.sends==4 and row(1,2).dest==b)
  gesture(false,-10);assert(#s.sends==4)
  gesture(false,210,true);assert(#s.sends==4)
  local protected=s.sends[row(1).index+1]
  protected['P_ENV:<VOLENV']=1
  gesture(false,50,true);assert(#s.sends==4 and s.sends[row(1).index+1]==protected)
  protected['P_ENV:<VOLENV']=nil
  gesture(false,50,true);assert(#s.sends==3 and row(1).dest==b)
  local u={fx={},ext={},I_NCHAN=10}
  tracks={u}
  local i=R.TrackFX_AddByName(u,'JS: loser/3BandSplitter',false,-1)
  R.TrackFX_SetParam(u,i,0,435)
  local guid=R.TrackFX_GetFXGUID(u,i)
  M.toggle_effect(u,{u})
  gfx.showmenu=returnMenu(u,'3-Band Splitter')
  M.custom_menu(u,'effect')
  f=M.drum_fx(u).effect
  assert(#u.fx==2 and u.I_NCHAN==10 and R.TrackFX_GetFXGUID(u,f)==guid and M.split_linked(u,f))
  assert(R.TrackFX_GetParam(u,f,0)==435)
  tracks={t}
  for key,fn in pairs(old)do R[key]=fn or nil end
  print('PASS: 3-Band Splitter knobs, pin pairs, live sends, move/add/disconnect, rollback and adoption')
 end
 local plateDecay,roomDecay,hallDecay=2,1,1
 local names={'Plate Reverb','Room Reverb','Hall Reverb','Slapback Delay','Delay','Chorus','Exciter','1176','Roominator','Dimension',
  'Ensemble','Grey Flange','Mistress','Rotary Speaker','Script Phase','UniVibe','DrumVerb','Duck Delay','ADT','Dark Reverb'}
 local controls={Ensemble=2,['Grey Flange']=4,Mistress=3,['Rotary Speaker']=4,['Script Phase']=1,UniVibe=2}
 for _,size in ipairs({{1920,1080},{1366,768},{1280,720}})do
  for j,name in ipairs(names)do
   local f=selectReturn(name)
   if size[1]==1920 then narrow(t)end
   local function param(n)return R.TrackFX_GetParam(t,f,n-1)end
   if name=='Plate Reverb' then
    for n,value in ipairs({plateDecay,0,100,20,74,100})do assert(param(n)==value,'Plate default '..n)end
   elseif name=='Hall Reverb' then
    for n,value in ipairs({hallDecay,42,100,50,60,100})do assert(param(n)==value,'Hall default '..n)end
   elseif name=='Room Reverb' then
    for n,value in ipairs({roomDecay,0,100,50,50,100})do assert(param(n)==value,'Room default '..n)end
   end
   render(t,(size[2]-40)/1000)
   assert(hits.busCurve and hits.effectcustomIneffect and hits.customPre and not hits.compSC)
   local guid=R.TrackFX_GetFXGUID(t,f)
   local y0=hits.effectcustomIneffect.y
   local eqY=hits.busCurve.y
   hits.customPre.click()
   render(t,scale)
   local post=M.drum_fx(t)
   assert(post.busEQ>post.effect and R.TrackFX_GetFXGUID(t,post.busEQ)==eqGUID)
   assert(R.TrackFX_GetFXGUID(t,post.effect)==guid)
   assert(math.abs(hits.busCurve.y-eqY-517*scale)<.001)
   assert(math.abs(hits.effectcustomIneffect.y-y0+102*scale)<.001)
   assert(hits.customPre.y>hits.effectcustomIneffect.y and hits.customPre.y<hits.busCurve.y)
   assert(M.custom_section(t,82,0)=='effect' and M.custom_section(t,82,516)=='effect')
   assert(M.custom_section(t,82,517)=='busEQ' and M.custom_section(t,82,618)=='busEQ')
   hits.customPre.click()
   render(t,scale)
   assert(M.drum_fx(t).effect==f and math.abs(hits.busCurve.y-eqY)<.001)
   if j<4 then
    assert(param(7)==j-1)
    for n=0,5 do assert(hits['effectcustom_effect_'..n])end
    hits.effectcustom_effect_0.set(1.93)
    if j==2 or j==3 then
     assert(param(1)==1)
     local knob=hits.effectcustom_effect_0
     assert(knob.parse('65%')==.65 and knob.parse('65')==.65)
     if j==2 then roomDecay=.65 else hallDecay=.65 end
     knob.set(.65)
     assert(math.abs(param(1)-.65)<.00001)
    else
     plateDecay=1.93
     assert(math.abs(param(1)-plateDecay)<.00001)
    end
   elseif j==4 then
    assert(param(6)==0 and param(4)==0 and param(5)==-120 and param(1)>0)
    hits.effectcustom_effect_0.set(900)
    assert(param(1)==500)
    hits.effectcustom_effect_0.set(0)
    assert(param(1)==1)
   elseif j==5 then
    assert(param(1)==0 and param(4)==0 and param(5)==-120 and param(6)==0 and param(7)==.25)
    for _,n in ipairs({1,2,3,4,6,8,12,16,4})do
     hits['effectnote'..n].click()
     assert(param(7)==n/16)
    end
   elseif j==6 then assert(param(5)==0 and param(6)==-100 and hits.effectcustom_effect_3)
   elseif j==7 then
    hits.effectexciterIn1.click();assert(param(5)==0)
    hits.effectexciterIn2.click();assert(param(6)==0)
    render(t);hits.effectexciterIn1.click();hits.effectexciterIn2.click()
   elseif controls[name] then
    for n=1,controls[name] do
     local knob=assert(hits['effectcustom_effect_'..(n-1)],name)
     assert(knob.x>=0 and knob.w>0 and knob.y+knob.h<hits.select.y)
     assert(not knob.shown:find('dB') and not knob.shown:find('ms'))
     knob.set(2.25+n)
     assert(math.abs(param(n)-2.25-n)<.001)
    end
    if name=='Rotary Speaker' then
     for i=1,3 do hits['effectrotarySpeed'..i].click();assert(param(5)==i-1)end
    elseif name=='Mistress' then
     hits.effectfilterMatrix.click();assert(param(4)==1)
     render(t,scale)
     hits.effectfilterMatrix.click();assert(param(4)==0)
    end
   elseif name=='Dimension' then
    local prev
    for mode=0,4 do
     local key=hits['effecteffect_DimensionMode'..mode]
     assert(key.w>=76*scale and key.h>=54*scale)
     if prev then assert(key.x==prev.x and key.y>prev.y+prev.h)end
     prev=key
    end
    local function press(mode)
     hits['effecteffect_DimensionMode'..mode].click()
     render(t,scale)
    end
    assert(param(4)==1)
    for mode=2,4 do press(mode);assert(param(mode-1)==1)end
    press(1);assert(param(4)==2 and param(1)==1 and param(2)==1 and param(3)==1)
    press(1);assert(param(4)==1)
    press(0);assert(param(4)==2 and param(1)==0 and param(2)==0 and param(3)==0)
    press(1)
   elseif name=='DrumVerb' then
    hits.effectdrumThreshold.move(.5,.25);assert(math.abs(param(1)+20)<.001)
    hits.effectcustom_effect_0.set(-30)
    for n=0,4 do assert(hits['effectcustom_effect_'..n])end
   elseif name=='Dark Reverb' then
    assert(hits.effectcustom_effect_0.parse('750 ms')==.75)
    assert(hits.effectcustom_effect_2.parse('6 kHz')==6000)
   elseif name=='Duck Delay' then
    hits.effectduckSync.click();render(t,scale)
    hits.effectmanualTempo.set(123);assert(param(2)==123 and param(1)==0)
    gfx.showmenu=function()return 3 end;hits.effectduckNote.click();assert(param(3)==2)
    hits.effectduckSync.click();render(t,scale);assert(not hits.effectmanualTempo)
   elseif name=='ADT' then
    for i=1,4 do
     local dot=hits['effectadtPoint'..i];dot.select();dot.move(.1,-.1);render(t,scale)
     local n=2+5*(i-1)
     assert(hits['effectcustom_effect_'..(n-1)].parse('65 L')==-65)
     assert(param(n+1)>9+9*i)
     hits.effectadtIn.click();assert(param(n+4)==0);render(t,scale)
     hits.effectadtIn.click();render(t,scale)
    end
   elseif name=='Roominator' then
    for n,v in ipairs({5.66,30,50,100,1})do assert(math.abs(param(n)-v)<.0001)end
    hits.effectcustom_effect_0.set(5.67);assert(math.abs(param(1)-5.67)<.0001)
    hits.effectselfDestruct.click();assert(param(5)==0)
    render(t,scale)
    hits.effectselfDestruct.click();assert(param(5)==1)
    render(t,scale);hits.effectselfDestruct.click();assert(param(5)==0)
    hits.effectcustom_effect_0.set(30);assert(param(1)==20)
    hits.effectcustom_effect_1.set(10);assert(param(2)==20)
    render(t,scale)
    hits.effectcustom_effect_0.set(1);assert(param(1)==5)
    hits.effectcustom_effect_1.set(60);assert(param(2)==50)
    render(t,scale)
    for n,v in ipairs({15.5,40.5,62,35})do
     hits['effectcustom_effect_'..(n-1)].set(v)
     assert(math.abs(param(n)-v)<.001)
    end
   else
    hits.effecteffect_1176Ratio5.click();assert(param(5)==4)
   end
   hits.effectcustomIneffect.click()
   assert(not R.TrackFX_GetEnabled(t,f))
   render(t)
   hits.effectcustomIneffect.click()
  end
 end
 assert(#t.fx==22)
 selectReturn('No Module')
 local oldDraw=gfx.drawstr
 gfx.drawstr=function(label,...)
  assert(not tostring(label):lower():match('right.?.?click to choose'))
  oldDraw(label,...)
 end
 for _,size in ipairs({{1920,1080},{1366,768},{1280,720}})do
  render(t,(size[2]-40)/1000)
  assert(hits.busCurve and not hits.effectcustomIneffect and M.custom_section(t,82,355)=='effect')
 end
 gfx.drawstr=oldDraw
 hits.customPre.click()
 render(t)
 assert(not M.custom_pre(t,M.drum_fx(t),'busEQ') and hits.busCurve.y>517)
 selectReturn('Chorus',true)
 selectReturn('Plate Reverb',true)
 selectReturn('No Module')
 selectReturn('1176',true)
 render(t)
 hits.customPre.click()
 local index=selectReturn('Plate Reverb')
 local guid=R.TrackFX_GetFXGUID(t,index)
 -- Neither the mode bar nor the channel menu may restage an effect return.
 local eq=M.drum_fx(t).busEQ
 local eqID=R.TrackFX_GetFXGUID(t,eq)
 local decay=R.TrackFX_GetParam(t,index,0)
 local count=#t.fx
 for _,enabled in ipairs({true,false})do
  R.TrackFX_SetEnabled(t,index,enabled)
  R.TrackFX_SetEnabled(t,eq,not enabled)
  local write=R.TrackFX_SetEnabled
  R.TrackFX_SetEnabled=function(tr,i,on)assert(tr~=t,'Return bypass written');write(tr,i,on)end
  for _,target in ipairs(M.track_views)do
   switch(target)
   assert(M.view(0,t)==target)
   M.sync_classic_tracks(0,false)
   local plan={project=0,count=0}
   M.scan_cleanup_track(plan,t)
   for _,row in ipairs(plan)do for _,fx in ipairs(row)do
    assert(fx.guid~=guid and fx.guid~=eqID,'Cleanup selected return or EQ')
   end end
   local job=M.mode_begin('Drums',0,t)
   assert(M.mode_step(job));M.mode_finish(job)
   assert(#t.fx==count and R.TrackFX_GetFXGUID(t,index)==guid and R.TrackFX_GetFXGUID(t,eq)==eqID)
   assert(R.TrackFX_GetEnabled(t,index)==enabled and R.TrackFX_GetEnabled(t,eq)~=enabled)
   assert(R.TrackFX_GetParam(t,index,0)==decay and R.TrackFX_GetEnabled(t,manual))
  end
  R.TrackFX_SetEnabled=write
 end
 switch('Drums')
 R.TrackFX_SetEnabled(t,index,true)
 M.toggle_bus(t,{t})
 assert(M.is_bus(t) and not M.is_effect(t) and not R.TrackFX_GetEnabled(t,index))
 M.toggle_effect(t,{t})
 assert(R.TrackFX_GetFXGUID(t,M.drum_fx(t).effect)==guid and #t.fx==22)
 M.toggle_effect(t,{t})
 assert(not M.is_bus(t) and R.TrackFX_GetEnabled(t,manual))
 -- First insertion after toggling the empty slot, with a manual FX between the endpoints.
 local u={fx={},ext={}}
 tracks={u}
 M.toggle_effect(u,{u})
 render(u)
 hits.customPre.click()
 local manualFx=R.TrackFX_AddByName(u,'Manual',false,-1)
 local midGuid=R.TrackFX_GetFXGUID(u,manualFx)
 gfx.showmenu=returnMenu(u,'Exciter')
 M.custom_menu(u,'effect')
 local uf=M.drum_fx(u)
 assert(uf.effect==0 and uf.busEQ==2 and R.TrackFX_GetFXGUID(u,1)==midGuid)
 render(u)
 hits.effectcustom_eq_0.set(73)
 hits.busIn.click()
 hits.customPre.click()
 uf=M.drum_fx(u)
 assert(uf.effect==2 and uf.busEQ==0 and R.TrackFX_GetFXGUID(u,1)==midGuid)
 assert(R.TrackFX_GetParam(u,uf.effect,0)==73 and not R.TrackFX_GetEnabled(u,uf.busEQ))

 -- Every Custom compressor must have an independent, fully wired Effect panel.
 t={fx={},ext={}}
 tracks={t}
 manual=R.TrackFX_AddByName(t,'Manual',false,-1)
 M.toggle_effect(t,{t})
 local count=0
 for _,src in ipairs(dofile(dir..'custom_catalog.lua'))do
  if src.slot=='comp' then
   count=count+1
   local i=selectReturn(src.name)
   narrow(t)
   local d=M.drum_fx(t).models.effect
   assert(d.bank=='effect' and d.id~=src.id and d.path=='Ehrin/'..src.id..'.jsfx')
   local function checkPanel(post)
    local controls=0
    for key,h in pairs(hits)do
     if key:match('^effect') then
      assert(h.y>=(post and 0 or 102)*scale-.01 and h.y+h.h<=(post and 517 or 619)*scale+.01,key)
      assert(h.label~='Mix')
      local p=tonumber(key:match('^effectcustom_comp_(%d+)$'))
      if p then
       controls=controls+1
       local before=R.TrackFX_GetParam(t,i,p)
       local v=before==h.lo and h.hi or h.lo
       h.set(v)
       assert(math.abs(R.TrackFX_GetParam(t,i,p)-v)<.001,key)
       h.set(before)
      end
     end
    end
    assert(controls>=2,src.name)
   end
   for _,z in ipairs({1.04,.728,.68})do
    render(t,z)
    checkPanel(false)
   end
   local pages={}
   for key in pairs(hits)do
    if key:find('effect'..d.id..'_0_',1,true)==1 then pages[#pages+1]=key end
   end
   for _,key in ipairs(pages)do
    hits[key].click();render(t,1.04)
    checkPanel(false)
    if key:match('_Mid$') or key:match('_High$') then
     local band=key:match('_Mid$') and 1 or 2
     assert(hits['effectcustom_comp_'..(src.name=='1973' and 6+5*band or 5+7*band)])
    end
   end
   hits.customPre.click()
   i=M.drum_fx(t).effect
   render(t,1.04)
   checkPanel(true)
   hits.customPre.click()
  end
 end
 assert(count==27)
 local alpha=selectReturn('Alpha')
 render(t)
 hits['effect'..M.drum_fx(t).models.effect.id..'_0_Dynamics'].click()
 render(t)
 local alphaGUID=R.TrackFX_GetFXGUID(t,alpha)
 hits.effectcustom_comp_0.set(-12)
 selectReturn('33609 / C')
 alpha=selectReturn('Alpha')
 assert(R.TrackFX_GetFXGUID(t,alpha)==alphaGUID and R.TrackFX_GetParam(t,alpha,0)==-12)
 assert(R.TrackFX_GetParam(t,alpha,14)==100)
 print('PASS: All 27 Effect compressors, control writes, page changes and Pre positions')
 tracks=oldTracks
 print('PASS: Effect role, twenty returns, live controls, note lengths, bypass, independent recall and manual FX')
end
for _,role in ipairs({'channel','bus'})do
 local t={fx={},ext={['P_EXT:EhrinStageMixer.role']=role}}
 local i=R.TrackFX_AddByName(t,'User FX',false,-1)
 M.drum_stage(t)
 do
  local oldSet,oldRect,oldGet,oldSize=gfx.set,gfx.rect,gfx.getimgdim,gfx.setimgdim
  local shade,boxes,dims
  gfx.set=function(r,g,b,a)shade=r==0 and g==0 and b==0 and a==.56 end
  gfx.rect=function(x,y,w,h)if shade then boxes[#boxes+1]={x,y,x+w,y+h} end end
  local expected={} -- Empty slots retain the strip background.
  for _,cached in ipairs({false,true})do
   dims={}
   if cached then
    gfx.setimgdim=function(slot,w,h)dims[slot]={w,h} end
    gfx.getimgdim=function(slot)if dims[slot] then return table.unpack(dims[slot]) end;return oldGet(slot) end
   end
   for _,size in ipairs({{1920,1080},{1366,768},{1280,720}})do
    local z=(size[2]-48)/1000
    boxes={};render(t,z)
    assert(#boxes==#expected,role)
    for j,box in ipairs(expected)do
     for n,v in ipairs(box)do assert(boxes[j][n]==math.floor(v*z+.5),role) end
    end
   end
  end
  gfx.set,gfx.rect,gfx.getimgdim,gfx.setimgdim=oldSet,oldRect,oldGet,oldSize
 end
 render(t)
 local base=role=='bus' and 2 or 1
 assert(#t.fx==base and (hits.busCurve~=nil)==(role=='bus'))
 local stressor=M.drum_id('Ehrin/custom_comp_Stressor.jsfx')
 M.custom_select(t,'comp',stressor)
 render(t)
 assert(#t.fx==base+1 and M.drum_fx(t).comp and hits.customDist1)
 M.custom_select(t,'comp',nil)
 M.drum_stage(t)
 assert(#t.fx==base+1 and not M.drum_fx(t).models.comp and R.TrackFX_GetEnabled(t,i))
end
do
 local a,b,c={fx={},ext={}},{fx={},ext={}},{fx={},ext={}}
 local old=M.control_targets
 M.control_targets=function()return {a,b,c}end
 local comp=M.drum_id('Ehrin/custom_comp_Stressor.jsfx')
 local eq=M.drum_id('Ehrin/custom_eq_550.jsfx')
 for _,tr in ipairs{a,b}do
  M.custom_select(tr,'comp',comp);M.custom_select(tr,'eq',eq)
 end
 M.custom_select(c,'comp',M.drum_id('Ehrin/custom_comp_1176.jsfx'))
 local function value(tr)return R.TrackFX_GetParam(tr,M.drum_fx(tr).comp,6)end
 M.custom_write(a,comp,7,0);M.custom_write(b,comp,7,0)
 local initial=value(c)
 render(a);M.custom_button(a,hits.customDist1.click)
 assert(value(a)==1 and value(b)==1 and value(c)==initial)
 M.custom_write(a,comp,7,0);assert(value(b)==1)
 local pre=M.custom_pre(a,M.drum_fx(a),'eq')
 M.custom_toggle_pre(a,eq)
 assert(M.custom_pre(a,M.drum_fx(a),'eq')~=pre and M.custom_pre(b,M.drum_fx(b),'eq')~=pre)
 M.control_targets=old
end
do
 local t={fx={},ext={},I_NCHAN=6}
 local previous=M.control_targets
 M.control_targets=function()return {t}end
 local function choose(k,name)
  M.custom_select(t,k,name and M.drum_id('Ehrin/custom_'..k..'_'..name..'.jsfx'))
 end
 local function check(a,b)
  local f=M.drum_fx(t)
  for k,v in pairs({filters=a,comp=b})do
   assert(R.TrackFX_GetParam(t,f[k],f.models[k].detector-1)==v,k)
  end
 end
 local drawstr,shown=gfx.drawstr,false
 gfx.drawstr=function(s)if s=='SC' then shown=true end end
 choose('comp','1176');render(t);assert(not shown and not hits.compSC and hits.customIncomp)
 choose('filters','ISA');render(t);assert(shown and hits.compSC)
 shown=false;choose('filters',nil);render(t);assert(not shown and not hits.compSC)
 gfx.drawstr=drawstr
 choose('filters','Gate_Exp');render(t)
 assert(hits.compSC.x+hits.compSC.w<hits.customIncomp.x)
 hits.compSC.click();check(6,6);assert(t.I_NCHAN==8)
 render(t);hits.customIncomp.click();check(1,0)
 render(t);hits.compSC.click();check(0,0)
 render(t);hits.compSC.click();check(1,0)
 render(t);hits.customIncomp.click();check(6,6)
 choose('comp','4000');choose('filters','Black');check(6,6)
 choose('filters',nil);check(nil,0);render(t);assert(not hits.compSC)
 choose('filters','ISA');check(0,0);render(t);hits.compSC.click();check(6,6)
 local f=M.drum_fx(t)
 R.TrackFX_SetEnabled(t,f.filters,false);render(t);check(0,0);assert(hits.compSC and M.drum_fx(t).sc)
 R.TrackFX_SetEnabled(t,f.filters,true);render(t);check(6,6)
 choose('comp',nil);check(0,nil);assert(t.I_NCHAN==8)
 M.control_targets=previous
 print('PASS: Custom compressor SC, bypass, pair reuse, module swaps and no filter fallback')
end
do
 local oldRect,oldSet,oldGrad,oldText=gfx.rect,gfx.set,gfx.gradrect,gfx.drawstr
 local plateEnd,edges=0,0
 local red,green,blue,edgeColor=nil,nil,nil,{}
 local panelColor,nameDrawn
 gfx.set=function(r,g,b)red,green,blue=r,g,b end
 gfx.gradrect=function(x,y,w,h,r,g,b)
  if w==164 and y==621 then panelColor={r,g,b} end
  if w==164 and y==956 then
   assert(panelColor and r==panelColor[1] and g==panelColor[2] and b==panelColor[3])
   plateEnd=y+h
  end
 end
 gfx.drawstr=function(label)
  if gfx.y>=957 then
   assert(red==182/255 and green==185/255 and blue==187/255,'Custom name ink')
   nameDrawn=true
  end
 end
 gfx.rect=function(x,y,w,h)
  assert(not (w==164 and y>=957 and red==220/255 and green==110/255 and blue==70/255))
  if (x==0 or x==163) and w==1 and y==0 and h>950 then
   assert(h==997,'Custom side edge extends below the nameplate')
   edgeColor[x]=red;edges=edges+1
  end
 end
 draw(channel,0,0,1,false)
 assert(nameDrawn and plateEnd==997 and edges==2,'Expected both edges to end at the nameplate')
 local gray=edgeColor[0]
 assert(gray>0 and gray==edgeColor[163])
 local black={0,0,0}
 draw(channel,0,0,1,false,nil,black)
 assert(edgeColor[0]==gray and edgeColor[163]==0)
 draw(channel,0,0,1,false,black,nil)
 assert(edgeColor[0]==0 and edgeColor[163]==gray)
 draw(channel,0,0,1,false,black,black)
 assert(edgeColor[0]==0 and edgeColor[163]==0)
 gfx.rect,gfx.set,gfx.gradrect,gfx.drawstr=oldRect,oldSet,oldGrad,oldText
end
local curve=dofile(dir..'bus_curve.lua')
do
 local previous=reaper
 local meter=dofile(dir..'dynamic901.lua')
 local base=80+80*3
 local shared={[base]=3,[base+2]=5,[base+3+22]=112}
 reaper={gmem_attach=function(name)assert(name=='Console901Spectrum')end,
  time_precise=function()return 5.02 end,
  gmem_read=function(p)return shared[p] or 0 end,
  gmem_write=function(p,v)shared[p]=v end}
 local view=meter.state(channel,'eq')
 local params={[34]=1,[39]=48000,[40]=3}
 local height
 local function check()
  height=nil
  meter.draw(view,function(p)return params[p] or (p%8==0 and 1000 or 1) end,true,0,0,
   function(x,y,w,h)if x==49 then height=h end end,noop,noop,noop)
 end
 check();assert(height==41 and shared[base+1]==5.02)
 shared[base+1]=0;params[34]=0
 check();assert(not height and shared[base+1]==0)
 params[34]=1;shared[base]=8195
 check();assert(not height and shared[base+1]==0)
 reaper=previous
end
local busIndex=M.drum_fx(bus).busEQ
local snapshot=curve.read(R,bus,busIndex)
assert(math.abs(curve.response(snapshot,1000)-6)<.001)
local calls,measure=0,curve.response
curve.response=function(...)calls=calls+1;return measure(...)end
curve.draw(snapshot,true,noop,noop,noop)
curve.draw(curve.read(R,bus,busIndex,snapshot),false,noop,noop,noop)
assert(calls==153,'Repainting the same bands must reuse the response')
local prevBand=R.TrackFX_GetEQBandEnabled
R.TrackFX_GetEQBandEnabled=function()return false end
local changed=curve.read(R,bus,busIndex,snapshot)
curve.draw(changed,true,noop,noop,noop)
assert(calls==306 and #changed==0,'Disabling a band must invalidate its curve')
R.TrackFX_GetEQBandEnabled=prevBand
local edit=assert(load(editor..' return edit_control'))()
function start_edit(v,label,apply)applyInput=apply end
function single(label,fn)fn()end
function clamp(n,lo,hi)return math.max(lo,math.min(hi,n))end
render(channel)
assert(hits.custom_filters_0Value and hits.volumeText and hits.panValue)
edit(hits.custom_filters_1Value)
assert(applyInput('6.5 kHz'))
assert(R.TrackFX_GetParam(channel,M.drum_fx(channel).filters,1)==6500)
assert(not hits.custom_eq_7Value and not hits.custom_eq_6Value)
edit(hits.custom_eq_7)
assert(applyInput('-9 dB') and R.TrackFX_GetParam(channel,M.drum_fx(channel).eq,7)==1)
assert(not applyInput('invalid'))
edit(hits.custom_eq_6)
assert(applyInput('12.5k') and R.TrackFX_GetParam(channel,M.drum_fx(channel).eq,6)==3)
render(bus)
assert(hits.busCurve and hits.busIn and not hits.custom_gain_0)
assert(not hits.busOpen and hits.busIn.label=='EQ In')
local show,opened=R.TrackFX_Show
R.TrackFX_Show=function(t,f,flag)opened=t==bus and f==M.drum_fx(bus).busEQ and flag==3 end
hits.busCurve.click()
R.TrackFX_Show=show
assert(opened,'Clicking the graph must open the bus ReaEQ')
hits.busIn.click();assert(not R.TrackFX_GetEnabled(bus,M.drum_fx(bus).busEQ))
local original=M.drum_fx(bus).busEQ
M.custom_select(bus,'busEQ',nil)
do
 local drawstr,seen=gfx.drawstr,false
 gfx.drawstr=function(s,...)if s=='Parametric' then seen=true end end
 render(bus);assert(seen and not hits.busCurve and not hits.busIn and not R.TrackFX_GetEnabled(bus,original))
 gfx.drawstr=drawstr
end
gfx.showmenu=function(menu)assert(menu=='ReaEQ|7-Band Parametric EQ|!No Module',menu);return 1 end
M.custom_menu(bus,'busEQ')
assert(M.drum_fx(bus).busEQ==original)
M.set_bus(bus,false)
assert(not M.drum_fx(bus).gain and not R.TrackFX_GetEnabled(bus,original))
M.set_bus(bus,true)
assert(M.drum_fx(bus).busEQ==original and R.TrackFX_GetEnabled(bus,original))
for _,z in ipairs({.7,1.5,2,1})do render(master,z)end
local previousCommand,previousToggle,previousMenu=R.Main_OnCommand,R.GetToggleCommandState,gfx.showmenu
local commands={}
function R.Main_OnCommand(id)commands[#commands+1]=id end
gfx.showmenu=function()error('Master buttons must open their windows directly')end
assert(hits.output.navigation and hits.routing.kind=='button')
hits.output.click()
assert(#commands==1 and commands[1]==40251)
function R.GetToggleCommandState(id)return id==40251 and 1 or 0 end
hits.output.click()
assert(#commands==1,'Outputs must not close an open routing matrix')
do
 local saved,oldW,oldH,oldScreen={},gfx.w,gfx.h,rawget(gfx,'clienttoscreen')
 local docked,raised,w,h=true,0,1600,900
 local mocks={
  defer=function(f)f()end,
  JS_Window_Find=function(name,exact)
   assert(name=='Routing Matrix' and exact)
   return docked and 'tab' or 'floating'
  end,
  DockIsChildOfDock=function(win)return win=='tab' and 0 or -1 end,
  JS_Window_OnCommand=function(win,id)
   assert(win=='tab' and id==40269);docked=false
  end,
  JS_Window_GetRect=function(win)return true,0,0,w,h end,
  JS_Window_Resize=function(win,width,height)w,h=width,height end,
  JS_Window_Move=function(win,x,y)
   assert(win=='floating' and w<=gfx.w and h<=gfx.h)
   assert(x==-1920+(gfx.w-w)/2 and y==50+(gfx.h-h)/2)
  end,
  JS_Window_SetForeground=function(win)assert(win=='floating');raised=raised+1 end,
 }
 for k,v in pairs(mocks)do saved[k]=R[k];R[k]=v end
 gfx.clienttoscreen=function(x,y)return x-1920,y+50 end
 for _,size in ipairs({{1920,1080},{1366,768},{960,640}})do
  gfx.w,gfx.h=size[1],size[2]
  hits.output.click()
 end
 assert(raised==3 and #commands==1)
 for k in pairs(mocks)do R[k]=saved[k] end
 gfx.w,gfx.h,gfx.clienttoscreen=oldW,oldH,oldScreen
end
hits.routing.click()
assert(#commands==2 and commands[2]==42235,'Routing must target the master directly')
R.Main_OnCommand,R.GetToggleCommandState,gfx.showmenu=previousCommand,previousToggle,previousMenu
for _,t in ipairs({channel,bus})do
 for _,k in ipairs(t==bus and {'comp','eq'} or {'gain','filters','comp','eq'})do
  M.custom_select(t,k,nil)
  assert(not M.drum_fx(t)[k] and M.drum_ready(t))
  render(t)
  local menu
  gfx.showmenu=function(s)menu=s;return 0 end
  M.custom_menu(t,k)
  local previous=''
  for title in menu:gmatch('[^|]+') do
   if title~='!No Module' then
    local key=title:lower():gsub('%d+',function(v)return ('%08d'):format(tonumber(v))end)
    assert(previous<key,menu)
    previous=key
   end
  end
  if k=='gain' then assert(menu:find('Silky|',1,true))end
  if k=='comp' then assert(select(2,menu:gsub('|',''))==27,menu)end
  assert(menu:match('!No Module$') and (k~='filters' or not menu:find('2448',1,true)))
  for i=1,select(2,menu:gsub('|',''))do
   gfx.showmenu=function()return i end
   M.custom_menu(t,k)
   local f=M.drum_fx(t)
   if t==bus then
   assert(f.busEQ<f.comp and f.comp<f.eq and not f.gain and not f.filters)
  else assert(f.gain<f.filters and f.filters<f.comp and f.comp<f.eq) end
   assert(R.TrackFX_GetEnabled(t,f[k]))
   for id,pos in pairs(f.all)do
    if id~='customBusEQ' and M.drum_id('Ehrin/'..id..'.jsfx').slot==k then assert(R.TrackFX_GetEnabled(t,pos)==(pos==f[k]))end
   end
   local d=f.models[k]
   local scales={.7,1,1.5,2}
   if d.studio or d.name=='Smooth' or d.name=='Transient Shaper' or d.name=='Color' or d.name=='Silky' or d.name=='Sine Kick' or d.name=='Transformer Saturation' or d.name=='De-Esser' or d.name=='7-Band Parametric EQ' then
    for _,size in ipairs({{1920,1080},{1366,768},{1280,720}})do
     scales[#scales+1]=(size[2]-48)/1000
    end
   end
   for _,scale in ipairs(scales)do
    render(t,scale)
    if d.name=='Color' then
     assert(not hits.colorPreOpen and hits.custom_gain_0 and not hits.custom_gain_1 and not hits.satMode)
     assert(hits.custom_gain_0.default==0 and R.TrackFX_GetParam(t,f.gain,2)==1)
     assert(hits.custom_gain_0.parse('8.3 dB')==8.3)
     hits.custom_gain_0.set(7.5)
     assert(R.TrackFX_GetParam(t,f.gain,0)==7.5 and R.TrackFX_GetParam(t,f.gain,1)==0)
     hits.custom_gain_0.set(0)
    elseif d.name=='Clipper' then
     assert(not hits.clipOpen and hits.custom_gain_0 and hits.custom_gain_1)
     hits.custom_gain_1.set(-2);assert(R.TrackFX_GetParam(t,f.gain,1)==-2)
    elseif d.name=='Stereo Width' or d.name=='Mid/Side' then
     assert(not hits.stereoOpen and hits.custom_filters_0)
     if d.name=='Stereo Width' then
      local show,opened=R.TrackFX_Show
      R.TrackFX_Show=function(tr,i,mode)opened=tr==t and i==f.filters and mode==3 end
      hits.scopeOpen.click()
      R.TrackFX_Show=show
      assert(opened)
     else assert(hits.custom_filters_1 and not hits.scopeOpen) end
    elseif d.name=='5-Band Comp' then
     assert(hits.bandGraph and hits.bandGraph.navigation)
     for band=1,5 do
      hits['bandSelect'..band].click();render(t,scale)
      local n=4+(band-1)*7
      local th=hits['custom_comp_'..n];assert(th and th.parse('-24 dB')==-24)
      th.set(-24);assert(R.TrackFX_GetParam(t,f.comp,n)==-24)
      hits.bandSolo.click();render(t,scale);assert(R.TrackFX_GetParam(t,f.comp,n+6)==1)
      hits.bandSolo.click();render(t,scale)
     end
    elseif d.name=='True Peak Limit' then
     assert(hits.limitGraph and not hits.compSC)
     local v=R.TrackFX_GetParam(t,f.comp,3);hits.limitReset.click()
     assert(R.TrackFX_GetParam(t,f.comp,3)==1-v)
    end
    if d.name=='Transformer Saturation' then
     assert(hits.custom_gain_0 and hits.custom_gain_1)
     hits.transformerPage.click();render(t,scale)
     assert(hits.custom_gain_2 and not hits.custom_gain_0)
     local z=d.id..'4Z-Drive'
     hits[z].click();render(t,scale)
     assert(R.TrackFX_GetParam(t,f.gain,3)==1)
     hits[z].click();hits.transformerPage.click();render(t,scale)
    elseif d.name=='Smooth' or d.name=='Transient Shaper' then
     local show,opened=R.TrackFX_Show
     R.TrackFX_Show=function(tr,i,mode)opened=tr==t and i==f[k] and mode==3 end
     local smooth=d.name=='Smooth'
     if smooth then
      assert(R.TrackFX_GetParam(t,f[k],8)==2 and R.TrackFX_GetParam(t,f[k],9)==0)
      for mode=0,2 do
       R.TrackFX_SetParam(t,f[k],9,mode)
       for _,expected in ipairs({3,0,1,2})do
        hits.smoothResolution.click();render(t,scale)
        assert(R.TrackFX_GetParam(t,f[k],8)==expected and R.TrackFX_GetParam(t,f[k],9)==mode)
       end
      end
      R.TrackFX_SetParam(t,f[k],9,0)
     end
     hits[smooth and 'smoothGraph' or 'transientGraph'].click()
     R.TrackFX_Show=show
     assert(opened)
     local control=hits[smooth and 'custom_eq_2' or 'custom_comp_0']
     control.set(-12);assert(R.TrackFX_GetParam(t,f[k],smooth and 2 or 0)==-12)
     control.set(control.default)
    elseif d.name=='Sine Kick' then
     for j=1,4 do
      hits.sineWave.click();render(t,scale)
      assert(R.TrackFX_GetParam(t,f.filters,7)==j%4)
     end
     assert(hits.custom_filters_0 and hits.custom_filters_4 and hits.custom_filters_3.default==-6 and not hits.custom_filters_2)
     hits.sinePage.click();render(t,scale)
     assert(hits.custom_filters_1 and hits.custom_filters_2 and hits.sineAudition)
     hits.sineAudition.click();render(t,scale)
     assert(R.TrackFX_GetParam(t,f.filters,5)==1)
     hits.sineAudition.click();hits.sinePage.click();render(t,scale)
    elseif d.name=='De-Esser' then
     assert(hits.custom_comp_0 and hits.custom_comp_1 and hits.custom_comp_2)
     local solo=d.id..'4Solo Removal'
     hits[solo].click();render(t,scale)
     assert(R.TrackFX_GetParam(t,f.comp,3)==1)
     hits[solo].click();render(t,scale)
    elseif d.name=='7-Band Parametric EQ' then
     for band=1,7 do
      hits['paramBand'..band].click();render(t,scale)
      local n=(band-1)*5
      local gain=hits['custom_eq_'..(n+1)]
      assert(gain and hits['custom_eq_'..n] and hits['custom_eq_'..(n+2)])
      gain.set(3);assert(math.abs(R.TrackFX_GetParam(t,f.eq,n+1)-3)<.001);gain.set(0)
      local enabled=d.id..(n+5)..'In'
      hits[enabled].click();render(t,scale)
      assert(R.TrackFX_GetParam(t,f.eq,n+4)==0)
      hits[enabled].click();render(t,scale)
     end
     local show=R.TrackFX_Show
     local opened
     R.TrackFX_Show=function(track,index,mode)opened=track==t and index==f.eq and mode==3 end
     assert(not hits[d.id..'37Spectrum'] and R.TrackFX_GetParam(t,f.eq,36)==1)
     assert(hits.paramGraph.w==160*scale and hits.paramGraph.h==78*scale)
     assert(hits.paramGraph.y+hits.paramGraph.h<hits.paramBand1.y)
     hits.paramGraph.click();assert(opened);R.TrackFX_Show=show
     hits.paramBand1.click();render(t,scale)
    end
    if d.name=='901 II' then
     assert(k=='eq' and hits.custom901Open and hits.customIneq)
     local graph=hits.custom901Open
     assert(graph.navigation and graph.label=='Show Graph')
     local show,get,raise=R.TrackFX_Show,R.TrackFX_GetFloatingWindow,R.JS_Window_SetForeground
     local window,events=nil,''
     R.TrackFX_GetFloatingWindow=function(track,index)
      assert(track==t and index==f.eq)
      return window
     end
     R.TrackFX_Show=function(track,index,flag)
      assert(track==t and index==f.eq)
      events=events..flag
      window=flag==3 and {} or nil
     end
     R.JS_Window_SetForeground=function(w)assert(w==window);events=events..'F' end
     graph.click();graph.click()
     assert(events=='3F')
     R.JS_Window_SetForeground=nil
     graph.click()
     assert(events=='3F23')
     R.TrackFX_Show,R.TrackFX_GetFloatingWindow,R.JS_Window_SetForeground=show,get,raise
     assert(graph.w==154*scale and graph.h==100*scale)
     local spec=assert(hits.custom901Spec)
     assert(spec.label=='Spec' and spec.y+spec.h<=graph.y+.001)
     local initial=R.TrackFX_GetParam(t,f.eq,34)
     assert(initial==0 and d.params[35].default==0)
     spec.click()
     assert(R.TrackFX_GetParam(t,f.eq,34)==1-initial)
     spec.click()
     assert(R.TrackFX_GetParam(t,f.eq,34)==initial)
     for page,label in ipairs({'LF','LM','HM','HF'})do
      local n=(page-1)*8
      local tab=hits['custom901Page'..page]
      assert(tab.navigation and tab.label==label)
      tab.click();render(t,scale)
      assert(not hits['custom_eq_'..((n+8)%32)])
      for j=1,4 do
       local dial=assert(hits['custom_eq_'..(n+j-1)])
       local button=assert(hits['custom901Switch'..j])
       assert(dial.y>=graph.y+graph.h and button.y+button.h<=tab.y)
       assert(dial.parse(dial.shown)==dial.value)
       if j==2 then assert(button.label==((page==1 or page==4) and 'Shelf' or 'Defeat')) end
       local v=R.TrackFX_GetParam(t,f.eq,n+3+j)
       button.click();render(t,scale)
       assert(R.TrackFX_GetParam(t,f.eq,n+3+j)==1-v)
       hits['custom901Switch'..j].click();render(t,scale)
      end
      local amount=hits['custom_eq_'..(n+2)]
      amount.set(-6)
      assert(math.abs(R.TrackFX_GetParam(t,f.eq,n+2)+6)<.001)
      amount.set(0)
     end
     assert(hits.custom_eq_24.parse('9 kHz')==9000)
    end
    if d.name=='Vari-Mu' then
     assert(d.id=='custom_comp_Variable_Mu')
     t.ext['P_EXT:EhrinStageMixer.custom_comp']='Variable Mu'
     assert(not M.drum_fx(t).models.comp)
     t.ext['P_EXT:EhrinStageMixer.custom_comp']='Vari-Mu'
    end
    if d.mastering then
     local pages={}
     for key,h in pairs(hits)do
      if key:sub(1,#d.id)==d.id then
       assert(not h.label:find('Link'))
       if h.navigation then pages[#pages+1]=key end
      end
     end
     local function test_controls()
      for key,h in pairs(hits)do
       if key:match('^custom_comp_%d+$') then
        assert(h.parse(h.shown)==h.value,d.name..key..h.shown)
        assert(hits[key..'Value'] and h.y+h.h<=hits[key..'Value'].y+.001)
       end
      end
     end
     test_controls()
     for _,key in ipairs(pages)do
      hits[key].click();render(t,scale);test_controls()
      if key==d.id..'_0_Main' and d.name=='SMC 2BM' then
       local range=d.id..'_3_Range ×4'
       hits[range].click();render(t,scale)
       assert(hits.custom_comp_0.parse('1 kHz')==250)
       hits[range].click();render(t,scale)
      end
     end
     if d.name=='TG12413' then
      for j,ms in ipairs({'100 ms','36 ms','18 ms'})do
       hits[d.id..'_6_'..d.params[6].options[j]].click();render(t,scale)
       assert(hits.custom_comp_3.shown==ms)
      end
     end
    end
    if d.name=='Compactor' then
     for i=0,2 do
      local h=assert(hits['custom_comp_'..i])
      assert(h.kind=='fader' and h.default==0 and h.incremental and h.travel==145*scale)
      assert(h.lo==(i==0 and 0 or -48) and h.hi==(i==0 and 48 or 0))
      h.set(i==0 and 12 or -12);render(t,scale)
      assert(hits[h.key:sub(#R.GetTrackGUID(t)+1)].value==(i==0 and 12 or -12))
      h.set(0)
     end
    end
    if d.name=='Exciter' then
     assert(k=='eq' and d.id=='custom_eq_Exciter' and hits.customIneq)
     for j=0,5 do
      local h=assert(hits['custom_eq_'..j])
      assert(hits['custom_eq_'..j..'Value'] and h.parse(h.shown)==h.value)
     end
     for j=1,2 do
      local key='customExciterIn'..j
      assert(hits[key]).click();render(t,scale)
      assert(R.TrackFX_GetParam(t,f.eq,5+j)==0 and R.TrackFX_GetParam(t,f.eq,8-j)==1)
      assert(R.TrackFX_GetEnabled(t,f.eq))
      hits[key].click();render(t,scale)
      assert(R.TrackFX_GetParam(t,f.eq,5+j)==1)
     end
     assert(hits.custom_eq_3.parse('4.3 kHz')==4300 and hits.custom_eq_5.parse('35%')==35)
    end
    if d.name=='Gate/Exp' then
     assert(k=='filters' and hits.custom_filters_5 and hits.custom_filters_6 and hits.custom_filters_7)
     assert(hits.gateSC and hits.gateFast and hits.gateExpand)
     assert(math.abs(hits.custom_filters_7.parse('250 ms')-.25)<.001)
     local comp=f.comp
     hits.gateFilters.click();render(t,scale)
     assert(hits.custom_filters_0 and hits.custom_filters_1 and not hits.custom_filters_5)
     for key,n in pairs({gateSC=11,gateFast=10,gateExpand=9})do
      for _,v in ipairs({1,0})do
       hits[key].click();render(t,scale)
       assert(R.TrackFX_GetParam(t,f.filters,n-1)==v)
      end
     end
     hits.gateControls.click();render(t,scale)
     assert(hits.custom_filters_5 and not hits.custom_filters_0 and M.drum_fx(t).comp==comp)
    end
    for key,h in pairs(hits)do
     -- Mastering knobs step without printing a highlighted scale around the cap.
     if not d.mastering and h.dragSteps and key:find('^custom_'..k..'_') then
      assert(hits[key..'Mark1'] or d.name=='A-Range',d.name..' missing editable scale')
      for other,o in pairs(hits)do
       if h~=o and not other:match('Mark%d+$') then
        local dx=math.min(h.x+h.w,o.x+o.w)-math.max(h.x,o.x)
        local dy=math.min(h.y+h.h,o.y+o.h)-math.max(h.y,o.y)
        assert(dx<.001 or dy<.001,d.name..' '..key..' overlaps '..other)
       end
      end
     end
    end
    if d.name=='UV' or d.name=='BAX' then
     for _,n in ipairs(d.name=='UV' and {1,11,12} or {0,1,4,5})do
      local key='custom_eq_'..n
      assert(hits[key].dragSteps and not hits[key..'Value'])
      assert(hits[key].w>=44*scale)
     end
     for _,n in ipairs(d.name=='UV' and {0,2,3,4,6,7,8,10,13} or {2,3})do
      assert(hits['custom_eq_'..n..'Value'])
     end
    elseif d.name=='560' then
     for n=0,9 do
      local key='custom_eq_'..n
      local slider,number=hits[key],hits[key..'Value']
      assert(slider.horizontal and number.kind=='value' and slider.x+slider.w<=number.x+.001)
      edit(number)
      assert(not applyInput('invalid') and applyInput('-3.5 dB'))
      assert(math.abs(R.TrackFX_GetParam(t,f.eq,n)+3.5)<.001)
      number.set(0)
     end
    end
    if d.name=='ISA 110' then
     assert(hits.custom_eq_2.w>40*scale and hits.custom_eq_0.w>40*scale)
     assert(hits.custom_eq_7Value and hits.custom_eq_11Value)
    end
   end
   if d.name=='ISA 110' then
    for _,n in ipairs({7,11})do
     local key='custom_eq_'..n
     local q=hits[key..'Value']
     assert(q.kind=='value' and q.shown=='1.00' and hits[key].default==1)
     assert(q.y>=hits[key].y+hits[key].h-.001)
     local gain=hits['custom_eq_'..(n-1)..'Value']
     local freq=hits['custom_eq_'..(n-3)..'Value']
     assert(gain.x+gain.w<=q.x and q.x+q.w<=freq.x)
     edit(q);assert(applyInput('2.37'))
     for _,z in ipairs({.7,1,1.5,2})do
      render(t,z);assert(hits[key..'Value'].shown=='2.37')
     end
     hits[key].set(hits[key].default)
     render(t);assert(hits[key..'Value'].shown=='1.00')
    end
    local set,drawstr=gfx.set,gfx.drawstr
    local rgb,buttons
    gfx.set=function(r,g,b)rgb={r,g,b}end
    gfx.drawstr=function(s)if s=='X3' then buttons[#buttons+1]=rgb end end
    for step,pair in ipairs({{0,0},{1,0},{1,1},{0,1},{0,0}})do
     buttons={};render(t)
     assert(#buttons==2)
     for j,n in ipairs({10,6})do
      local key=assert(hits[d.id..n..'X3'])
      local expected=pair[j]==1 and {255,219,58} or {182,185,187}
      for c=1,3 do assert(buttons[j][c]==expected[c]/255)end
     end
     if step<5 then hits[d.id..(step%2==1 and '10X3' or '6X3')].click()end
    end
    gfx.set,gfx.drawstr=set,drawstr
   end
   if d.name=='EQP-1A' then
    assert(menu:find('Pul-Q',1,true) and not menu:find('EQP-1A',1,true))
    assert(hits.custom_eq_1Value and not hits.custom_eq_0Value)
   end
   if k=='gain' then
    local n=d.rows[1][1]
    local knob=assert(hits['custom_gain_'..(n-1)])
    if d.name=='Silky' then
     assert(not f.tape and t.fx[f.gain+1].fx_ident=='Ehrin/Tape.jsfx')
     local low=assert(hits.custom_gain_1)
     assert(knob.y>=21*scale and knob.y+knob.h<=low.y and low.y+low.h<=102*scale)
     for i,h in ipairs({knob,low})do
      local value=hits['custom_gain_'..(i-1)..'Value']
      assert(h.x+h.w<=value.x+.001 and value.x+value.w<=54*scale)
      value.set(i*25.5)
      assert(R.TrackFX_GetParam(t,f.gain,i-1)==i*25.5)
     end
    elseif d.name=='ISA' then
     local trim=assert(hits.custom_gain_3)
     assert(trim.round and knob.round and trim.w>knob.w)
     assert(trim.lo==-24 and trim.hi==24 and knob.lo==-24 and knob.hi==24)
     trim.set(-4);knob.set(6)
     assert(R.TrackFX_GetParam(t,f.gain,3)==-4 and R.TrackFX_GetParam(t,f.gain,0)==6)
     trim.set(0)
    else assert(knob.lo==0 and knob.default==0)end
    assert(knob.lo==d.params[n].lo and knob.default==d.params[n].default and knob.hi>0)
    knob.set(-8)
    assert(R.TrackFX_GetParam(t,f[k],n-1)==math.max(-8,knob.lo))
   elseif k=='eq' and (d.name=='Black' or d.name=='Brown') then
    for _,n in ipairs({14,15})do
     for _,state in ipairs({1,0})do
      assert(hits[d.id..n..'Bell']).click()
      render(t)
      assert(R.TrackFX_GetParam(t,f.eq,n-1)==state)
     end
    end
   elseif k=='eq' and d.name=='ATB' then
    local hp=assert(hits.customATBHPF)
    assert(hp.y+hp.h<=619*scale)
    hp.click();render(t)
    assert(R.TrackFX_GetParam(t,f.eq,13)==1)
    hits.customATBHPF.click();render(t)
    assert(R.TrackFX_GetParam(t,f.eq,13)==0)
    for _,n in ipairs({6,8,9,10,11,12})do assert(hits['custom_eq_'..(n-1)])end
    for _,n in ipairs({7,13})do
     hits[d.id..n..d.params[n].options[1]].click()
     assert(R.TrackFX_GetParam(t,f.eq,n-1)==1)
    end
   elseif k=='eq' and d.name=='EQP-1A' then
    for n=1,8 do
     local dial=assert(hits['custom_eq_'..(n-1)])
     local steps=#d.params[n].options
     if steps>0 then assert(dial.dragSteps==steps-1)
     else
      assert(not dial.dragSteps)
      dial.set(4.37)
      assert(math.abs(R.TrackFX_GetParam(t,f.eq,n-1)-4.37)<.00001)
     end
     dial.set(d.params[n].hi)
     assert(R.TrackFX_GetParam(t,f.eq,n-1)==d.params[n].hi)
     dial.set(d.params[n].default)
    end
   elseif k=='eq' and d.name=='550' then
    for j=0,1 do
     assert(R.TrackFX_GetParam(t,f.eq,0)==j)
     assert((hits.custom550BP~=nil)==(j==0))
     if j==0 then
      hits.custom550BP.click();render(t)
      assert(R.TrackFX_GetParam(t,f.eq,9)==1)
     end
     for _,n in ipairs(j==0 and {4,9} or {13,20})do
      for _,state in ipairs({1,0})do
       assert(hits[d.id..n..'Shelf']).click()
       render(t)
       assert(R.TrackFX_GetParam(t,f.eq,n-1)==state)
      end
     end
     hits.custom550.click();render(t)
     assert(R.TrackFX_GetParam(t,f.eq,9)==1)
    end
    hits.custom550BP.click();render(t)
    assert(R.TrackFX_GetParam(t,f.eq,9)==0)
   elseif k=='eq' and d.name=='A-Range' then
    for n=1,8 do
     local slider=assert(hits['custom_eq_'..(n-1)])
     assert(slider.horizontal and slider.travel==264)
     slider.set(n%2==0 and -12 or 2)
     assert(R.TrackFX_GetParam(t,f.eq,n-1)==(n%2==0 and -12 or 2))
    end
   elseif k=='comp' and d.name=='Stressor' then
    assert(d.params[5].options[6]=='10' and hits[d.id..'510'].label=='10:1')
    for i,name in ipairs(d.params[5].options)do
     hits[d.id..'5'..name].click()
     assert(R.TrackFX_GetParam(t,f.comp,4)==i-1)
     render(t)
    end
    for _,n in ipairs({6,12,13})do
     local old=R.TrackFX_GetParam(t,f.comp,n-1)
     hits[d.id..'Filter'..n].click();render(t)
     assert(R.TrackFX_GetParam(t,f.comp,n-1)==1-old)
    end
    for j,i in ipairs({1,2,2})do
     hits['customDist'..i].click();render(t)
     assert(R.TrackFX_GetParam(t,f.comp,6)==j%3)
    end
    assert(R.TrackFX_GetParam(t,f.comp,6)==0)
   elseif k=='comp' and (d.name=='1176' or d.name=='LA-2A' or d.name=='160') then
    local n=d.name=='1176' and 5 or d.name=='160' and 4 or 3
    assert(d.meter==n+1)
    for i,name in ipairs(d.params[n].options)do
     hits[d.id..n..name].click()
     assert(R.TrackFX_GetParam(t,f.comp,n-1)==i-1)
     render(t)
    end
   elseif k=='comp' and d.name=='Abbey' then
    assert(d.params[4].hi==1)
    for i,label in ipairs({'Compress','Limit','Compress'})do
     assert(hits[d.id..'4'..label]).click()
     render(t)
     assert(R.TrackFX_GetParam(t,f.comp,3)==i%2)
    end
    for j,label in ipairs({'100 ms','250 ms','500 ms','1 s','2 s','5 s'})do
     hits.custom_comp_5.set(j);render(t)
     assert(hits.custom_comp_5.help:find(label,1,true) and hits.custom_comp_5.dragSteps==5)
    end
   end
   for n,p in pairs(d.params)do
    M.custom_write(t,d,n,p.hi)
    assert(math.abs(R.TrackFX_GetParam(t,f[k],n-1)-p.hi)<.0001,d.name..n)
   end
   if k=='comp' or k=='eq' then
    hits['customIn'..k].click()
    assert(not R.TrackFX_GetEnabled(t,f[k]))
    render(t);hits['customIn'..k].click()
    assert(R.TrackFX_GetEnabled(t,f[k]))
   end
  end
 end
end
switch('4000');switch('Drums')
for _,t in ipairs({channel,bus})do
 local f=M.drum_fx(t)
 for _,pos in pairs(f.all)do
  assert(R.TrackFX_GetEnabled(t,pos)==(pos==f.busEQ or pos==f.gain or pos==f.comp or pos==f.filters or pos==f.eq))
 end
end
local skin=dofile(dir..'custom_skin.lua')({},dir)
local marks={}
skin.scale(noop,noop,noop,function(db,x,y,w,h,color)marks[db]={x=x,color=color}end)
assert(marks[20].x<marks[0].x and marks[20].color[1]>marks[0].color[1])
assert(marks[0].color[1]==marks[15].color[1])
local pos
local function inspect(level)
 local coords={}
 skin.scale(function(x,y,w,h,c)assert(x==3 and y==125 and w==158 and h==38 and c[1]==12)end,
  function(x,y,w,h,c,b)assert(x==5 and y==127 and w==154 and h==34 and c[1]==212 and b[1]==255)end,
  noop,function(db,x,y)coords[db]={x,y}end,level)
 return coords
end
local reference,gr=inspect('160'),inspect('2254')
for _,db in ipairs({0,10,20})do
 local x,y=table.unpack(gr[db])
 assert(x==reference[20-db*3][1] and y==reference[20-db*3][2])
end
local ink
gfx.set=function(r,g,b)ink={r,g,b}end
gfx.triangle=function(_,base,x,y,u)
 assert(ink[1]==.62 and ink[2]==.16 and ink[3]==.09 and base==160)
 pos=(x+u)/2
end
for _,name in ipairs({'1176','LA-2A','176','2254','2500','9146','Abbey'})do
 local d={name=name}
 assert(skin.analog(d))
 for db=0,20,5 do
  skin.needle({},d,db,0,0,1,0)
  assert(math.abs(pos-gr[db][1])<.0001)
 end
end
local vca={name='160'}
for db=-40,20,10 do
 skin.needle({},vca,db,0,0,1,0)
 assert(math.abs(pos-reference[db][1])<.0001)
end
local d={name='2254'}
assert(skin.analog(d) and not skin.analog({name='Stressor'}))
skin.needle(channel,d,0,0,0,1,0)
local rest=pos
skin.needle(channel,d,20,0,0,1,.06)
local moving=pos
skin.needle(channel,d,30,0,0,1,2)
assert(rest>moving and moving>pos and pos>3 and rest<161)
skin.needle(bus,d,0,0,0,1,2)
assert(pos==rest,'Needle must be independent on each channel')
local gray=skin.ink
assert(gray[1]==182 and gray[2]==185 and gray[3]==187 and gray.cacheBase==720)
local optical={name='737'}
assert(skin.analog(optical))
gfx.triangle=function(_,base,x,y,u)
 assert(base==176 and y>124 and y<176)
 pos=(x+u)/2
end
local previous=164
for _,db in ipairs({0,1,3,5,7,10,20,48}) do
 skin.needle({},optical,db,0,0,1,0)
 assert(pos<previous and pos>7 and (db~=3 or math.abs(pos-82)<2))
 previous=pos
end
local gbus={name='G-Bus'}
local ticks,labels={},{}
assert(skin.analog(gbus))
skin.scale(function(x,y,w,h)assert(x==7 and y==125 and w==150 and h==36)end,
 function(x,y,w,h,a,b)
  assert(x==8 and y==126 and w==148 and h==34)
  for i=1,3 do assert(a[i]==0 and b[i]<20)end
 end,function(x,y,u,v,c)
  assert(c==gray)
  ticks[#ticks+1]=x
 end,function(db,x,y,w,h,c)
  assert(db==4*#labels and x==ticks[db+1] and c==gray)
  labels[#labels+1]=db
 end,gbus.name)
assert(#ticks==21 and #labels==6)
gfx.triangle=function(_,base,x,y,u)
 assert(ink[1]==gray[1]/255 and ink[2]==gray[2]/255 and ink[3]==gray[3]/255 and base==160)
 pos=(x+u)/2
end
for db=0,20 do
 skin.needle({},gbus,db,0,0,1,0)
 assert(math.abs(pos-ticks[db+1])<.0001 and (db==0 or pos>ticks[db]))
end
skin.needle(channel,gbus,0,0,0,1,0)
skin.needle(channel,gbus,20,0,0,1,.06)
assert(math.abs(pos-(ticks[21]-(ticks[21]-ticks[1])*math.exp(-.06/.12)))<.0001)
-- The host selects channel and bus together. Exercise the actual menu and In callbacks.
gfx.set,gfx.triangle=noop,noop
local other={fx={},ext={['P_EXT:EhrinStageMixer.active_mode']='4000'}}
tracks[3]=other
for _,slot in ipairs({'comp','eq'})do
 gfx.showmenu=function()return 1 end
 M.custom_menu(channel,slot)
 local first=M.drum_fx(channel).models[slot]
 assert(first and M.drum_fx(bus).models[slot]==first and #other.fx==0)
 M.custom_select(bus,slot,nil)
 M.custom_menu(channel,slot)
 assert(M.drum_fx(bus).models[slot]==first)
 R.IsTrackSelected=function()return false end
 gfx.showmenu=function()return 2 end
 M.custom_menu(bus,slot)
 R.IsTrackSelected=function()return true end
 local second=M.drum_fx(bus).models[slot]
 assert(second~=first and M.drum_fx(channel).models[slot]==first)
 R.TrackFX_SetEnabled(channel,M.drum_fx(channel)[slot],true)
 R.TrackFX_SetEnabled(bus,M.drum_fx(bus)[slot],false)
 for _,on in ipairs({false,true})do
  render(channel)
  hits['customIn'..slot].click()
  for _,t in ipairs({channel,bus})do
   local f=M.drum_fx(t)[slot]
   assert(R.TrackFX_GetEnabled(t,f)==on and M.custom_active(t,f)==on)
  end
 end
 assert(M.drum_fx(bus).models[slot]==second and #other.fx==0)
 local f=M.drum_fx(bus)[slot]
 local guid=R.TrackFX_GetFXGUID(bus,f)
 local value=R.TrackFX_GetParam(bus,f,0)
 gfx.showmenu=function(menu)return 1+select(2,menu:gsub('|',''))end
 M.custom_menu(channel,slot)
 assert(not M.drum_fx(channel).models[slot] and not M.drum_fx(bus).models[slot])
 assert(not R.TrackFX_GetEnabled(bus,f))
 M.custom_select(bus,slot,second)
 assert(R.TrackFX_GetFXGUID(bus,M.drum_fx(bus)[slot])==guid and R.TrackFX_GetParam(bus,f,0)==value)
end
tracks[3]=nil
M.toggle_bus(channel)
assert(M.is_bus(channel) and M.is_bus(bus))
render(channel)
assert(hits.busCurve and hits.busIn and R.TrackFX_GetEnabled(channel,M.drum_fx(channel).busEQ))
do
 local old=M.drum_fx(channel)
 M.custom_select(channel,'busEQ',nil)
 M.drum_stage(channel)
 assert(not M.drum_fx(channel).busEQ and not R.TrackFX_GetEnabled(channel,old.busEQ))
 render(channel);assert(not hits.busIn and not hits.busCurve)
 M.custom_select(channel,'busEQ',old.models.busEQ)
 assert(M.drum_ready(channel) and R.TrackFX_GetEnabled(channel,M.drum_fx(channel).busEQ))
end
assert(M.drum_width(bus,false)==164 and M.custom_section(bus,32,60)=='busEQ')
assert(M.custom_section(bus,55,120)=='comp' and M.custom_section(bus,55,377)=='eq')
function R.GetTrackName(t)return true,t.name or 'Track' end
bus.name='Sub-master';M.end_frame();assert(M.drum_width(bus,false)==164)
bus.name='Sub-Master';M.end_frame()
assert(M.custom_sub(bus) and not M.custom_sub(channel))
local function choose(k,name)
 gfx.showmenu=function(menu)
  local i=0
  for label in menu:gmatch('[^|]+')do
   i=i+1
   if label:gsub('^!','')==name then return i end
  end
  error('Missing '..k..' '..name)
 end
 M.custom_menu(bus,k)
end
-- A graph opens the instance in its own bank even with duplicated processors.
do
 choose('comp','5-Band Comp');choose('compB','5-Band Comp');choose('compC','True Peak Limit')
 local show,get=R.TrackFX_Show,R.TrackFX_GetFloatingWindow
 R.TrackFX_GetFloatingWindow=noop
 for _,size in ipairs({{1920,1080},{1366,768},{1280,720}})do
  render(bus,(size[2]-48)/1000)
  local shown={}
  R.TrackFX_Show=function(t,i,flag)assert(t==bus and flag==3);shown[#shown+1]=i end
  hits.bandGraph.click();hits.compBbandGraph.click();hits.compClimitGraph.click()
  local fx=M.drum_fx(bus)
  assert(fx.comp~=fx.compB and shown[1]==fx.comp and shown[2]==fx.compB and shown[3]==fx.compC)
 end
 R.TrackFX_Show,R.TrackFX_GetFloatingWindow=show,get
end
-- The two 901 II panels on a sub-master must never share a page or an editor.
do
 choose('eqA','901 II');choose('eq','901 II')
 render(bus)
 hits.eqAcustom901Page2.click();hits.custom901Page3.click()
 render(bus)
 assert(hits.eqAcustom_eq_8 and hits.custom_eq_16 and not hits.custom_eq_8)
 assert(hits.eqAcustom901Open.x<164 and hits.custom901Open.x>164)
 local slots=M.drum_fx(bus)
 local a,b=R.TrackFX_GetParam(bus,slots.eqA,34),R.TrackFX_GetParam(bus,slots.eq,34)
 hits.eqAcustom901Spec.click()
 assert(R.TrackFX_GetParam(bus,slots.eqA,34)==1-a and R.TrackFX_GetParam(bus,slots.eq,34)==b)
 hits.eqAcustom901Spec.click()
 local show,get=R.TrackFX_Show,R.TrackFX_GetFloatingWindow
 R.TrackFX_GetFloatingWindow=noop
 local shown={}
 R.TrackFX_Show=function(t,i,flag)assert(t==bus and flag==3);shown[#shown+1]=i end
 hits.eqAcustom901Open.click();hits.custom901Open.click()
 assert(shown[1]==M.drum_fx(bus).eqA and shown[2]==M.drum_fx(bus).eq)
 R.TrackFX_Show,R.TrackFX_GetFloatingWindow=show,get
end
for _,k in ipairs({'compC','eq','compB','eqA','comp'})do
 choose(k,k:sub(1,2)=='eq' and 'Exciter' or 'LA-2A')
end
M.drum_stage(bus)
-- Use the Custom analog movement. Only the two history values are digital.
do
 local oldBlit,oldLine,oldText=gfx.blit,gfx.line,gfx.drawstr
 local savedDB,savedMeter=M.amp_db,M.meter_read
 local peak,face,needles,labels,z
 gfx.blit=function(slot)assert(slot~=709)end
 gfx.line=function(x,y,tx,ty)
  if math.abs(x-82*z)<.001 and (math.abs(y-84*z)<.001 or math.abs(y-232*z)<.001) and ty<y then
   needles[#needles+1]={tx/z,ty/z}
  end
 end
 gfx.drawstr=function(str)labels[str]=gfx.y;if str=='Momentary' then face=true end end
 M.amp_db=function()return peak end
 M.meter_read=function()return {m=-12,s=-36,i=-16,peak=-1}end
 for _,size in ipairs({{1920,1080},{1366,768},{1280,720}})do
  z=(size[2]-48)/1000
  for _,level in ipairs({-6,-90})do
   peak,face,needles,labels=level,false,{},{}
   render(master,z)
   assert(face and #needles==2 and needles[1][2]<needles[2][2])
   if peak==-90 then assert(needles[1][1]<27 and needles[2][1]<27)
   else assert(needles[1][1]>109 and needles[2][1]<55)end
   assert(labels.Momentary<labels['Short-Term'] and labels['Short-Term']<labels.Integrated)
   assert(labels['True Peak']==labels.Integrated and labels.dBTP and labels.LUFS)
   assert(not labels['-12.0'] and not labels['-36.0'])
   assert(labels['-16.0']==labels['-1.0'] and labels['-16.0']>340*z)
   assert(hits.meterReset.y>444*z and hits.output.y==hits.meterReset.y)
   assert(hits.viewTape and hits.viewTape.y>hits.output.y+hits.output.h and hits.viewTape.y+hits.viewTape.h<513*z)
   local read,draw,count=M.meter_read,gfx.drawstr,0
   M.meter_read=function()return {}end
   gfx.drawstr=function(s)if s==utf8.char(0x2014) and math.abs(gfx.y-labels['-16.0'])<1 then count=count+1 end end
   render(master,z)
   assert(count==2,'Expected dashes for Integrated and True Peak before measurement')
   M.meter_read,gfx.drawstr=read,draw
   face=false;render(bus,z);assert(not face)
  end
 end
 gfx.blit,gfx.line,gfx.drawstr=oldBlit,oldLine,oldText
 M.amp_db,M.meter_read=savedDB,savedMeter
end
local b=M.drum_fx(bus)
assert(b.busEQ<b.comp and b.comp<b.eqA and b.eqA<b.compB and b.compB<b.tape and b.tape<b.eq and b.eq<b.compC)
for _,z in ipairs({.7,1,1.5,2})do
 render(bus,z)
 for i,key in ipairs({'custom_comp_0','eqAcustom_eq_0','compBcustom_comp_0','custom_eq_0','compCcustom_comp_0'})do
  local h=assert(hits[key],key)
  assert((h.x<164*z)==(i<=3),key)
  local k=M.custom_section(bus,(h.x+h.w/2)/z,(h.y+h.h/2)/z)
  assert(k==({'comp','eqA','compB','eq','compC'})[i],key)
  h.set(20+i)
 end
 for i,k in ipairs({'comp','eqA','compB','eq','compC'})do
  assert(R.TrackFX_GetParam(bus,b[k],0)==20+i,k)
 end
end
-- Only standard strips expose Pre. Swapping preserves intervening inserts.
local function check_swap(t,key,comp,eq)
 local chain=M.drum_fx(t)
 local lo,hi=chain[comp],chain[eq]
 assert(lo<hi)
 local guids={}
 for i=0,#t.fx-1 do guids[i]=R.TrackFX_GetFXGUID(t,i) end
 for j=1,2 do
  render(t)
  assert(hits[key]).click()
  guids[lo],guids[hi]=guids[hi],guids[lo]
  for i=0,#t.fx-1 do assert(R.TrackFX_GetFXGUID(t,i)==guids[i],key..i)end
  assert(M.custom_pre(t,M.drum_fx(t),eq)==(j==1))
  for _,z in ipairs({.7,1,1.5,2})do
   render(t,z)
   local q=hits[key]
   local c=hits.customIncomp
   assert(M.custom_section(t,(q.x+q.w/2)/z,(q.y+q.h/2)/z)==eq)
   assert(M.custom_section(t,(c.x+c.w/2)/z,(c.y+c.h/2)/z)==comp)
   assert((q.y<c.y)==(j==1))
  end
 end
end
assert(not hits.eqAcustomPre and not hits.customPre)
render(bus)
hits.eqAcustomExciterIn1.click()
hits.customExciterIn2.click()
assert(R.TrackFX_GetParam(bus,b.eqA,6)==0 and R.TrackFX_GetParam(bus,b.eqA,7)==1)
assert(R.TrackFX_GetParam(bus,b.eq,6)==1 and R.TrackFX_GetParam(bus,b.eq,7)==0)
hits.compBcustomIncomp.click()
assert(not R.TrackFX_GetEnabled(bus,b.compB) and R.TrackFX_GetEnabled(bus,b.compC))
choose('compB','SMC 2BM')
choose('compC','33609 / C')
choose('eq','550')
render(bus)
choose('compB','LA-2A')
assert(R.TrackFX_GetParam(bus,M.drum_fx(bus).compB,0)==23 and not R.TrackFX_GetEnabled(bus,M.drum_fx(bus).compB))
for i,k in ipairs({'comp','compB','compC'})do
 choose(k,'Compactor');render(bus)
 local key=(k=='comp' and '' or k)..'custom_comp_0'
 assert(hits[key].kind=='fader')
 hits[key].set(i*4)
end
local compact=M.drum_fx(bus)
for i,k in ipairs({'comp','compB','compC'})do
 assert(R.TrackFX_GetParam(bus,compact[k],0)==i*4)
end
bus.name='Music';M.end_frame()
assert(not M.drum_ready(bus))
R.MarkProjectDirty(0)
M.sync_classic_tracks(0,false)
render(bus)
assert(hits.volume.kind=='fader' and hits.busCurve and M.drum_width(bus,false)==164)
assert(not M.drum_fx(bus).compC and not R.TrackFX_GetEnabled(bus,compact.compC))
M.toggle_bus(bus)
assert(not M.is_bus(channel) and not M.is_bus(bus))
-- Unassigned slots get the Sub-Master defaults only while named Sub-Master.
for _,k in ipairs({'comp','eq','busEQ'})do channel.ext['P_EXT:EhrinStageMixer.custom_'..k]=nil end
-- Naming a regular input works even with an explicit normal role.
channel.name='Sub-Master';M.end_frame();R.MarkProjectDirty(0)
M.sync_classic_tracks(0,false)
assert(M.drum_width(channel,false)==328 and M.is_sub(channel))
for _,z in ipairs({.7,1,1.5,2,2.3})do
 render(bus,z)
 local standard=hits
 render(channel,z)
 for _,key in ipairs({'pan','volume','volumeText','plugins','routing','sends','record','solo','mute','monitor','polarity'})do
  local a,b=assert(standard[key],key),assert(hits[key],key)
  assert(a.kind==b.kind and math.abs(b.x-a.x-164*z)<.01 and math.abs(a.y-b.y)<.01,key)
  assert(math.abs(a.w-b.w)<.01 and math.abs(a.h-b.h)<.01,key)
 end
 assert(hits.compBcustomIncomp.x<164*z and hits.compBcustomIncomp.y>719*z)
 assert(hits.compCcustom_comp_0.x>=164*z and hits.compCcustom_comp_0.y<619*z)
 assert(M.custom_section(channel,300,45)=='tape' and M.custom_section(channel,300,102)=='eq' and M.custom_section(channel,40,101)=='busEQ')
 assert(M.custom_section(channel,300,618)=='compC' and not M.custom_section(channel,300,619))
 for key,h in pairs(hits)do
  if key:match('^custom_tape_') or key=='customIntape' or key=='satPage' or key=='satBank' then
   assert(h.x>=164*z and h.y>=0 and h.y+h.h<=102*z,key)
  elseif h.x>=164*z then assert(h.y>=102*z-.01,key)end
 end
 render(master,z);hits.viewTape.click();render(channel,z)
 for page,control in ipairs({'tape_high','tape_slot24'})do
  hits['tape_page'..page].click();render(channel,z)
  assert(hits[control],control)
  for key,h in pairs(hits)do
   assert(h.x+h.w<=200.01*z and (key:match('^tape_') or key=='select'),key)
  end
 end
 for _,v in ipairs({50,250,500,800})do
  assert(not M.channelSection(channel,80,v))
 end
 assert(not M.channelSection(bus,50,50))
 render(master,z);hits.viewTape.click()
end
render(channel)
do
 local f=M.drum_fx(channel)
 assert(hits.custom_gain_0 and hits.custom_filters_0 and hits.custom_filters_1 and hits.customInfilters)
 assert(M.custom_section(channel,109,619)=='filters' and M.custom_section(channel,110,718)=='gain' and M.custom_section(channel,40,100)=='busEQ')
 local expected={'7-Band Parametric EQ','LA-2A','BAX','Mid/Side','Silky','SMC 2BM','Exciter','EQP-1A','Compactor'}
 local last=-1
 for i,k in ipairs({'busEQ','comp','eqA','filters','gain','compB','tape','eq','compC'})do
  assert(f.models[k].name==expected[i] and f[k]>last,k)
  assert(R.TrackFX_GetEnabled(channel,f[k]),k)
  last=f[k]
 end
 assert(not M.drum_fx(bus).models.tape)
 assert(hits.custom_tape_3.value==3000 and not hits.custom_tape_0)
 assert(hits.satBank.label=='Exciter On' and hits.satBank.x+hits.satBank.w<hits.customIntape.x)
 assert(hits.customIntape.x==hits.customIneq.x)
 hits.custom_tape_3.set(4250)
 hits.satBank.click()
 assert(R.TrackFX_GetParam(channel,f.tape,7)==0 and R.TrackFX_GetParam(channel,f.tape,6)==1)
 hits.satPage.click();render(channel)
 assert(hits.custom_tape_0.value==50 and hits.custom_tape_1.value==110 and not hits.custom_tape_3)
 assert(hits.satBank.label=='Big Bottom On' and hits.customIntape.x==hits.customIneq.x)
 hits.satBank.click()
 assert(R.TrackFX_GetParam(channel,f.tape,6)==0 and R.TrackFX_GetParam(channel,f.tape,3)==4250)
 hits.custom_tape_0.set(36);hits.custom_tape_1.set(62)
 assert(R.TrackFX_GetParam(channel,f.tape,0)==36 and R.TrackFX_GetParam(channel,f.tape,1)==62)
 assert(M.custom_section(channel,300,45,true)=='tape')
 local targets=M.control_targets
 M.control_targets=function()return {channel}end
 local guid=R.TrackFX_GetFXGUID(channel,f.filters)
 hits.custom_gain_0.set(4)
 M.custom_select(channel,'gain',nil)
 M.drum_stage(channel)
 assert(not M.drum_fx(channel).gain and M.drum_fx(channel).filters<M.drum_fx(channel).compB)
 M.custom_select(channel,'gain',f.models.gain)
 assert(M.drum_fx(channel).gain>f.filters and R.TrackFX_GetParam(channel,M.drum_fx(channel).gain,0)==4)
 assert(R.TrackFX_GetFXGUID(channel,M.drum_fx(channel).filters)==guid)
 hits.custom_filters_0.set(3)
 local menu=gfx.showmenu
 for _,name in ipairs({'Stereo Width','Gate/Exp','Sine Kick','Mid/Side'})do
  gfx.showmenu=function(items)
   local i=0
   for label in items:gmatch('[^|]+')do
    i=i+1
    if label:gsub('^!','')==name then return i end
   end
   error(name)
  end
  M.custom_menu(channel,'filters')
  local now=M.drum_fx(channel)
  assert(now.gain>now.filters and now.filters>now.eqA and now.models.filters.name==name)
  for _,size in ipairs({{1920,1080},{1366,768},{1280,720}})do
   render(channel,(size[2]-48)/1000)
   assert(hits.customInfilters)
  end
 end
 gfx.showmenu=menu
 assert(R.TrackFX_GetFXGUID(channel,M.drum_fx(channel).filters)==guid and R.TrackFX_GetParam(channel,M.drum_fx(channel).filters,0)==3)
 f=M.drum_fx(channel)
 local bounds={gain={110,641,164,719},filters={0,641,110,719},busEQ={0,22,164,102},comp={0,124,164,337},eqA={0,359,164,619},
  compB={0,741,164,954},tape={164,22,328,102},eq={164,124,328,384},compC={164,406,328,619}}
 local oldSet,oldRect,ow,oh=gfx.set,gfx.rect,gfx.w,gfx.h
 local tint,shades
 gfx.set=function(r,g,b,a)tint=r==0 and g==0 and b==0 and a==.56 end
 gfx.rect=function(x,y,w,h)
  if tint then shades[#shades+1]={x,y,x+w,y+h} end
 end
 for _,size in ipairs({{1920,1080},{1366,768},{1280,720},{1920,1798}})do
  gfx.w,gfx.h=size[1],size[2]
  local z=(gfx.h-48)/1000
  for k,box in pairs(bounds)do
   M.custom_shortcut(channel,k,false)
   assert(not R.TrackFX_GetEnabled(channel,f[k]),k)
   shades={};render(channel,z)
   assert(#shades==2,k)
   local header,body=shades[1],shades[2]
   assert(header[1]==body[1] and header[3]==body[3] and header[4]==body[2],k)
   assert(header[2]==math.floor((box[2]-22)*z+.5),k)
   for i,v in ipairs(box)do assert(body[i]==math.floor(v*z+.5),k)end
   M.custom_shortcut(channel,k,false)
   assert(R.TrackFX_GetEnabled(channel,f[k]),k)
   shades={};render(channel,z);assert(#shades==0,k)
  end
 end
 M.custom_shortcut(channel,'compC',true)
 for _,size in ipairs({{1920,1080},{1280,720}})do
  gfx.w,gfx.h=size[1],size[2]
  local z=(gfx.h-48)/1000
  shades={};render(channel,z)
  assert(#shades==0 and not M.drum_fx(channel).models.compC)
 end
 gfx.set,gfx.rect,gfx.w,gfx.h=oldSet,oldRect,ow,oh
 M.custom_shortcut(channel,'busEQ',true)
 assert(not M.drum_fx(channel).busEQ and not R.TrackFX_GetEnabled(channel,f.busEQ))
 M.custom_shortcut(channel,'tape',true)
 assert(not M.drum_fx(channel).tape and not R.TrackFX_GetEnabled(channel,f.tape))
 M.control_targets=targets
 M.drum_stage(channel)
 assert(not M.drum_fx(channel).models.compC)
end
channel.name='Lead';M.end_frame();R.MarkProjectDirty(0)
M.sync_classic_tracks(0,false)
assert(M.drum_width(channel,false)==164 and not M.is_bus(channel))
assert(not M.drum_fx(channel).comp and not M.drum_fx(channel).eq)
render(channel);assert(not hits.busCurve and hits.volume.kind=='fader')
do
 local caps,dim,mul,blit=art.caps,gfx.getimgdim,gfx.muladdrect,gfx.blit
 art.caps=dofile(dir..'atb_caps.lua')
 local tinted,slot
 gfx.getimgdim=function(id)if id==1015 then return -1,-1 end return dim(id)end
 gfx.muladdrect=function(x,y,w,h,r,g,b,...)
  if gfx.dest==1015 then tinted=r==.28 and g==r and b==r end
  return mul(x,y,w,h,r,g,b,...)
 end
 gfx.blit=function(id,...)
  if id==1015 or id==1014 then slot=id end
  return blit(id,...)
 end
 for _,size in ipairs({{1920,1080},{1366,768},{960,640}})do
  for _,name in ipairs({'Click','Sum','Analog','Digital','Returns'})do
   channel.name=name;slot=nil;tinted=false
   render(channel,(size[2]-43)/1000)
   assert(slot==1015 and tinted,name)
  end
  for _,name in ipairs({'Click Track','Sum 2','analog','Digital In','Return','Lead'})do
   channel.name=name;slot=nil;tinted=false
   render(channel,(size[2]-43)/1000)
   assert(slot==1014 and not tinted,name)
  end
 end
 art.caps,gfx.getimgdim,gfx.muladdrect,gfx.blit=caps,dim,mul,blit
end
do
 local saved=gfx
 local expected,correct,draws
 local images={[0]=true}
 gfx={
  dest=-1,
  getimgdim=function(id)if images[id] then return 54,117 end return -1,-1 end,
  setimgdim=function(id)assert(not images[id]);images[id]=true end,
  muladdrect=noop,
  blit=function(id)
   if gfx.dest==-1 then
    assert(images[id]=='ready')
    draws=draws+1
   else assert(id==0) end
  end,
  set=function(r,g,b,a)correct=r==expected[1]/255 and g==expected[2]/255 and b==expected[3]/255 and a==1 end,
  rect=function(x,y,w,h)
   assert(gfx.dest~=-1 and correct and x==1 and x+w==53 and y+h/2==58.5)
   images[gfx.dest]='ready'
  end
 }
 local caps=dofile(dir..'atb_caps.lua')
 for _,size in ipairs({{1920,1080},{1366,768},{960,640},{3840,2160}})do
  local z=(size[2]-43)/1000
  for _,masterCap in ipairs({true,false})do
   for _,offset in ipairs({.1,.49,.51,.9})do
    local function check(color,...)
     draws,correct,expected=0,false,color
     caps.fader(...)
     assert(draws==1)
    end
    local x=size[1]/2+offset
    check({255,255,255},masterCap,not masterCap,x,40,z*.65,25*z,44*z,false,true)
    check({255,255,255},masterCap,not masterCap,x,40,z*1000/1440)
    check({0,0,0},false,false,x,40,z*.65,25*z,44*z,true,true)
    check(art.customInk,false,false,x,40,z*.65,25*z,44*z,false,true,art.customInk)
   end
  end
 end
 gfx=saved
 print('PASS: Custom and ATB indicator colors and bounds at fractional positions')
end
M.custom_select(channel,'comp',M.drum_id('Ehrin/custom_comp_1176.jsfx'))
M.custom_select(channel,'eq',M.drum_id('Ehrin/custom_eq_550.jsfx'))
for j=1,3 do R.TrackFX_AddByName(channel,'Manual '..j,false,-1000-M.drum_fx(channel).eq)end
check_swap(channel,'customPre','comp','eq')
print('PASS: Custom menus, linked insertion, Comp In, EQ In, Bus, recall and layouts at four scales')
-- Independent compact EQ and saturation slots in Custom.
do
 local oldShow,oldGet,oldTargets,oldMenu=R.TrackFX_Show,R.TrackFX_GetFloatingWindow,M.control_targets,gfx.showmenu
 M.control_targets=function(t)return {t}end
 R.TrackFX_GetFloatingWindow=noop
 local function pick(t,k,n)
  gfx.showmenu=function(s)
   assert(s:gsub('!','')==(k=='busEQ' and 'ReaEQ|7-Band Parametric EQ|No Module' or 'Silky|Transformer Saturation|Color|Vintage Exciter|Exciter / Big Bottom|No Module'),s)
   return n
  end
  M.custom_menu(t,k)
  return M.drum_fx(t)
 end
 local function graph(t)
  local f=M.drum_fx(t)
  local shown
  R.TrackFX_Show=function(tr,i,mode)assert(tr==t and mode==3);shown=i end
  for _,h in ipairs({1080,768,720})do
   render(t,(h-48)/1000)
   hits.busCurve.click()
   assert(shown==f.busEQ and hits.busIn)
  end
 end
 local function seven(t)
  local orig=M.drum_fx(t)
  local guid=R.TrackFX_GetFXGUID(t,orig.busEQ)
  local f=pick(t,'busEQ',2)
  local index=f.busEQ
  assert(f.models.busEQ.editor=='seven' and R.TrackFX_GetEnabled(t,index))
  assert(not R.TrackFX_GetEnabled(t,f.all.customBusEQ))
  assert(index~=f.eq and index~=f.eqA)
  graph(t)
  local function measure(last)return curve.read(R,t,index,last,'seven')end
  local v=measure()
  assert(#v==7 and math.abs(curve.response(v,1000))<.001 and measure(v)==v)
  local function set(p,value)R.TrackFX_SetParam(t,index,p,value)end
  set(16,6)
  local edited=measure(v)
  assert(edited~=v and math.abs(curve.response(edited,1000)-6)<.001)
  set(19,0);assert(#measure()==6)
  set(19,1);set(35,2);assert(math.abs(curve.response(measure(),1000)-8)<.001)
  set(35,0)
  for kind=1,5 do
   set(18,kind)
   local db=curve.response(measure(),1000)
   assert(kind<=2 and math.abs(db)<.001 or kind>=3 and kind<=4 and math.abs(db-3)<.001 or kind==5 and db< -90,kind..' '..db)
  end
  set(18,0)
  local nextGUID=R.TrackFX_GetFXGUID(t,index)
  hits.busIn.click();assert(not R.TrackFX_GetEnabled(t,index))
  f=pick(t,'busEQ',1)
  assert(R.TrackFX_GetFXGUID(t,f.busEQ)==guid)
  graph(t)
  f=pick(t,'busEQ',2)
  assert(R.TrackFX_GetFXGUID(t,f.busEQ)==nextGUID and R.TrackFX_GetParam(t,f.busEQ,16)==6 and not R.TrackFX_GetEnabled(t,f.busEQ))
  graph(t);hits.busIn.click()
  local empty=pick(t,'busEQ',3)
  assert(not empty.busEQ and not R.TrackFX_GetEnabled(t,index))
  M.drum_stage(t)
  for _,h in ipairs({1080,768,720})do
   render(t,(h-48)/1000)
   assert(not hits.busIn and not hits.busCurve)
  end
  f=pick(t,'busEQ',2)
  assert(R.TrackFX_GetFXGUID(t,f.busEQ)==nextGUID and R.TrackFX_GetParam(t,f.busEQ,16)==6)
  if M.custom_sub(t) then assert(f.eqA<f.filters and f.filters<f.gain and f.gain<f.compB)end
  graph(t)
  return f
 end
 M.toggle_bus(bus,{bus})
 M.custom_select(bus,'eq',M.drum_id('Ehrin/custom_eq_7-Band_Parametric_EQ.jsfx'))
 local other=M.drum_fx(bus).eq
 R.TrackFX_SetParam(bus,other,16,-3)
 local f=seven(bus)
 assert(R.TrackFX_GetParam(bus,f.eq,16)==-3 and f.busEQ<f.eq)
 local t={fx={},ext={}}
 tracks={t}
 M.toggle_effect(t,{t})
 gfx.showmenu=function(menu)
  local i=0
  for leaf in menu:gmatch('[^|]+')do
   if not leaf:match('^>') then i=i+1;if leaf:gsub('^<?!?','')=='DrumVerb' then return i end end
  end
 end
 M.custom_menu(t,'effect')
 render(t);hits.customPre.click()
 f=seven(t);assert(f.effect<f.busEQ)
 hits.customPre.click();f=pick(t,'busEQ',1);assert(f.busEQ<f.effect)
 f=pick(t,'busEQ',2);assert(f.busEQ<f.effect)
 M.toggle_effect(t,{t})
 t.name='Sub-Master';M.end_frame();R.MarkProjectDirty(0)
 M.sync_classic_tracks(0,false)
 assert(M.custom_sub(t))
 assert(R.TrackFX_GetParam(t,M.drum_fx(t).busEQ,16)==6)
 R.TrackFX_SetParam(t,M.drum_fx(t).busEQ,16,0)
 pick(t,'busEQ',1)
 f=seven(t)
 f=pick(t,'tape',1);render(t)
 local tapeGUID=R.TrackFX_GetFXGUID(t,f.tape)
 hits.custom_tape_0.set(36)
 f=pick(t,'tape',2)
 assert(f.compB<f.tape and f.tape<f.eq and f.models.tape.editor=='transformer')
 for _,h in ipairs({1080,768,720})do
  render(t,(h-48)/1000)
  for n=0,2 do hits['custom_tape_'..n].set(20+n) end
  assert(not hits.transformerOpen)
 end
 hits.transformerDrive.click()
 for i,v in ipairs({20,21,22,1})do assert(R.TrackFX_GetParam(t,f.tape,i-1)==v)end
 local count=#t.fx
 f=pick(t,'tape',1)
 assert(R.TrackFX_GetFXGUID(t,f.tape)==tapeGUID and R.TrackFX_GetParam(t,f.tape,0)==36)
 f=pick(t,'tape',2)
 assert(#t.fx==count and R.TrackFX_GetParam(t,f.tape,3)==1 and not R.TrackFX_GetEnabled(t,f.all.Tape))
 assert(M.drum_ready(t))
 for n=3,4 do
  f=pick(t,'tape',n)
  assert(f.models.tape.name==(n==3 and 'Color' or 'Vintage Exciter'))
  assert(R.TrackFX_GetEnabled(t,f.tape) and f.tape>f.compB and f.tape<f.eq)
  for _,h in ipairs({1080,768,720})do
   render(t,(h-48)/1000)
   assert(not hits.satOpen)
   assert(hits.satMode and hits.custom_tape_0 and hits.custom_tape_1)
   assert((hits.custom_tape_2~=nil)==(n==4))
  end
  local function v(i)return R.TrackFX_GetParam(t,f.tape,i)end
  assert(v(0)==0 and v(1)==0 and v(2)==(n==3 and 1 or 0))
  hits.custom_tape_0.set(6.5);hits.custom_tape_1.set(-4)
  hits.satMode.click()
  assert(v(0)==6.5 and v(1)==-4 and v(n-1)==(n==3 and 0 or 1))
  if n==4 then hits.custom_tape_2.set(3.5);assert(v(2)==3.5)end
 end
 local total=#t.fx
 f=pick(t,'tape',3)
 assert(R.TrackFX_GetParam(t,f.tape,2)==0 and R.TrackFX_GetParam(t,f.tape,1)==-4)
 f=pick(t,'tape',4)
 assert(R.TrackFX_GetParam(t,f.tape,2)==3.5 and R.TrackFX_GetParam(t,f.tape,3)==1)
 assert(#t.fx==total and M.drum_ready(t))
 for n=1,5 do
  f=pick(t,'tape',n)
  local id=R.TrackFX_GetFXGUID(t,f.tape)
  for _,h in ipairs({1080,768,720})do
   render(t,(h-48)/1000)
   local switch=hits.customIntape
   local mode=hits.satMode or hits.transformerDrive
   assert(switch and (not mode or mode.x+mode.w<switch.x))
   switch.click();assert(not R.TrackFX_GetEnabled(t,f.tape))
   render(t,(h-48)/1000);hits.customIntape.click()
   assert(R.TrackFX_GetEnabled(t,f.tape))
  end
  local empty=pick(t,'tape',6)
  M.drum_stage(t);render(t,1)
  assert(not empty.tape and not M.drum_fx(t).models.tape and not hits.customIntape and not hits.custom_tape_0)
  assert(not R.TrackFX_GetEnabled(t,f.tape) and M.drum_ready(t))
  f=pick(t,'tape',n)
  assert(R.TrackFX_GetFXGUID(t,f.tape)==id and R.TrackFX_GetEnabled(t,f.tape) and #t.fx==total)
 end
 R.TrackFX_Show,R.TrackFX_GetFloatingWindow,M.control_targets,gfx.showmenu=oldShow,oldGet,oldTargets,oldMenu
 print('PASS: Custom EQ graphs, popup targeting, Effect Pre, saturation writes and independent recall')
end

""")
