-- Narrow Custom Effect strips. The panel cache replays local hit rectangles
-- through the normal mixer path. Track meters and the output stage stay live.
return function(A,dir)
 local E,R,art=A.E,A.R,A.art
 local clickRange=dofile(dir..'click_range.lua')
 local build=dofile(dir..'narrow_effect_rows.lua')
 local cache=A.cache
 local pages=setmetatable({},{__mode='k'})
 local red,amber,teal={255,80,67},{255,184,82},{118,226,196}
 local black,dim={15,17,19},{131,134,136}
 local function round(v)return math.floor(v+.5)end
 local function clamp(v)return math.min(1,math.max(0,v))end
 local function color(c)gfx.set(c[1]/255,c[2]/255,c[3]/255,1)end
 local function rect(x,y,w,h,c)
  color(c);gfx.rect(round(x),round(y),round(x+w)-round(x),round(y+h)-round(y),1)
 end
 local function text(s,cx,cy,w,size,c,button)
  if s=='' then return end
  local fs=math.max(7,round(size))
  A.setfont(1,'Arial',fs,98)
  if gfx.measurestr(s)>w then
   fs=math.max(7,math.floor(fs*w/gfx.measurestr(s)))
   A.setfont(1,'Arial Narrow',fs,98)
   while #s>0 and gfx.measurestr(s)>w do s=s:sub(1,(utf8.offset(s,-1) or 1)-1)end
  end
  color(c)
  if button then E.center_caption(s,cx,cy)
  else gfx.x,gfx.y=cx-w/2,cy-fs;gfx.drawstr(s,5,cx+w/2,cy+fs)end
 end
 local function face(x,y,w,h,s,on,fg)
  local l,r,u,b=round(x),round(x+w),round(y),round(y+h)
  rect(l,u,r-l,b-u,black)
  -- Only the caption changes state, using the same black key finish as Custom.
  if r-l>4 and b-u>4 then
   local slope=-38/((b-u-2)*255)
   gfx.gradrect(l+1,u+1,r-l-2,b-u-2,58/255,58/255,59/255,1,0,0,0,0,slope,slope,slope,0)
   gfx.set(100/255,100/255,101/255,1);gfx.rect(l+2,u+2,r-l-4,1,1)
  end
  text(s,(l+r)/2,(u+b)/2,math.max(1,r-l-3),math.min((b-u)*.76,math.max(10,(b-u)*.55)),fg or (on and art.customLitInk or art.customInk),true)
 end
 -- Reuse the complete 25-state stereo and GR ladders across all strips.
 local atlas=989
 local function ladders(height)
  local oldWidth,oldHeight=gfx.getimgdim(atlas)
  if oldWidth==500 and oldHeight==height then return end
  local dest=gfx.dest
  gfx.setimgdim(atlas,-1,-1);gfx.setimgdim(atlas,500,height);gfx.dest=atlas
  local green,unlit,off={73,226,129},{40,46,45},{61,47,32}
  rect(0,0,500,height,black)
  for level=0,24 do
   for i=0,23 do
    local y=round(i*height/24)
    local h=math.max(1,round((i+1)*height/24)-y-1)
    rect(level*10,y,9,h,i>=24-level and (i==0 and red or i<4 and art.customLitInk or green) or unlit)
    rect(250+level*10,y,9,h,i<level and amber or off)
   end
  end
  gfx.dest=dest
 end
 local function meter(t,f,d,page,live,x,y,w,z,mh,rh)
  local name=d and d.name
  local function read(n,rest)
   if not live then return rest or 0 end
   return R.TrackFX_GetParam(t,f,n-1) or rest or 0
  end
  local gr,label=0,'GR'
  local comp=d and d.slot=='comp' and name~='Transient Shaper'
  if comp then
   if name=='1973' or name=='SMC 2BM' or name=='5-Band Comp' then
    local first=name=='1973' and 23 or name=='SMC 2BM' and 27 or 45
    local count=first==45 and 5 or 3
    if page>count then
     label='Max GR'
     for j=0,count-1 do gr=math.max(gr,read(first+j))end
    else
     label=(count==5 and 'B'..page or ({'Low','Mid','High'})[page])..' GR'
     gr=read(first+page-1)
    end
   elseif name=='Shadow' then label=page==1 and 'Opt GR' or 'Disc GR';gr=read(11+page)
   elseif name=='4000' and page==2 then label='Gate GR';gr=read(12)
   elseif name=='Compactor' then label='Cut GR';gr=read(5)
   elseif name=='True Peak Limit' then gr=read(8)
   elseif name=='De-Esser' then gr=read(6)
   elseif d.meter and d.meter>0 then gr=read(d.meter)end
   gr=math.max(0,gr)
  end
  local cx=x+w/2
  ladders(mh)
  gfx.mode=0;gfx.a=1
  local pitch=math.max(3,round(11*z))
  local left=round(cx-(comp and 1.5 or 1)*pitch)
  for j=0,comp and 2 or 1 do
   local level=j==2 and math.min(24,round(gr)) or math.max(0,math.min(24,1+math.floor((E.amp_db(R.Track_GetPeakInfo(t,j))+60)*23/60)))
   gfx.blit(atlas,1,0,(j==2 and 250 or 0)+10*level,0,9,mh,left+j*pitch+1,y,pitch-2,mh)
  end
  y=y+mh+2
  local function reading(k,s,c)
   text(k,cx,y+rh*.25,w-6*z,math.min(10*z,rh*.47),art.customInk)
   text(s,cx,y+rh*.72,w-6*z,math.min(12*z,rh*.54),c)
   y=y+rh
  end
  local function db(a)return ('%.1f dB'):format(math.abs(a)<.05 and 0 or a)end
  if comp then reading(label,db(-gr),amber)end
  if name=='Compactor' then
   reading('Boost',db(read(4)),teal);reading('Limit',db(-read(6)),red)
  elseif name=='160' then
   local mode=round(read(4,2))
   reading(({'Input','Output','Change'})[mode+1],mode==2 and db(-gr) or live and db(read(6+mode)) or '—',teal)
  elseif name=='True Peak Limit' then
   for i,k in ipairs({'I','S','TP'})do
    local v=read(i+4,-100)
    text(k..'  '..(v<=-99 and '—' or ('%.1f'):format(v)),cx,y+rh*.3,w-6*z,11*z,i==3 and v>read(2) and red or teal)
    y=y+rh*.6
   end
  end
 end
 local function noop()end
 local function draw(t,x,y,w,h,z,q,previous,nextTrack)
  local guid=R.GetTrackGUID(t)
  local state=pages[t]
  if not state or state.guid~=guid then state={guid=guid,sends={1,1,1}};pages[t]=state end
  local d,f=E.narrow_effect_slot(t,state)
  if not f then d=nil end
  local name=d and d.name or ''
  local enabled=d and R.TrackFX_GetEnabled(t,f) or false
  local live=enabled and R.GetMediaTrackInfo_Value(t,'I_FXEN')~=0 and not R.TrackFX_GetOffline(t,f)
  local page=state[name] or 1
  if name=='5-Band Comp' and page~=6 then page=math.max(1,math.min(5,round(R.TrackFX_GetParam(t,f,50))))end
  local function set(n,v)E.custom_write(t,d,n,v)end
  local function selectPage(i)
   state[name]=i
   if name=='5-Band Comp' and i<=5 then set(51,i)end
  end
  local function hit(key,kind,label,l,u,bw,bh,extra)
   local item=extra or {}
   item.track=t;item.key=guid..key;item.narrow=true;item.kind=kind;item.label=label
   return A.hit(item,l,u,bw,bh)
  end
  local l,u=round(x),round(y)
  w=round(x+w)-l
  local height=round(y+h)-u
  if w<5 or height<30 then return end
  z=w/56
  local small=h/z<825
  local k=math.min(q,z*1.05)
  local mh=math.max(8,round(math.min(76*z,math.max(30*z,100*q-34*z))))
  local rh=round(math.min(28*z,32*q))
  local count=(d and d.slot=='comp' and name~='Transient Shaper') and 1 or 0
  if name=='Compactor' then count=3 elseif name=='160' then count=2 elseif name=='True Peak Limit' then count=2.8 end
  local my=round(7*z)
  local endMeter=my+mh+2+count*rh
  local endY=round(530*q)
  local solo=R.GetMediaTrackInfo_Value(t,'I_SOLO')~=0
  local mute=R.GetMediaTrackInfo_Value(t,'B_MUTE')~=0
  local defeat=R.GetMediaTrackInfo_Value(t,'B_SOLO_DEFEAT')~=0
  -- Invalidate the cached panel on a track recolor even when the FX is idle.
  local tint=E.color(t)
  local signature={t,name,f or -1,page,enabled,solo,mute,defeat,q,z,tint[1],tint[2],tint[3]}
  local file=d and d.sampler and E.click_file(t,f)
  if file then signature[#signature+1]=file end
  local routes
  if d and d.splitter then
   routes=E.narrow_split_routes(t,f,state.sends)
   for _,r in ipairs(routes)do
    for _,v in ipairs({r.src or -1,r.index or -1,r.dest or false,r.label,r.pre,r.count,r.pos,r.guid})do signature[#signature+1]=v end
   end
  end
  local function split(i)
   local r=routes[i]
   local send={label=r.label,split=r,nav=true,help=r.label..(r.dest and ' · Alt + Click To Remove' or '')}
   if not r.dest then return send end
   local pre={label='Pre',on=r.pre,click=function()E.toggle_send_pre(t,r)end}
   local nextSend=r.count>1 and {label=r.pos..'/'..r.count,nav=true,help='Next Send',
    click=function()state.sends[i]=r.pos%r.count+1 end} or nil
   return send,pre,nextSend
  end
  local function paint(a,b)
   local cx=a+w/2
   gfx.mode=0;gfx.a=1
   art.stripOutput.background('Drums',t,a,b,w,height,q,false)
   rect(a+5*z,b+my-2,w-10*z,endMeter-my+2,black)
   local top=b+endMeter+3*z
   local kh=math.min(24*z,24*q)
   local start=top+kh+3*z
   local function menu()E.custom_menu(t,'effect')end
   hit('fxMenu','button',name~='' and name or 'Choose Effect',a,b,w,top-b,{tooltip=true,navigation=true,click=menu})
   face(a+3*z,top,w-6*z,kh,d and 'In' or 'Choose',enabled)
   hit('fxIn','button',d and name..' In' or 'Choose Effect',a+3*z,top,w-6*z,kh,{tooltip=true,navigation=not d,
    click=d and function()E.custom_enable(t,d,not enabled)end or menu})
   if file then
    face(a+3*z,start,w-6*z,kh,'Import',false)
    hit('fxImport','button','Import Click Sound',a+3*z,start,w-6*z,kh,
     {navigation=true,tooltip=true,help=file~='' and file or 'Import Click Sound',click=function()E.import_click(t)end})
    local function note(n)return round(cache.read(R.TrackFX_GetParam,t,f,n-1)*127)end
    local function target(item,x,y,width,height)hit(item.key,item.kind,item.label,x,y,width,height,item)end
    local pianoTop=start+kh+31*z
    clickRange(rect,text,target,set,note(4),note(5),cx,pianoTop,b+endY-31*z-pianoTop,z,true)
   elseif d then
    local values={}
    local function get(n)
     if values[n]==nil then values[n]=cache.read(R.TrackFX_GetParam,t,f,n-1)end
     return values[n]
    end
    local rows=build(d,page,get,set,selectPage,split)
    local knobs,keys,titles=0,0,0
    for _,r in ipairs(rows)do
     if r.n then knobs=knobs+1 elseif r.buttons then keys=keys+1 else titles=titles+1 end
    end
    local available=b+endY-start-2*z
    local titleH=math.min(17*z,18*q)
    local keyH=math.min(kh+2*z,(available-knobs*(35*k+16*z)-titles*titleH)/math.max(1,keys))
    keyH=math.max(12*z,keyH)
    local span=(available-keys*keyH-titles*titleH)/math.max(1,knobs)
    local spacer=knobs==0 and span/(keys+1) or 0
    local pos=start+spacer
    for i,r in ipairs(rows)do
     if r.n then
      local n=r.n;local p=d.params[n];local v=r.value
      local log=p.lo>0 and p.hi/p.lo>=10 and #p.options==0
      local frac=d.splitter and E.split_fraction(v) or log and math.log(v/p.lo)/math.log(p.hi/p.lo) or (v-p.lo)/(p.hi-p.lo)
      local cy=pos+span/2
      local offset=math.min(20*k+4*z,span/2-4.5*z)
      art.customPan(cx,cy,k,clamp(frac)*2-1,r.fixed and dim or art.customLitInk)
      text(r.label,cx,cy-offset,w-4*z,(small and 10 or 11)*z,r.fixed and dim or art.customInk)
      text(r.shown,cx,cy+offset,w-4*z,(small and 10 or 11)*z,r.fixed and dim or art.customInk)
      if not r.fixed then
       local steps=round((p.hi-p.lo)/p.step)
       local stops
       if steps<=32 then
        stops={}
        for j=0,steps do stops[j+1]=r.show(p.lo+j*p.step)end
       end
       local parse=art.effectParser(d,n,r.label,r.show,v,stops)
       if name=='1176' and n>=3 or d.space and n==1 then
        parse=function(input)return tonumber(input:match('^%s*([%d.]+)%s*s?%s*$'))end
       end
       if name=='SMC 2BM' and n==1 and get(3)>.5 then
        local raw=parse;parse=function(s)if s==r.shown then return v end;local value=raw(s);if value then return value/4 end end
       end
       local function write(value)set(n,value)end
       local top=cy+offset-6*z
       hit('fxKnob'..d.id..n,'knob',r.label,a+1,pos,w-2,top-pos,{value=v,lo=p.lo,hi=p.hi,default=p.default,
        shown=r.shown,tooltip=true,help=name..' · '..r.label..' · '..r.shown,parse=parse,log=log,
        dragSteps=stops and steps or nil,resetOnDoubleClick=true,set=write,
        toFraction=d.splitter and E.split_fraction or nil,fromFraction=d.splitter and E.split_hz or nil})
       hit('fxValue'..d.id..n,'value',r.label,a+1,top,w-2,math.min(12*z,pos+span-top),
        {value=v,lo=p.lo,hi=p.hi,shown=r.shown,parse=parse,set=write})
      end
      pos=pos+span
     elseif r.buttons then
      local bw=(w-5*z)/#r.buttons
      for j,btn in ipairs(r.buttons)do
       local left=a+3*z+(j-1)*bw
       local fg=btn.red and red or btn.accent and art.customLitInk or nil
       face(left,pos,bw-z,keyH-2*z,btn.label,btn.on,fg)
       if btn.click or btn.split and btn.split.src then
        hit('fxKey'..i..'_'..j,btn.split and 'routing' or 'button',btn.help or btn.label,left,pos,bw-z,keyH-2*z,
         {tooltip=true,help=btn.help,click=btn.click,navigation=btn.nav,split=btn.split})
       end
      end
      pos=pos+keyH+spacer
     else
      text(r.title,cx,pos+titleH/2,w-3*z,11*z,art.customInk);pos=pos+titleH
     end
    end
   end
   local sh=math.min(21*z,22*q)
   face(a+3*z,b+endY,24*z,sh,'S',solo,defeat and red or nil)
   face(a+29*z,b+endY,24*z,sh,'M',false,mute and red or nil)
   hit('solo','button','Solo',a+3*z,b+endY,24*z,sh,{click=noop})
   hit('mute','button','Mute',a+29*z,b+endY,24*z,sh,{click=noop})
   local fx=cx+11*k
   rect(fx-3*k,b+638*q,6*k,279*q,black);rect(fx+3*k,b+638*q,1,279*q,art.customInk)
   for _,v in ipairs({12,6,0,-6,-12,-18,-24,-36,-48,-90})do
    local yy=b+(644+267*(1-art.curve('Drums')[1](v)))*q
    text(v==-90 and '∞' or tostring(v),a+12*z,yy,18*z,(small and 9 or 11)*z,art.customInk)
    rect(a+21*z,yy,5*z,1,art.customInk)
   end
  end
  cache.draw('nfx:'..guid,l,u,w,height,signature,paint)
  meter(t,f,d,page,live,l,u+my,w,z,mh,rh)
  local cx,py=l+w/2,u+584*q
  local pan=E.control_binding(t,'pan')
  local value=pan.get()
  local vy=py-21*k-4*z
  text(math.abs(value)<.005 and 'C' or ('%.0f%s'):format(math.abs(value)*100,value<0 and 'L' or 'R'),cx,vy,w-2,11*z,art.customInk)
  art.customPan(cx,py,k,value)
  hit('pan','knob','Pan',l,py-16*k,w,32*k,{lo=-1,hi=1,value=value,default=0,set=pan.set,resetOnDoubleClick=true})
  hit('panText','button','Edit Pan',l,vy-5*z,w,10*z,{navigation=true,click=noop,doubleClick=function()A.edit_pan(t)end})
  art.stripOutput.fader('Drums',t,l,u,w,height,q,false,hit,nil,'effect',nil,k)
  art.stripOutput.plate('Drums',t,l,u,w,height,q,false,hit,previous,nextTrack,true,true)
 end
 return draw
end

