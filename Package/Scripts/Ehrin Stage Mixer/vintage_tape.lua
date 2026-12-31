-- Vintage Console skin. Coordinates are in the same 1000-unit space as
-- drums_ui so its retained panels, fold buttons and drag targets stay aligned.
return function(dir,M)
 local V={leftTrim=15}
 local slot=992
 local dark,cream,black={36,27,21},{250,228,196},{20,17,15}
 local function tile(x,y,z,s,t,w,h,l,u,a,b)
  local function px(v)return math.floor(x+v*z+.5)end
  local function py(v)return math.floor(y+v*z+.5)end
  gfx.mode=0;gfx.a=1
  gfx.blit(slot,1,0,s,t,w,h,px(l),py(u),px(l+a)-px(l),py(u+b)-py(u))
 end
 function V.letter(name,cx,cy,w,z,font)
  local size=math.max(8,math.floor(z*22))
  repeat
   font(1,'Segoe Print',size)
   size=size-1
  until size<8 or gfx.measurestr(name)<=w
  while #name>1 and gfx.measurestr(name)>w do name=name:sub(1,(utf8.offset(name,-1) or 2)-1)end
  gfx.set(0,0,0,1)
  gfx.x=cx-gfx.measurestr(name)/2;gfx.y=cy-gfx.texth/2;gfx.drawstr(name)
 end
 local dials={
  input={'Input',-12,12,'%+.1f dB'},output={'Output',-12,12,'%+.1f dB'},
  bias={'Bias',-10,10,'%+.1f dB'},mix={'Mix',0,100,'%.0f %%'},
  low={'Low',-6,6,'%+.1f'},high={'High',-6,6,'%+.1f'},cal={'Ref',-9,9,'%+.1f'},
  wow={'Wow',0,.35,'%.3f %%'},flutter={'Flutter',0,.25,'%.3f %%'},
  position={'Reel Fill',0,100,'%.0f %%'},wear={'Wear',0,3,'%.2f'},
  battery={'Battery',0,100,'%.0f %%'},blend={'Blend Mic',0,100,'%.0f %%'},
  memory={'Memory',0,250,'%.0f %%'}
 }
 function V.draw(s,x,y,z,rect,text,hit,grad,line,disc,art,target,machineMenu,profileTarget,assignment,nr,back,tint,setfont)
  if gfx.getimgdim(slot)<=0 then
   assert(gfx.loadimg(slot,dir..'classic/Vintage-Tape.png')>=0,'Missing vintage Tape panel')
  end
  local master=s.master
  local following=not master and s.follow
  local machine=s.machine
  local face=M.faces[machine]
  local ink=master and cream or dark
  local function blit(...)tile(x,y,z,...)end
  local function set(k,v)M.set(s,k,v)end
  local function key(id,title,l,u,w,h,on,fn)
   local mixed=s.mixed and s.mixed[id]
   if mixed then title=title..' *' end
   local pad=h>41 and 5 or 3
   rect(l,u+2,w,h+1,black)
   grad(l,u,w,h,{184,164,146},{60,45,33})
   rect(l+1,u+1,w-2,h-2,{41,30,21})
   grad(l+pad-1,u+pad-1,w-2*pad+2,h-2*pad+2,on and {214,123,38} or {178,143,108},{131,88,52})
   local a,b=l+pad,u+pad
   local bw,bh=w-pad*2,h-pad*2
   grad(a,b,bw,bh,on and {255,171,62} or {242,225,201},on and {255,209,116} or {192,166,138})
   for i=1,8 do
    local inset=i*.025*bh
    gfx.set(1,.95,on and .62 or .87,on and .12 or .035)
    gfx.rect(x+(a+inset)*z,y+(b+inset)*z,(bw-2*inset)*z,(bh-2*inset)*z,1)
   end
   line(a,b,a+bw-1,b,{255,242,211})
   text(title,l+w/2,u+h/2,bw-3,math.min(24,h*.50),dark,true,true)
   target(id,title,l,u,w,h,fn or function()set(id,not s[id])end)
  end
  local portable=not following and M.portable(machine)
  local function switch(id,title,l,t,w,h)
   local on=M.switchOn(s,id)
   key(id,id=='mic' and (on and 'Mic' or 'Line') or title,l,t,w,h,on,
    function()set(id,on and 1 or 2)end)
  end
  local function dial(id,c,b,r)
   local label,lo,hi,fmt=table.unpack(dials[id])
   local f=math.max(0,math.min(1,(s[id]-lo)/(hi-lo)))
   local mixed=s.mixed and s.mixed[id]
   local value=mixed and 'Mixed' or fmt:format(s[id])
   local w=math.min(104,r*2+28)
   text(label,c,b-r-16,w,master and 18 or 16,ink,true)
   for i=0,12 do
    local angle=(i/12-.5)*4.65
    local sn,cs=math.sin(angle),math.cos(angle)
    local a,d=r+2,r+(i%6==0 and 8 or 5)
    line(c+a*sn,b-a*cs,c+d*sn,b-d*cs,ink)
   end
   -- Reuse the polished aluminum cap with a live radial pointer.
   disc(c+1,b+2,r+1,black)
   disc(c,b,r,{68,56,48})
   disc(c,b,r-2,{30,25,21})
   local radius=r*.72
   local angle=(f-.5)*4.65
   local sn,cs=math.sin(angle),math.cos(angle)
   for i=16,1,-1 do
    local v=math.floor(210-i*2+19*math.sin(i*.58))
    disc(c,b,radius*i/16,{v,v-19,v-38})
   end
   for i=0,14 do
    local t=r*(.33+i*.044)
    disc(c+sn*t,b-cs*t,1.3,{255,241,209})
   end
   line(c+sn*r*.32,b-cs*r*.32,c+sn*r*.75,b-cs*r*.75,black)
   text(value,c,b+r+13,w,15,ink,true)
   hit({key='tape_'..id,kind='knob',navigation=not master and not s.fx,tooltip=true,
    label=label,help=label..'  '..value,value=s[id],lo=lo,hi=hi,default=M.knobDefault(s,id),
    dragSteps=12,set=function(v)set(id,v)end},c-r-6,b-r-6,2*r+12,2*r+12)
  end
  local function pages(left,top,w)
   for i,title in ipairs({'Mix','Deck'})do
    key('page'..i,title,left+(i-1)*w,top,w-4,32,s.page==i,function()
     set('page',i)
    end)
   end
  end
  local function monitors(left,top,width)
   local ids={}
   for i=1,3 do
    if (i~=2 or M.sync[machine]) and (not following or M.scope(machine,'monitor',i)=='channel')then
     ids[#ids+1]=i
    end
   end
   if #ids==0 then
    text('Master Monitor',left+width/2,top+18,width,15,ink,true)
    return
   end
   local w=width/#ids
   for i,id in ipairs(ids)do
    key('monitor'..id,({'Input','Sync','Repro'})[id],left+w*(i-1),top,w-4,36,
     not (s.mixed and s.mixed.monitor) and s.monitor==id,function()set('monitor',id)end)
   end
  end
  local function header(l,u,w,h)
   local title=following and 'Follow Master' or master and not s.configured and 'Select Machine' or M.labels[machine]
   grad(l,u,w,h,{11,10,10},{49,43,39})
   text(title,l+w/2-8,u+h/2,w-25,master and 27 or 16,cream,true)
   for i=0,4 do rect(l+w-15+i,u+h/2-2+i,10-2*i,1,cream)end
   target('machine','Machine',l,u,w,h,machineMenu)
   key('enabled','In',l+w+4,u,master and 48 or 38,h,s.enabled)
  end
  local function mode(left,top,w,h)
   for i,label in ipairs({'Studio','Physical'})do
    key('mode'..i,label,left+(i-1)*w,top,w-6,h,s.physical==(i==2),function()set('physical',i==2)end)
   end
  end
  local function reduction(l,u,w)
   nr(u,function(kind,title,fn)
    text('Noise Reduction',l+w/2,u-13,w,15,ink,true)
    if fn then key('nrSelect',kind..'  '..title,l,u,w,32,true,fn)
    else text(kind..'  '..title,l+w/2,u+16,w,15,ink,true)end
   end)
  end
  if master then
   if face==3 or face==4 then
    -- Carry the metal chassis to both edges on enclosed decks.
    rect(-V.leftTrim,0,581,1000,black)
    blit(1140,0,519,67,0,0,552,71)
    blit(1140,474,519,466,0,504,552,496)
    for _,edge in ipairs({-V.leftTrim,552})do
     grad(edge,0,14,1000,{48,46,45},{22,21,20})
     rect(edge+1,1,1,998,{80,77,74})
     rect(edge+12,1,2,998,{11,10,10})
    end
    -- One face per family. Keep the compact atlas as a fallback.
    local deck=face==3 and 993 or 994
    local iw,ih=gfx.getimgdim(deck)
    if not iw or iw<=0 then
     local file=face==3 and 'Console-Tape-500.png' or 'Console-Tape-244.png'
     gfx.loadimg(deck,dir..'classic/'..file)
     iw,ih=gfx.getimgdim(deck)
    end
    if iw and iw>0 and ih and ih>0 then
     gfx.mode=0;gfx.a=1
     gfx.blit(deck,1,0,0,0,iw,ih,x+3*z,y+82*z,546*z,410*z)
     if portable then
      -- Retain the hardware bezels, replacing the family's printed badge.
      grad(318,103,151,12,{36,31,28},{28,24,22})
      text('The Mic',393,109,145,13,cream,true)
      grad(206,357,104,12,{38,32,26},{24,20,17})
      text('The Mic',258,363,98,12,cream,true)
     end
    else
     art(0,600+120*(face-2),164,115,3,82,546,410)
    end
   else
    blit(0,0,21,940,-V.leftTrim,0,V.leftTrim,1000)
    blit(1140,0,532,940,0,0,566,1000)
    -- Reflect one complete reel and its guides across the chassis.
    -- Round the common size once to keep both hubs aligned at any zoom.
    local left=math.floor(x-V.leftTrim*z+.5)
    local right=math.floor(x+566*z+.5)
    local half=math.ceil((right-left)/2)
    local top=math.floor(y+70*1000/940*z+.5)
    local h=math.floor(y+461*1000/940*z+.5)-top
    -- A reversed blit starts at the far source boundary. Step back one
    -- output pixel to sample the same endpoints in reverse order.
    gfx.blit(slot,1,0,1410-262/half,70,262,391,left+half,top,-half,h)
    gfx.blit(slot,1,0,1410,70,262,391,right-half,top,half,h)
   end
   -- Cover the printed controls and use the same screw at both ends
   -- of the metal plate. The wood trim is outside the plate's bounds.
   local plateLeft,plateRight,midY=9,542,39.5
   local function screw(cx)
    blit(1158,20,20,20,cx-10,midY-10,20,20)
   end
   grad(16,17,524,46,{51,46,42},{28,24,22})
   screw(plateLeft+21)
   screw(plateRight-21)
   local margin,buttonWidth,gap,height=39,48,4,43
   local selectorWidth=plateRight-plateLeft-2*margin-buttonWidth-gap
   header(plateLeft+margin,midY-height/2,selectorWidth,height)
   rect(241,525,280,42,{39,34,30})
   text(M.speeds[machine]..' IPS',309,546,123,20,cream,true)
   text(M.stocks[machine],441,546,126,20,cream,true)
   line(377,530,377,562,cream)
   profileTarget(241,525,280,42,cream)
   for j=0,365,22 do
    local h=math.min(22,366-j)
    blit(1152,795,497,h,12,589+j,528,h)
   end
   -- Center the visible keys on the metal chassis, excluding the trailing gap.
   local monitorSpan=291
   monitors((plateLeft+plateRight-monitorSpan+4)/2,596,monitorSpan)
   if s.trims then
    key('link','Link',30,658,118,39,s.link)
    key('auto','Auto Gain',159,658,132,39,s.auto)
    if portable then
     key('deckControls','Deck Controls',308,658,213,39,false,function()
      s.trims=false;set('page',2)
     end)
    else reduction(308,659,213)end
    for i,id in ipairs({'input','output','bias','mix','low','cal','high'})do dial(id,58+73*(i-1),767,23)end
   else
    mode(28,649,127,48)
    key('noise','Noise',282,649,121,48,s.noise)
    key('crosstalk','Bleed',409,649,121,48,s.crosstalk)
    if portable and s.page==2 then
     text('Input',130,725,170,16,cream,true)
     switch('mic','Source',29,747,98,38);switch('limiter','Limiter',133,747,98,38)
     text('Dolby B',130,804,170,16,cream,true)
     switch('encode','Encode',29,819,98,35);switch('decode','Decode',133,819,98,35)
     dial('blend',316,776,32)
     if s.physical then dial('battery',461,776,32)end
    else
     for i,id in ipairs({'wow','flutter','wear','position','memory'})do dial(id,73+103*(i-1),771,32)end
    end
   end
   key('trims',s.trims and 'Transport' or 'Trims',27,872,121,44,s.trims,function()
    s.trims=not s.trims;s.revision=s.revision+1
   end)
   key('console','CONSOLE',169,865,218,57,false,back)
   text(('%d / %d In'):format(s.on,s.count),463,883,128,16,cream,true)
   text(('Banks  %d'):format(s.banks),463,907,128,15,cream,true)
   line(58,954,188,954,cream);line(368,954,498,954,cream)
   text('M A S T E R',278,954,175,23,cream,true)
   return
  end
  local width=s.excluded and M.excludedWidth or 200
  local assignmentY=portable and 888 or 866
  -- Preserve both end caps at their native aspect ratio on narrow panels.
  -- Only the plain brushed metal between them changes width.
  local function rail(v,h,top,height)
   if s.excluded then
    blit(21,v,24,h,0,top,24,height)
    blit(45,v,142,h,24,top,width-48,height)
    blit(187,v,24,h,width-24,top,24,height)
   else blit(21,v,190,h,0,top,width,height) end
  end
  -- The unprinted lower lip supplies the brushed finish and side rails.
  for j=0,999,23 do
   local h=math.min(23,1000-j)
   rail(807,h,j,h)
  end
  -- Keep the body rails continuous past the nameplate. The atlas header
  -- has darker sides, so take only its top bevel and the two inset rivets.
  rail(0,8,0,8)
  local inset=s.excluded and 6 or 7
  -- Trim the surrounding metal to the round heads so the grain shows
  -- through at the corners, especially on high-DPI displays.
  local function rivetBand(d,h,cut)
   local w=20-2*cut
   blit(27+cut,d,w,h,inset+cut,d,w,h)
   blit(185+cut,d,w,h,width-inset-20+cut,d,w,h)
  end
  rivetBand(11,2,5)
  rivetBand(13,3,3)
  rivetBand(16,8,1)
  rivetBand(24,3,3)
  rivetBand(27,2,5)
  rail(898,42,907,42)
  -- Mirror the rounded lower edge across the joint. The top of the
  -- atlas includes a straight lip that would bridge adjacent corners.
  rail(928,12,961,-12)
  rail(928,12,988,12)
  gfx.set(tint[1]/255,tint[2]/255,tint[3]/255,.14)
  gfx.rect(x+3*z,y+4*z,(width-6)*z,937*z,1)
  gfx.rect(x+4*z,y+957*z,(width-8)*z,35*z,1)
  if s.excluded then
   grad(6,50,width-12,40,{11,10,10},{49,43,39})
   text('Excluded',width/2,70,width-16,15,cream,true)
   key('assign','Assign',6,assignmentY,width-12,34,false,assignment)
   return
  end
  if not following then
   text(M.speeds[machine]..' IPS  /  '..M.stocks[machine],96,26,129,14,dark,true)
   profileTarget(28,10,144,32,dark)
  end
  header(11,50,136,40)
  blit(30,106,172,133,9,107,182,142)
  -- Replace the painted VU face, including the reference needle.
  grad(19,119,162,103,{212,154,85},{255,225,168})
  for i=0,40 do
   local a=-.88+1.76*i/40
   local col=i>=30 and {172,37,20} or dark
   local function point(r)return 100+math.sin(a)*r,218-math.cos(a)*r end
   local l,t=point(77)
   local u,v=point(i%5==0 and 68 or 73)
   line(l,t,u,v,col)
   if i<40 then line(l,t,100+math.sin(a+.044)*77,218-math.cos(a+.044)*77,col)end
   if i%5==0 then
    local cx,cy=point(86)
    text(({'-20','-10','-7','-5','-3','-1','0','+2','+3'})[i//5+1],cx,cy,21,11,col,true)
   end
  end
  text('VU',100,190,44,18,dark,true)
  local track=s.stereo and ('%02d–%02d'):format(s.track,s.track+1) or ('%02d'):format(s.track)
  local group=s.group==0 and (following and 'Awaiting Master' or 'Independent') or
   (s.group==1 and 'Master' or 'Shared '..s.group)..('  /  Bank %02d'):format(1+s.bank//M.tracks[machine])
  grad(52,255,96,34,{62,54,45},{18,15,13})
  text(following and s.group==0 and '—' or track,100,272,90,22,cream,true)
  text(group,100,305,182,14,dark,true)
  monitors(10,322,184)
  grad(0,374,200,45,{56,50,45},{19,16,13})
  pages(22,379,80)
  local function band(title,b)
   line(12,b,188,b,{109,94,76})
   text(title,100,b+17,178,16,dark,true)
  end
  if s.page==1 then
   if not following or M.scope(machine,'input')=='channel' then
    dial('input',53,484,26);dial('output',147,484,26)
   else text('Master Gain',100,485,174,17,dark,true)end
   key('link','Link',14,541,70,32,s.link)
   key('auto','Auto Gain',90,541,96,32,s.auto)
   dial('bias',53,638,26);dial('mix',147,638,26)
   band('Alignment',701)
   dial('low',39,786,18);dial('cal',100,786,18);dial('high',161,786,18)
   if portable then
    band('Dolby B',830)
    switch('encode','Encode',12,867,85,33);switch('decode','Decode',103,867,85,33)
   elseif not following then reduction(16,861,168)
   else text(s.group==1 and M.labels[machine] or 'Follow Master',100,873,181,16,dark,true)end
  else
   if not following then
    mode(10,435,93,34)
    dial('wow',52,516,18);dial('flutter',146,516,18)
    dial('position',52,602,18);dial('wear',146,602,18)
    dial('memory',52,685,17)
    key('noise','Noise',101,649,87,29,s.noise)
    key('crosstalk',s.group>0 and 'Bleed' or 'Crosstalk',101,686,87,29,s.crosstalk)
   else
    text(M.labels[machine],100,457,180,18,dark,true)
    text(M.speeds[machine]..' IPS   /   '..M.stocks[machine],100,483,181,15,dark,true)
   end
   if portable then
    switch('mic','Source',10,727,87,31);switch('limiter','Limiter',103,727,87,31)
    dial('blend',52,802,17)
    if s.physical then dial('battery',146,802,17)end
   end
   local top=following and 507 or portable and 814 or 728
   if not portable then band(({'Tape Track','Stereo Pair','Cassette Side','Portastudio Tracks'})[face],top)end
   local count=M.tracks[machine]
   local cols=math.min(count,following and 4 or count<=16 and 4 or 6)
   local pitch=portable and 34 or math.min(following and 46 or 37,(859-top-34)/math.ceil(count/cols))
   for i=1,count do
    local l=10+(i-1)%cols*180/cols
    local u=top+34+((i-1)//cols)*pitch
    local label=count==2 and (i==1 and 'Left' or 'Right') or ('%02d'):format(i)
    key('slot'..i,label,l,u,180/cols-2,pitch-3,s.track==i or s.stereo and s.track+1==i,function()set('track',i)end)
   end
   key('assign','Assign',10,assignmentY,87,34,s.group>0,assignment)
   key('stereo','Stereo',103,assignmentY,87,34,s.stereo)
  end
 end
 return V
end

