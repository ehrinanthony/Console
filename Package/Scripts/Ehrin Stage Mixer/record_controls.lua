-- Monitor Only disarms the track and enables input monitoring. Other record modes leave arm and monitoring alone.
return function(E,R)
 local M={}
 local modes={
  {2,'Record Disabled (Monitor Only)'},{0,'Record Input (Audio Or MIDI)'},
  {7,'MIDI Overdub'},{8,'MIDI Replace'},
  {5,'Mono'},{6,'Mono (Latency Compensated)'},{1,'Stereo'},
  {3,'Stereo (Latency Compensated)'},{4,'MIDI'}
 }
 function M.menu(source,single)
  if not E.valid(source) or source==R.GetMasterTrack(0) then return end
  local targets=E.control_targets(source)
  local items,choices={},{}
  local function add(field,value,label,last,mask)
   local current=R.GetMediaTrackInfo_Value(source,field)
   if mask then current=current&mask end
   items[#items+1]=(last and '<' or '')..(current==value and '!' or '')..label
   choices[#choices+1]={field=field,value=value,mask=mask,label=label}
  end
  for i,v in ipairs(modes)do
   if i==5 then items[#items+1]='>Record Output' end
   add('I_RECMODE',v[1],v[2],i==#modes)
  end
  items[#items+1]='>Output Recording Point'
  add('I_RECMODE_FLAGS',1,'Pre-FX',false,3)
  add('I_RECMODE_FLAGS',2,'Post-FX, Pre-Fader',false,3)
  add('I_RECMODE_FLAGS',0,'Post-Fader',true,3)
  items[#items+1]='>Input Monitoring'
  add('I_RECMON',0,'Off')
  add('I_RECMON',1,'On')
  add('I_RECMON',2,'Auto (Tape Style)',true)
  add('I_RECMONITEMS',1,'Monitor Track Media While Recording')
  gfx.x,gfx.y=gfx.mouse_x,gfx.mouse_y
  local choice=choices[gfx.showmenu(table.concat(items,'|'))]
  if not choice then return end
  if choice.field=='I_RECMONITEMS' then choice.value=1-R.GetMediaTrackInfo_Value(source,choice.field)end
  single('Record Options - '..choice.label,function()
   for _,t in ipairs(targets)do
    if E.valid(t) and t~=R.GetMasterTrack(0) then
     local v=choice.value
     if choice.mask then v=(R.GetMediaTrackInfo_Value(t,choice.field)&~choice.mask)|v end
     if choice.field=='I_RECMON' then R.SetTrackUIInputMonitor(t,v,3)
     else R.SetMediaTrackInfo_Value(t,choice.field,v) end
     if choice.field=='I_RECMODE' and v==2 then
      assert(R.GetMediaTrackInfo_Value(t,'I_RECMODE')==2,'Could not disable recording')
      R.SetTrackUIRecArm(t,0,3)
      R.SetTrackUIInputMonitor(t,1,3)
     end
    end
   end
   R.TrackList_AdjustWindows(false)
   R.TrackList_UpdateAllExternalSurfaces()
  end)
 end

 -- Preserve the lettering and bevels of the original bitmap switches.
 -- Only desaturate red pixels. Cache the transparent mask per face and size.
 local masks={}
 local function grey(mode,x,y,w,h)
  local left,top=math.floor(x),math.floor(y)
  local width,height=math.ceil(x+w)-left,math.ceil(y+h)-top
  local mask=masks[mode]
  local dest,a,blend,ox,oy=gfx.dest,gfx.a,gfx.mode,gfx.x,gfx.y
  if not mask or mask.w~=width or mask.h~=height then
   local slot
   for i,name in ipairs(E.native_views)do
    -- Image 930 holds the red Solo lens. Keep the 610 mask separate.
    if name==mode then slot=mode=='610' and 938 or 928+i-1;break end
   end
   if not slot then return end
   local clipped=left<0 or top<0 or left+width>gfx.w or top+height>gfx.h
   if clipped then slot=948 end
   gfx.setimgdim(slot,-1,-1);gfx.setimgdim(slot,width,height)
   mask={slot=slot,w=width,h=height}
   if not clipped then masks[mode]=mask end
   gfx.mode=0
   for j=math.max(0,-top),math.min(height,gfx.h-top)-1 do
    for i=math.max(0,-left),math.min(width,gfx.w-left)-1 do
     gfx.x,gfx.y=left+i,top+j
     local r,g,b=gfx.getpixel()
     if r>g+.045 and r>b+.045 then
      local v=.52*r+.32*g+.16*b
      gfx.dest=slot
      gfx.set(v,v,v,1);gfx.rect(i,j,1,1,1)
      gfx.dest=dest
     end
    end
   end
  end
  gfx.a=1;gfx.mode=0
  gfx.blit(mask.slot,1,0,0,0,width,height,left,top,width,height)
  gfx.a,gfx.mode,gfx.x,gfx.y=a,blend,ox,oy
 end
 function M.bind(item,t,x,y,w,h)
  local disabled=R.GetMediaTrackInfo_Value(t,'I_RECMODE')==2
  item.recordTrack=t
  item.recordLocked=disabled
  item.tooltip=true
  item.help=(disabled and 'Record Disabled (Monitor Only)' or 'Record Arm')..' • Right-Click For Record Options'
  if disabled then
   local mode=E.track_mode(t)
   -- Custom draws the icon directly into its retained channel image.
   -- Abbey's red REC lettering is permanent, even in Monitor Only.
   if item.recordFace then grey(mode,table.unpack(item.recordFace))
   elseif not item.narrow and mode~='Drums' and mode~='Abbey' then grey(mode,x,y,w,h)end
  end
 end
 return M
end
