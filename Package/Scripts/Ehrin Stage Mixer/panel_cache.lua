-- Shared LRU for channel artwork, separate from Ehrin (800-863) and the sprite atlases.
-- Only record raw hits. The mixer clips, wraps and positions them on every replay.
return function(register)
 local cache={entries={},clock=0}
 local byTrack={}
 function cache.capture(item,x,y,w,h)
  local entry=cache.recording
  if not entry then return false end
  entry.hits[#entry.hits+1]={item,x,y,w,h}
  return true
 end
 function cache.read(fn,...)
  local v=fn(...)
  local e=cache.recording
  if e then e.reads[#e.reads+1]={fn,v,table.pack(...)} end
  return v
 end
 local function valid(e,state)
  if not e.state or #state~=#e.state then return false end
  for i,v in ipairs(state)do if v~=e.state[i] then return false end end
  for _,r in ipairs(e.reads)do
   if r[1](table.unpack(r[3],1,r[3].n))~=r[2] then return false end
  end
  return true
 end
 local function acquire(t)
  if byTrack[t] then return byTrack[t] end
  local i=1
  for j,e in ipairs(cache.entries)do
   if e.age<cache.entries[i].age then i=j end
  end
  if #cache.entries<64 then i=#cache.entries+1 else byTrack[cache.entries[i].track]=nil end
  local e={track=t,slot=863+i}
  cache.entries[i]=e;byTrack[t]=e
  return e
 end
 function cache.draw(t,x,y,w,h,state,paint)
  local iw,ih=math.ceil(w),math.ceil(h)
  if iw<1 or ih<1 or iw>2048 or ih>2048 then return paint(x,y) end
  local e=acquire(t)
  cache.clock=cache.clock+1;e.age=cache.clock
  local slot=e.slot
  local sw,sh=gfx.getimgdim(slot)
  if sw~=iw or sh~=ih or not valid(e,state) then
   e.state=nil
   gfx.setimgdim(slot,-1,-1);gfx.setimgdim(slot,iw,ih)
   sw,sh=gfx.getimgdim(slot)
   if sw~=iw or sh~=ih then return paint(x,y) end
   local dest=gfx.dest
   e.hits,e.reads={},{}
   cache.recording=e;gfx.dest=slot;gfx.mode=0;gfx.a=1
   paint(0,0)
   cache.recording=nil;gfx.dest=dest
   e.state=state
  end
  gfx.mode=0;gfx.a=1
  gfx.blit(slot,1,0,0,0,iw,ih,math.floor(x+.5),math.floor(y+.5),iw,ih)
  for _,hit in ipairs(e.hits)do
   local item={}
   for k,v in pairs(hit[1])do item[k]=v end
   register(item,x+hit[2],y+hit[3],hit[4],hit[5])
  end
 end
 return cache
end
