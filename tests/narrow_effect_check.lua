-- Reuse the mixer and real selection/write callbacks from drums_check.py.
return function(dir,M,R,art)
 local hits={}
 local function noop()end
 local function register(item,x,y,w,h)
  local key=item.key:sub(#R.GetTrackGUID(item.track)+1)
  assert(not hits[key],key)
  assert(x>=0 and y>=0 and w>0 and h>0 and x+w<=56.01,key)
  item.x,item.y,item.w,item.h=x,y,w,h
  hits[key]=item
 end
 local cache=dofile(dir..'panel_cache.lua')(register)
 local A={R=R,E=M,art=art,cache=cache,setfont=noop,fold={active=noop}}
 A.hit=function(item,x,y,w,h)if not cache.capture(item,x,y,w,h) then register(item,x,y,w,h)end end
 dofile(dir..'narrow.lua')(A,dir)
 art.nameInk=function()return {10,10,10},true end
 art.caps=dofile(dir..'atb_caps.lua')
 art.stripOutput=dofile(dir..'strip_output.lua')(A,dir)
 local draw=dofile(dir..'narrow_effect.lua')(A,dir)
 return function(t)
  local oldClock,oldDim,oldSet,oldName,oldCaption=R.time_precise,gfx.getimgdim,gfx.setimgdim,M.name,M.center_caption
  local dims={}
  local oldColor,background=M.color,art.stripOutput.background
  local tint={80,120,200}
  local originalCap=art.caps.fader
  local caps=0
  art.caps.fader=function(master,bus,x,y,z,w,h,effect,custom)
   assert(not master and not bus and effect and custom,'Expected yellow Custom Effect cap')
   caps=caps+1
   return originalCap(master,bus,x,y,z,w,h,effect,custom)
  end
  local paints=0
  M.color=function()return tint end
  art.stripOutput.background=function(mode,...)
   assert(mode=='Drums')
   paints=paints+1
   return background(mode,...)
  end
  R.time_precise=function()return 1 end
  gfx.getimgdim=function(i)if dims[i] then return table.unpack(dims[i])end return 32,44 end
  gfx.setimgdim=function(i,w,h)dims[i]={w,h}end
  M.name=function(t)return t.name or 'Return'end
  M.center_caption=noop
  local fx=M.drum_fx(t)
  local d=fx.models.effect
  local function frame(h)
   hits={}
   caps=0
   draw(t,0,0,56,h,1,h/1000)
   assert(caps==1,'Expected one live Effect cap')
   assert(hits.fxMenu and hits.fxIn and hits.solo and hits.mute and hits.pan and hits.volume and hits.select)
   assert(hits.solo.y+hits.solo.h<hits.pan.y and hits.volume.y>hits.pan.y+hits.pan.h)
   for k,item in pairs(hits)do
    if k:match('^fxKey') or k:match('^fxKnob') then
     assert(item.y>=hits.fxIn.y+hits.fxIn.h-.01 and item.y+item.h<=hits.solo.y+.01,k)
    end
   end
  end
  for _,h in ipairs({1037,725,677})do
   frame(h)
   local initial=paints
   frame(h)
   assert(paints==initial,'Static narrow FX panel redrawn')
   tint[1]=tint[1]+1
   frame(h)
   assert(paints==initial+1,'Stale narrow FX tint')
   local count=0
   for key,item in pairs(hits)do
    if key:match('^fxKnob')then
     count=count+1
     local n=assert(tonumber(key:sub(#d.id+7)))
     local v=item.value==item.lo and item.hi or item.lo
     if d.splitter then v=n==1 and 180 or 3000 end
     item.set(v)
     assert(math.abs(R.TrackFX_GetParam(t,fx.effect,n-1)-v)<.001,d.name..' '..key)
     item.set(item.value)
    end
   end
   assert(count>0 or d.name=='Dimension',d.name)
   local function press(key)
    local btn=assert(hits['fxKey'..key],d.name..' '..key)
    btn.click();frame(h)
   end
   if d.name=='Dimension' then
    local saved={}
    for n=1,4 do saved[n]=R.TrackFX_GetParam(t,fx.effect,n-1)end
    press('1_1');press('2_1');press('4_1')
    assert(R.TrackFX_GetParam(t,fx.effect,3)==1 and R.TrackFX_GetParam(t,fx.effect,1)==1)
    press('1_1')
    assert(R.TrackFX_GetParam(t,fx.effect,3)==2 and R.TrackFX_GetParam(t,fx.effect,1)==0)
    for n=1,4 do M.custom_write(t,d,n,saved[n])end
   elseif d.name=='4000' then
    press('1_1');assert(hits['fxKnob'..d.id..6] and not hits['fxKnob'..d.id..3])
    press('1_1');assert(hits['fxKnob'..d.id..3])
   elseif d.name=='5-Band Comp' then
    local old=R.TrackFX_GetParam(t,fx.effect,50)
    press('2_3');assert(hits['fxKnob'..d.id..1])
    press('2_2');assert(R.TrackFX_GetParam(t,fx.effect,50)==5 and hits['fxKnob'..d.id..33])
    M.custom_write(t,d,51,old)
   elseif d.name=='ADT' then
    press('2_4');assert(hits['fxKnob'..d.id..17]);press('2_1')
   end
   hits.fxIn.click();assert(not R.TrackFX_GetEnabled(t,fx.effect))
   frame(h);hits.fxIn.click();assert(R.TrackFX_GetEnabled(t,fx.effect))
  end
  art.caps.fader=originalCap
  M.color,art.stripOutput.background=oldColor,background
  R.time_precise,gfx.getimgdim,gfx.setimgdim,M.name,M.center_caption=oldClock,oldDim,oldSet,oldName,oldCaption
 end
end
