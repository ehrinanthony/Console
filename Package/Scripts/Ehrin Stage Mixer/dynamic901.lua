-- Small 901 II response display. Each track and EQ bank has its own page.
local M={colors={{232,180,106},{122,200,172},{119,184,234},{217,149,168}},
 specX=74,specWidth=34,header=20}
local tracks=setmetatable({},{__mode='k'})
function M.state(track,bank)
 local slots=tracks[track]
 if not slots then slots={};tracks[track]=slots end
 if not slots[bank] then slots[bank]={page=1,rangeY={},liveY={},{},{},{},{}} end
 return slots[bank]
end

local steps=72
local db=math.log(10)/10
local function update(b,band,sr,frequency,width,alt)
 if b.sr==sr and b.freq==frequency and b.width==width and b.alt==alt then return end
 b.sr,b.freq,b.width,b.alt=sr,frequency,width,alt
 b.x=math.log(frequency/20,1000)
 -- Same warped bell, first-order shelf and broadband paths as the JSFX.
 local w=2*math.pi*math.min(.475,frequency/sr)
 local xf=math.tan(w/2)
 local bw=math.exp(math.min(2.5,.34657359*width*w/math.sin(w)))
 bw=bw-1/bw
 for i=0,steps do
  local ratio=math.tan(math.pi*math.min(.499,20*1000^(i/steps)/sr))/xf
  if not alt then b[i]=1/(1+((ratio-1/ratio)/bw)^2)
  elseif band==1 then b[i]=1/(1+ratio^2)
  elseif band==4 then b[i]=ratio^2/(1+ratio^2)
  else b[i]=1 end
 end
 return true
end

local bg,grid,zero={16,24,28},{40,51,56},{81,94,97}
local gold,mint,muted={231,188,120},{131,224,207},{164,177,181}
local function y(v)return math.max(20,math.min(102,50-v*1.7))end
local fill,edge={37,55,63},{81,113,124}
local ticks={}
for _,hz in ipairs({50,100,200,500,1000,2000,5000,10000})do
 ticks[#ticks+1]={5+144*math.log(hz/20,1000),hz==100 and '100' or hz==1000 and '1k' or hz==10000 and '10k' or nil}
end
local gridLevels={12,0,-12,-24}
local function curve(view,key,points)
 for i=0,steps do
  local power=1
  for j=1,4 do
   local b=view[j]
   power=power*(1+b[key]*b[i])
  end
  points[i]=y(math.log(power)/db)
 end
end
local attached=false
local function spectrum(view,read,x,top,rect,line)
 local id=read(40)
 if not id or id<=0 or not reaper or not reaper.gmem_attach then return end
 local native=id==16777215
 if not native and not attached then reaper.gmem_attach('Console901Spectrum');attached=true end
 local base=80+80*(math.floor(id)%8192)
 if not native and reaper.gmem_read(base)~=id then return end
 local now=reaper.time_precise()
 if not native then reaper.gmem_write(base+1,now)end
 local age=native and 0 or now-reaper.gmem_read(base+2)
 local decay=math.exp(-1.86*math.max(0,now-(view.time or now)))
 if view.id~=id then view.bins={};view.id=id end
 view.time=now
 local previous
 for i=0,steps do
  local height=age>=0 and age<.15 and (native and read(41+i) or reaper.gmem_read(base+3+i))*82/224 or 0
  height=math.max(height,(view.bins[i] or 0)*decay)
  view.bins[i]=height
  local u=x+5+2*i
  if height>=1 then
   rect(u,top+102-height,2.1,height,fill)
   if previous then line(u-2,previous,u,top+102-height,edge) end
  end
  previous=top+102-height
 end
end
function M.draw(view,read,live,x,top,rect,line,disc,text)
 local sr=read(39)
 if not sr or sr<1000 then sr=48000 end
 local enabled=read(34)>.5
 local showSpectrum=live and enabled
 live=live and read(32)>.5
 local rangeDirty,liveDirty=false,false
 for n=1,4 do
  local b=view[n]
  local k=(n-1)*8
  if update(b,n,sr,read(k),read(k+1),read(k+5)>.5) then rangeDirty,liveDirty=true,true end
  local on,amount=read(k+4)>.5,read(k+2)
  local change=live and on and (read(34+n) or 0) or 0
  if b.enabled~=on or b.range~=amount then
   b.enabled,b.range=on,amount
   b.full=on and math.exp(amount*db)-1 or 0
   rangeDirty=true
  end
  if b.change~=change then
   b.change=change
   b.now=math.exp(change*db)-1
   liveDirty=true
  end
 end
 if rangeDirty then curve(view,'full',view.rangeY)end
 if liveDirty then curve(view,'now',view.liveY)end
 rect(x,top,154,120,bg)
 if showSpectrum then spectrum(view,read,x,top,rect,line) else view.id=nil end
 line(x+3,top+10,x+10,top+10,gold)
 text('Range',x+26,top+10,31,10,muted,true)
 line(x+44,top+10,x+51,top+10,mint)
 text('Live',x+63,top+10,22,10,muted,true)
 text('Spec',x+M.specX+M.specWidth/2,top+10,M.specWidth,12,enabled and {255,219,58} or muted,true)
 text(('%+.1f dB'):format(view[view.page].change),x+131,top+10,44,10,M.colors[view.page],true)
 for _,tick in ipairs(ticks)do
  local u=x+tick[1]
  line(u,top+20,u,top+102,grid)
  if tick[2] then text(tick[2],u,top+111,32,10,muted)end
 end
 for _,v in ipairs(gridLevels)do
  line(x+5,top+y(v),x+149,top+y(v),v==0 and zero or grid)
 end
 -- |1 + (gain - 1) H|^2 = 1 + (gain^2 - 1) |H|^2 for these filters.
 local lastRange,lastLive
 for i=0,steps do
  local a,b=top+view.rangeY[i],top+view.liveY[i]
  local u=x+5+2*i
  if i>0 then
   line(u-2,lastRange,u,a,gold)
   line(u-2,lastLive,u,b,mint)
  end
  lastRange,lastLive=a,b
 end
 for offset=1,4 do
  local j=(view.page+offset-1)%4+1
  local b=view[j]
  local u,v=x+5+144*b.x,top+y(b.range)
  if j==view.page then disc(u,v,5,M.colors[j]);disc(u,v,3.6,bg) end
  disc(u,v,2.5,b.enabled and M.colors[j] or muted)
 end
end
return M
