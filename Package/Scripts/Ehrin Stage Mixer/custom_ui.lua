-- Coordinates use the 164 x 1000 Custom strip. The master keeps its loudness panel.
local labels={
 ['737']={[8]='Thresh',[9]='Ratio',[10]='Attack',[11]='Release'},
 ['130']={'In','Out','Ratio','Thresh','Attack','Release','Auto'},
 ['176']={'In','Out','Ratio','Attack','Release'},
 ['2254']={'In','Out','Ratio','Thresh','Recover'},
 ['2500']={'In','Out','Ratio','Thresh','Atk','Rel','Var','Path','Knee','Weight'},
 ['4000']={'','Ratio','Thresh','Release','Fast','Gate','Range','G Rel','Mode','G Fast'},
 ['G-Bus']={[17]='Thresh',[18]='Makeup',[19]='Attack',[20]='Release',[21]='Ratio'},
 Abbey={'','','','Mode','Hold','Recover'},Stressor={'In','Atk','Rel','Out'}
}
labels['9146']=labels['176']
local function number(v)
 if math.abs(v)>=1000 then return ('%.3gk'):format(v/1000)end
 return ('%.3g'):format(v)
end
return function(E,R,t,fx,read,panel,rect,text,button,dial,hit,value,actions,nameplate,ink,black,mon,plugins,routing,sendsOpen,armed,skin,grad,line,scale,disc,section,isaCap,pointer,face737,coords)
 local function showGraph(index)
   if not index then return end
   -- Show(...,3) alone leaves an existing floating editor behind Console.
   local window=R.TrackFX_GetFloatingWindow and R.TrackFX_GetFloatingWindow(t,index)
   if window and R.JS_Window_SetForeground then
    R.JS_Window_SetForeground(window)
   else
    if window then R.TrackFX_Show(t,index,2) end
    R.TrackFX_Show(t,index,3)
   end
 end
 local function dbText(v)
  return (('%.1f'):format(v):gsub('%.0$',''))..' dB'
 end
 local pages=skin.modulePages
 local function page(key,v)
  pages[t]=pages[t] or {}
  if v then pages[t][key]=v end
  return pages[t][key] or 1
 end
 local function get(d,n)return read(d.slot,n-1,d.params[n].default)end
 local function set(d,n,v)E.custom_write(t,d,n,v)end
 local function knob(d,n,label,x,y,r,w,fmt)
  local p=d.params[n]
  local count=math.floor((p.hi-p.lo)/p.step+.5)
  local stepped=count<=16 and d.slot~='effect'
  local kind=label
  if d.name=='7-Band Parametric EQ' then kind=label
  elseif d.name=='EQP-1A' then
   kind=({'Low Frequency','Low Boost','Low Atten','High Boost Frequency',
          'High Boost','Bandwidth','High Atten Frequency','High Atten'})[n]
  elseif d.name=='901 II' then
   kind=({'Freq','Width','Comp / Exp','Threshold'})[n%8]
  elseif d.slot=='eq' and d.name~='Exciter' then
   for _,row in ipairs(d.rows)do
    if row[1]==n then kind='Gain' elseif row[2]==n then kind='Q' elseif row[3]==n then kind='Freq' end
   end
  end
  if d.name=='BAX' then kind=(n==3 or n==4) and 'Gain' or 'Freq' end
  if d.name=='UV' and n>=13 then kind=n==13 and 'Freq' or 'Gain' end
  local function format(v)
   if d.name=='Transient Shaper' then return ('%+.0f%%'):format(v) end
   if d.name=='Smooth' then
    if n<3 then return v>=1000 and number(v/1000)..' kHz' or number(v)..' Hz' end
    return number(v)..(n==3 and ' dB' or '%')
   end
   if d.name=='Sine Kick' or d.name=='De-Esser' or d.name=='7-Band Parametric EQ' then
    if kind=='Q' then return ('%.2f'):format(v) end
    return number(v)
   end
   if d.studio then return skin.studio.format(d,n,v)end
   if d.units then return skin.returns.format(d,n,v) end
   if d.slot=='effect' then
    if d.splitter then return fmt(v) end
    if d.modulation then return ('%.1f'):format(v) end
    if d.space then
     if d.space~=0 and n==1 then return ('%.0f%%'):format(v*100)end
     if n==1 then return ('%.2f s'):format(v)end
     return number(v)..(n==2 and ' ms' or '%')
    end
    if d.name=='Roominator' then
     return n==1 and ('%.2f ft'):format(v) or n==2 and ('%.1f ft'):format(v) or number(v)..'%'
    end
    if d.name=='Chorus' then
     if n==3 then return ('%.2f Hz'):format(v) end
     if n==4 then return ('%.2f'):format(v) end
     if n==2 then return number(v) end
     return ('%g ms'):format(v)
    end
    return number(v)..(n==1 and ' ms' or ' dB')
   end
   if d.name=='901 II' then
    return kind=='Freq' and number(v) or kind=='Width' and ('%.2f'):format(v) or ('%+.1f'):format(v)
   end
   if d.name=='BAX' or d.name=='UV' or d.name=='Envelope' then
    local opt=p.options[math.floor(v+.5)+1]
    if opt then return opt end
    if kind=='Freq' then return number(v)..'Hz' end
    if kind=='Q' then return ('%.2f'):format(v) end
    if d.name=='UV' and (n==3 or n==7) and get(d,n+3)>.5 then v=v*2 end
    return ('%+.1f'):format(v)
   end
   if d.name=='737' or d.name=='737 Output' then return p.options[math.floor(v+.5)+1] or number(v) end
   if d.name=='Exciter' then
    if n==2 or n==(d.bank=='effect' and 3 or 4) then return number(v)..'Hz' end
    return number(v)..'%'
   end
   local option=p.options[math.floor((v-p.lo)/p.step+.5)+1]
   if d.name=='EQP-1A' then
    if option then return option..(n==1 and ' Hz' or ' kHz')end
    return (('%.2f'):format(v):gsub('0$',''))
   end
   if d.name=='160' then
    if n==1 then return v<1000 and ('%.1f mV'):format(v) or ('%.3f V'):format(v/1000)end
    if n==2 then return v>=119.995 and '∞:1' or (('%.2f'):format(v):gsub('0+$',''):gsub('%.$',''))..':1'end
    return ('%+.1f dB'):format(v)
   end
   if d.name=='LA-2A' then return number(v)end
   if d.name=='1176' then
    if n==3 then return ('%.0f µs'):format(800*40^((1-v)/6))end
    if n==4 then return ('%.0f ms'):format(1100*22^((1-v)/6))end
    return ('%+.1f dB'):format(v)
   end
   if d.name=='Abbey' and d.slot=='comp' then
    if n==6 then return ({'100 ms','250 ms','500 ms','1 s','2 s','5 s'})[math.floor(v+.5)]end
    return number(v)..'%'
   end
   if option and not tonumber(option) then return option end
   local value=tonumber(option) or v
   if d.name=='Gate/Exp' and n>=6 then return number(value)..(n==8 and 's' or 'dB')end
   if kind=='Freq' or d.slot=='filters' then
    if fmt and not option and fmt(v)=='Out' then return 'Out'end
    if d.name=='Pink' and n==7 and get(d,15)>.5 then value=value*3 end
    if d.name=='Pink' and n==4 and get(d,14)>.5 then value=value/3 end
    if d.name=='ISA 110' and (n==5 or n==9) and get(d,n+1)>.5 then value=value*3 end
    return number(value)..'Hz'
   elseif kind=='Q' then
    if d.name=='ISA 110' then return ('%.2f'):format(value)end
    return fmt and fmt(v) or number(value)
   elseif kind=='Ratio' then
    if d.name=='4000' and value>=20.1 then return 'Limit'end
    return number(value)..':1'
   elseif kind=='Atk' or kind=='Attack' or kind=='Rel' or kind=='Release' or kind=='G Rel' or kind=='Var' or kind=='Variable' or kind=='Gate Release' then
    if d.name=='4000' then return number(value)..' s'end
    return value>=1000 and number(value/1000)..' s' or number(value)..' ms'
   end
   local unit=kind=='Thresh' and ((d.name=='2254' or d.name=='2500') and ' dBu' or d.name=='130' and ' dBFS') or ' dB'
   return (fmt and fmt(v) or number(value))..unit
  end
  local stops
  if stepped then
   stops={}
   for j=0,count do
    local value=p.lo+p.step*j
    local s=format(value)
    if d.name=='EQP-1A' then s=p.options[j+1] end
    if kind=='Recover' then
     local ms=s:match('^([%d.]+) ms$')
     if ms then s=number(tonumber(ms)/1000)..' s'end
    end
    stops[#stops+1]=s:gsub(' ?dB.*$',''):gsub(' ?[k]?Hz$',function(h)return h:find('k') and 'k' or '' end):gsub(':1$',''):gsub(' ms$',''):gsub(' s$',''):gsub('^0%.','.'):gsub('^Variable$','Var'):gsub('^Limit$','Lim')
   end
  end
  local caption=kind=='Recover' and (d.bank=='effect' and 'Recovery' or 'Recover (s)') or label
  dial(d.slot,n-1,caption,x,y,r,p.lo,p.hi,p.default,format,not stepped and p.lo>0 and p.hi/p.lo>=10 and d.name~='Slapback Delay',stops,w,d,kind)
 end
 local function switch(d,n,label,x,y,w,target,shape)
  local p=d.params[n]
  local v=math.floor(get(d,n)+.5)
  local nextV=target or (v>=p.hi and p.lo or v+1)
  local caption=label or p.options[v-p.lo+1] or tostring(v)
  if d.name=='2500' and n==8 then caption=v==0 and 'New' or 'Old' end
  local lit=target and v==target or not target and v~=p.lo
  button(d.id..n..caption,caption,x,y,w,23,lit or label==nil,
   function()set(d,n,nextV)end,caption,nil,shape)
 end
 local function title(k,label,x,y,w)
  local d=fx.models[k]
  if d and k~='busEQ' then label=d.name=='EQP-1A' and 'Pul-Q' or d.name end
  rect(x,y+2,w,19,{26,26,28})
  if label=='7-Band Parametric EQ' then label='7-Band EQ' end
  if label=='BAX' and actions.sub then label='BAX EQ' end
  if label=='Transformer Saturation' then label='Saturation' end
  local eq=k=='eq' and d and fx[k]
  local comp=(k=='comp' or k=='effect') and d and fx[k]
  local showSC=k=='comp' and comp and E.custom_sc_available(fx)
  local paired=(eq and not actions.sub) or showSC or (k=='busEQ' and actions.effect)
  text(label,paired and 50 or (comp or eq) and 68 or x+w/2,y+11,paired and 94 or (comp or eq) and 130 or w-4,12,ink,true)
  if not d or not fx[k] then
   if k=='effect' and not d then return end
   text(d and 'Loading' or '—',x+w/2,y+(k=='comp' and 126 or k=='eq' and 150 or 60),w-4,12)
   return
  end
  if k=='eq' or k=='comp' or k=='effect' then
   local on=R.TrackFX_GetEnabled(t,fx[k])
   if eq and not actions.sub then
    button('customPre','EQ Before Compressor',99,y+2,33,19,actions.pre,
     function()E.custom_toggle_pre(t,d)end,'Pre')
   elseif showSC then
    button('compSC','Route Filters To Compressor Sidechain',99,y+2,33,19,fx.sc,
     function()E.custom_sc(t,not fx.sc)end,'SC')
   end
   button('customIn'..k,label..' In',134,y+2,27,19,on,function()E.custom_enable(t,d,not on)end,'In')
  end
  return d
 end
 local subInput=section=='subInput'
 if not section or section=='busEQ' or section=='input' or subInput then
 local width,height=164,subInput and 100 or 102
 panel(0,height,width)
 if not subInput and E.is_bus(t) then
  local f=fx.busEQ
  if f then
   local on=R.TrackFX_GetEnabled(t,f)
   title('busEQ',fx.models.busEQ.editor=='seven' and '7-Band EQ' or 'ReaEQ',1,0,width-2)
   if actions.effect then
    button('customPre','EQ Before Effect',99,2,33,19,actions.pre,
     function()E.custom_toggle_pre(t,fx.models.busEQ)end,'Pre')
   end
   button('busIn','EQ In',134,2,27,19,on,function()E.custom_enable(t,fx.models.busEQ,not on)end,'In')
   actions.curve(f,on)
   hit({key='busCurve',kind='button',navigation=true,label='Open EQ',click=function()showGraph(E.drum_fx(t).busEQ)end},3,23,width-6,height-25)
  elseif fx.models.busEQ then text('Loading EQ',width/2,50,151,12)
  else title('busEQ','Parametric',1,0,width-2)end
 else
 -- Use the same local control coordinates on both layouts.
 rect(1,2,162,19,{26,26,28})
 rect(subInput and 110 or 54,21,1,height-23,black)
 if subInput then actions.shiftInput(110)end
 local g=title('gain','Sat.',1,0,52)
 if g and g.name=='ATB' then
  local mic=get(g,2)>=.5
  local path=mic and 'Mic' or 'Line'
  button('atbInputPath','Mic/Line',3,24,48,18,mic,
   function()set(g,2,mic and 0 or 1)end,path)
  local n=mic and 4 or 3
  local p=g.params[n]
  dial('gain',n-1,'',27,64,15,p.lo,p.hi,p.default,dbText,false,nil,50,g,path..' Gain')
 elseif g and g.name=='Color' then
  text('Drive',27,33,49,12,ink,true)
  dial('gain',0,'',27,61,17,0,60,0,dbText,false,nil,50,g,'Drive')
 elseif g and g.name=='Clipper' then
  for n,label in ipairs({'Drive','Ceil'})do
   local p=g.params[n]
   local cy=n==1 and 41 or 81
   text(label,41.5,cy-6,23,10,ink,true)
   dial('gain',n-1,'',15,cy,10,p.lo,p.hi,p.default,function(v)return ('%.1f'):format(v)end,
     false,nil,23,g,n==1 and 'Drive' or 'Ceiling',41.5)
  end
 elseif g and g.name=='Transformer Saturation' then
  local tone=page('transformer')==1
  button('transformerPage','Change Saturation Page',2,2,50,19,not tone,
    function()page('transformer',tone and 2 or 1)end,tone and 'Tone' or 'Drive',true)
  for i=1,2 do
   local n=tone and i or i+2
   local cy=i==1 and 41 or 81
   if n==4 then switch(g,4,'Z-Drive',3,69,48)
   else
    local label=({'Low','High','Harm'})[n]
    text(label,41,cy-7,24,11,ink,true)
    dial('gain',n-1,'',15,cy,10,0,100,0,function(v)return number(v)..'%'end,false,nil,23,g,label,41.5)
   end
  end
 elseif g and g.name=='Silky' then
  for n,label in ipairs({'High','Low'})do
   local p=g.params[n]
   local cy=n==1 and 41 or 81
   dial('gain',n-1,'',18.5,cy,17,p.lo,p.hi,p.default,function(v)return number(v)..'%' end,
    false,nil,17,g,label..' Texture',44.5)
  end
 elseif g and g.name=='ISA' then
  -- The ring is registered first so the raised Gain cap owns the center.
  local function rotor(n,label,cy,r,col)
   local p=g.params[n]
   local v=get(g,n)
   local x,y=27,61
   isaCap(x,y,r,(v-p.lo)/(p.hi-p.lo),n==1)
   local shown=('%+.1f'):format(v)
   local key='custom_gain_'..(n-1)
   local function change(a)set(g,n,a)end
   local function parse(a)return tonumber(a:match('[-+]?%d+%.?%d*'))end
   text(label..' '..shown,x,cy,52,10,col,true)
   hit({key=key,kind='knob',label=label,tooltip=true,eqReset=true,round=true,
    help='ISA • '..label..' • '..shown..' dB',shown=shown,parse=parse,value=v,
    lo=p.lo,hi=p.hi,default=p.default,set=change},x-r,y-r,2*r,2*r)
   hit({key=key..'Value',kind='value',label=label,shown=shown,parse=parse,
    value=v,lo=p.lo,hi=p.hi,set=change},2,cy-7,50,14)
  end
  rotor(4,'Trim',92,22,{166,177,197})
  rotor(1,'Gain',30,13,{249,194,52})
 elseif g then knob(g,g.rows[1][1],'Gain',27,61,18,48,function(v)return ('%+.1f'):format(v)end)end
 if subInput then actions.shiftInput(-164)end
 local f=fx.models.filters
 if subInput and f and fx.filters then
  local on=R.TrackFX_GetEnabled(t,fx.filters)
  button('customInfilters','Filter In',134,2,27,19,on,
   function()E.custom_enable(t,f,not on)end,'In')
 end
 if f and f.name=='Sine Kick' and fx.filters then
  local tune=page('sine')==1
  button('sinePage','Change Sine Kick Page',56,2,subInput and 77 or 106,19,not tune,
    function()page('sine',tune and 2 or 1)end,tune and 'Sine Kick' or 'Envelope',true)
  if tune then
   knob(f,1,'Hz',73,51,10,34)
   knob(f,5,'Thr',109,51,10,34)
   knob(f,4,'Level',145,51,10,34)
   local wave=math.floor(get(f,8)+.5)
   button('sineWave','Waveform',56,82,106,18,false,function()
    set(f,8,(math.floor(get(f,8)+.5)+1)%4)
   end,f.params[8].options[wave+1])
  else
   knob(f,2,'Hold',82,51,10,50)
   knob(f,3,'Rel',136,51,10,50)
   button('sineAudition','Audition',56,82,106,18,get(f,6)>.5,function()set(f,6,get(f,6)>.5 and 0 or 1)end,'Audition')
  end
 elseif f and f.name=='Gate/Exp' and fx.filters then
  local page=skin.filterPage[t]
  local sc=get(f,11)>.5
  if subInput then
   button('gatePage','Change Gate Page',55,2,53,19,page,
    function()skin.filterPage[t]=not page end,page and 'HP/LP' or 'Gate/Exp',true)
  else
   button('gateFilters','High And Low Pass',55,2,38,19,page,function()skin.filterPage[t]=true end,'HP/LP',true)
   button('gateControls','Gate/Exp',94,2,45,19,not page,function()skin.filterPage[t]=nil end,'Gate/Exp',true)
  end
  button('gateSC','Route Filters To Gate Sidechain',subInput and 109 or 140,2,23,19,sc,function()set(f,11,sc and 0 or 1)end,'SC')
  if page then
   knob(f,1,'HPF',82,51,10,51,function(v)return v<=20 and 'Out' or number(v)end)
   knob(f,2,'LPF',136,51,10,51,function(v)return v>=20000 and 'Out' or number(v)end)
  else
   knob(f,6,'Thr',73,51,10,34)
   knob(f,7,'Range',109,51,10,34)
   knob(f,8,'Rel',145,51,10,34)
  end
  local expand,fast=get(f,9)>.5,get(f,10)>.5
  button('gateExpand','Expander Mode',56,82,55,18,expand,function()set(f,9,expand and 0 or 1)end,'Expand')
  button('gateFast','Fast Attack',112,82,50,18,fast,function()set(f,10,fast and 0 or 1)end,'Fast')
 else
 local f=title('filters',subInput and 'Filter' or 'FILTERS',55,0,subInput and fx.filters and 78 or 108)
 if f then
  if f.studio then
   if f.name=='Stereo Width' then knob(f,1,'Width',81,59,15,48)
   else knob(f,1,'Mid',82,61,20,50);knob(f,2,'Side',136,61,20,50)end
   if f.name=='Stereo Width' then
    hit({key='scopeOpen',kind='button',label='Open Stereo Width',navigation=true,click=function()showGraph(E.drum_fx(t).filters)end},107,28,51,68)
   end
  elseif f.name=='Abbey' then
   switch(f,1,'Filters In',60,49,97)
  elseif f.name=='737' then
   knob(f,7,'High Pass',109,61,18,86)
  elseif f.name=='A-Range' then
   for n,s in ipairs({'25','50','100','9k','12k','15k'})do switch(f,n,s,56+(n-1)%3*35,n<=3 and 30 or 61,34)end
  else
   for n=1,#f.rows[1]do
    knob(f,n,n==1 and 'HPF' or 'LPF',f.name=='1073' and 109 or n==1 and 82 or 136,61,18,f.name=='1073' and 88 or 52,
     function(v)return (n==1 and v<=20 or n==2 and v>=20000) and 'Out' or number(v)end)
   end
  end
 end
 end
 end
 end
 if subInput then actions.shiftInput(54)end
 local function stressorSwitches(c,dy)
   local ratio=math.floor(get(c,5)+.5)
   for i,s in ipairs(c.params[5].options)do
    local name=i==8 and 'Nuke' or s..':1'
    button(c.id..'5'..s,name,3+(i-1)%4*40,i<=4 and 246+dy or 270+dy,38,23,ratio==i-1,
     function()set(c,5,i-1)end,s)
   end
   for i,spec in ipairs({{6,'Detector HP • 100 Hz','DHP'},{12,'Detector Emphasis • 6 kHz','6k'},{13,'Audio HP • Bessel','HP'}})do
    local n=spec[1]
    local on=get(c,n)>.5
    button(c.id..'Filter'..n,spec[2],3+(i-1)*32,294+dy,30,23,on,function()set(c,n,on and 0 or 1)end,spec[3])
   end
   local v=math.floor(get(c,7)+.5)
   for i=1,2 do
    local on=v&i~=0
    button('customDist'..i,'Dist '..(i+1),99+(i-1)*32,294+dy,30,23,on,
     function()set(c,7,on and (v~i) or i)end,'D'..(i+1))
   end
   text('1% THD',46,326+dy,56,12);text('Redline',123,326+dy,55,12)
 end
 local large=section=='effect'
 local c
 local rule={83,80,78}
 if large then
  panel(102,619)
  local d=title('effect','No Module',1,102,162)
  if not d then return end
  if d.sampler then
   local file=E.click_file(t,fx.effect)
   button('clickFile','Import Click Sound',9,130,146,31,false,function()E.import_click(t)end,'Import Click Sound',true)
   if file~='' then text(file,82,173,144,13,ink,true)end
   local function note(n)return math.floor(read('effect',n-1,d.params[n].default/127)*127+.5)end
   skin.clickRange(rect,text,hit,function(n,v)set(d,n,v)end,note(4),note(5),82,211,375,scale,false)
  elseif d.units then
   skin.returns.paint(t,R,d,get,set,knob,button,text,line,rect,disc,hit)
  elseif d.splitter then
   local function hz(v)return ('%.0f Hz'):format(v)end
   knob(d,1,'Low Split',42,259,28,76,hz)
   knob(d,2,'High Split',122,259,28,76,hz)
  elseif d.name=='1176' then
   skin.scale(rect,grad,line,text,d.name)
   knob(d,1,'Input',82,235,45,112)
   knob(d,2,'Output',82,372,45,112)
   rect(8,445,148,1,rule)
   knob(d,3,'Attack',42,499,27,76)
   knob(d,4,'Release',122,499,27,76)
   text('Ratio',82,563,90,13,ink,true)
   for i,s in ipairs(d.params[5].options)do
    button(d.id..'Ratio'..i,s=='All' and s or s..':1',4+(i-1)*31.5,578,30,28,
     math.floor(get(d,5)+.5)==i-1,function()set(d,5,i-1)end)
   end
  elseif d.slot=='comp' then c=d
  elseif d.name=='Exciter' then
   for bank,heading in ipairs({'Big Bottom','Aural Exciter'})do
    local top=124+(bank-1)*246
    if bank==2 then rect(6,top,152,1,rule)end
    text(heading,68,top+17,120,14,ink,true)
    local n=4+bank
    local on=get(d,n)>.5
    button('exciterIn'..bank,heading..' In',128,top+6,30,22,on,
     function()set(d,n,on and 0 or 1)end,'In')
    local first=2*bank-1
    knob(d,first,bank==1 and 'Drive' or 'Tune',82,top+86,31,110)
    knob(d,first+1,bank==1 and 'Tune' or 'Harmonics',82,top+190,31,110)
   end
  else
   skin.effect(d,get,set,knob,button,text,line,rect,disc,skin.litInk,grad,hit)
  end
  if not c then return end
 elseif not section or section=='comp' then
  panel(102,337)
  c=title('comp','Compressor',1,102,162)
 end
 if c and c.studio then
  skin.studio.paint(c,get,set,knob,button,hit,function()
   local fxNow=E.drum_fx(t)
   local k=c.bank or 'comp'
   if fxNow.models[k]==c then showGraph(fxNow[k])end
  end,large)
 elseif c and c.name=='Transient Shaper' then
  local height=large and 183 or 82
  local y=128
  rect(5,y,154,height,{17,22,25})
  for i=1,5 do rect(5+i*26,y,1,height,{46,56,60}) end
  for i=1,3 do rect(5,y+i*height/4,154,1,{46,56,60})end
  local punch,sustain=get(c,1)*.09,get(c,2)*.06
  local amp=(height-4)/math.max(1,10^(math.max(punch,sustain)/20))
  local prev,shaped
  for i=0,149 do
   local t=i%75
   local a=(1-math.exp(-t/2))*math.exp(-t/28)
   local u=y+height-2-amp*a
   local b=y+height-2-amp*a*10^((sustain+(punch-sustain)*math.exp(-t/12))/20)
   if prev then
    line(i+6,prev,i+7,u,{165,176,185})
    line(i+6,shaped,i+7,b,{242,172,100})
   end
   prev,shaped=u,b
  end
  hit({key='transientGraph',kind='button',navigation=true,label='Open Transient Shaper',
    click=function()showGraph(E.drum_fx(t)[c.bank or 'comp'])end},5,y,154,height)
  knob(c,1,'Punch',large and 82 or 42,large and 390 or 272,large and 41 or 26,78)
  knob(c,2,'Sustain',large and 82 or 122,large and 536 or 272,large and 41 or 26,78)
 elseif c and c.name=='De-Esser' then
  knob(c,1,'Freq',82,large and 230 or 175,large and 44 or 25,124)
  knob(c,2,'Threshold',42,large and 398 or 260,large and 28 or 20,76)
  knob(c,3,'Range',122,large and 398 or 260,large and 28 or 20,76)
  switch(c,4,'Solo Removal',12,large and 540 or 308,140)
 elseif c and c.name=='Compactor' then
  for n,label in ipairs({'Low','High','Limit'})do
   local x=21+(n-1)*59
   text(label:upper(),x,134,42,11,skin.compactorColors[n],true)
   rect(x-3,153,6,large and 410 or 155,black)
   for j=0,12 do
    local w=j%3==0 and 6 or 3
    local tick=158+(large and 400 or 145)*j/12
    rect(x-9-w,tick,w,1,ink);rect(x+9,tick,w,1,ink)
   end
  end
 elseif c and c.mastering then
  skin.mastering.paint(t,c,get,set,rect,grad,line,text,button,hit,skin,disc,pointer,coords)
 elseif c then
  if c.name=='G-Bus' then
   rect(2,123,160,42,{27,27,28})
   for i=0,153 do
    local v=114+120*math.cos(i*.046-1.5)^12
    rect(5+i,124,1,39,{v,v+5,v+8})
   end
   skin.scale(rect,grad,line,text,c.name)
   text('dB COMPRESSION',82,154,78,8,ink,true)
  elseif c.name=='160' then
   skin.scale(rect,grad,line,text,c.name)
   switch(c,4,'Input',4,165,45,0)
   switch(c,4,'Output',51,165,48,1)
   switch(c,4,'Change',101,165,59,2)
   text('Below',23,239,42,11,ink,true)
   text('Above',141,239,42,11,ink,true)
  elseif c.name=='737' then face737()
  elseif skin.analog(c) then skin.scale(rect,grad,line,text,c.name)
  elseif c.meter>0 then
   rect(3,125,158,32,black)
   if c.name=='4000' then
    text('Comp',20,131,31,10,ink,true)
    text('Gate',20,151,31,10,ink,true)
   elseif c.name=='130' then
    text('GR',16,141,22,11,ink,true)
   end
   for i,step in ipairs(skin.grSteps[c.name])do
    local cy=c.name=='4000' and 141 or c.name=='130' and 148 or i%2==0 and 131 or 151
    text(step.db,step.x,cy,17,10,ink,true)
   end
  end
  if large then
   local name=c.name
   local function one(n,l,y,r)knob(c,n,l,82,y,r or 44,132)end
   local function pair(a,b,y,r)
    for i,n in ipairs({a,b})do knob(c,n,labels[name][n],i==1 and 42 or 122,y,r or 31,76)end
   end
   local function modes(n,y)
    local opts=c.params[n].options
    for i,v in ipairs(opts)do switch(c,n,v,4+(i-1)*158/#opts,y,158/#opts-2,i-1)end
   end
   if name=='LA-2A' then
    one(2,'Peak Reduction',266,59);one(1,'Gain',463,59);modes(3,580)
   elseif name=='160' then
    one(1,'Threshold',267,36);one(2,'Compression',405);one(3,'Output Gain',548)
   elseif name=='G-Bus' then
    one(17,'Threshold',248,48);pair(21,18,394);pair(19,20,541)
   elseif name=='737' then
    pair(8,9,276);pair(10,11,462);switch(c,13,'Link',4,577,77);switch(c,15,'Fast',83,577,77)
   elseif name=='Stressor' then
    pair(1,4,252);pair(2,3,419);text('Ratio',82,511,104,13,ink,true)
    stressorSwitches(c,282)
   elseif name=='Abbey' then
    one(5,'Hold',266,56);one(6,'Recover',457,56);modes(4,578)
   elseif name=='4000' then
    pair(3,2,221,27);knob(c,4,'Release',42,328,27,76);switch(c,5,'Fast',86,316,72)
    rect(6,385,152,1,rule);pair(6,7,442,27);one(8,'Gate Release',541,22)
    switch(c,9,nil,4,586,77);switch(c,10,'G Fast',83,586,77)
   elseif name=='2500' then
    pair(1,2,215,26);pair(4,3,321,26);pair(5,6,427,26);one(7,'Variable',522,21)
    for i=8,10 do text(labels[name][i],30+(i-8)*52,575,51,12,ink,true);switch(c,i,nil,5+(i-8)*52,586,50)end
   elseif name=='130' then
    pair(1,2,232);pair(4,3,367);pair(5,6,502);switch(c,7,'Auto',32,579,100)
   else
    pair(1,2,240);one(3,'Ratio',393,49);pair(4,5,543)
   end
  elseif c.name=='G-Bus' then
   knob(c,17,'Threshold',44,196,14,74)
   knob(c,18,'Make Up',120,196,14,74)
   knob(c,19,'Attack',41,260,14,74)
   knob(c,20,'Release',123,260,14,74)
   knob(c,21,'Ratio',82,301,14,74)
   text('ms',41,288,32,10,ink,true);text('s',123,288,32,10,ink,true)
  elseif c.name=='160' then
   knob(c,1,'Threshold',82,226,18,81)
   knob(c,2,'Compression',42,299,16,78)
   knob(c,3,'Output Gain',122,299,16,78)
  elseif c.name=='1176' then
   for n,name in ipairs({'Input','Output','Attack','Release'})do
    knob(c,n,name,n%2==1 and 42 or 122,n<=2 and 201 or 270,n<=2 and 17 or 15,76)
   end
   for i,s in ipairs(c.params[5].options)do switch(c,5,s,4+(i-1)*31.5,307,30,i-1)end
  elseif c.name=='LA-2A' then
   knob(c,1,'Gain',42,227,31,76)
   knob(c,2,'Peak Reduction',122,227,31,78)
   for i,s in ipairs(c.params[3].options)do switch(c,3,s,4+(i-1)*79,302,77,i-1)end
  elseif c.name=='Stressor' then
   for n=1,4 do knob(c,n,labels.Stressor[n],21+(n-1)*40,n%2==1 and 190 or 207,14,38)end
   stressorSwitches(c,0)
  else
   local rows=c.name=='2500' and {{4,3,1,2},{5,6,7},c.rows[3]}
    or c.name=='2254' and {{1,3,2},{4,5}} or c.rows
   for row,cells in ipairs(rows)do
    for j,n in ipairs(cells)do
     local w=158/#cells
     local x=3+w*(j-.5)
     if row==3 or c.name=='Abbey' and row==2 then
      -- A nil label displays the current value and stays illuminated.
      local caption=c.name=='737' and (n==13 and 'Link' or 'Fast') or nil
      if c.name=='4000' and n~=9 or c.name=='130' then caption=labels[c.name][n]end
      switch(c,n,caption,x-w/2,307,w-2)
     else
      -- Reserve the bottom switch row only on models which use it.
      local single=c.name=='Abbey'
      local bottom=(single or #c.rows==3) and 305 or 333
      local top=skin.analog(c) and 165 or 155
      local pitch=(bottom-top)/(single and 1 or 2)
      local cy=top+(row-.5)*pitch+1
      local radius=math.floor(math.min(w/2-5,(pitch-38)/2,32))
      if row==1 and j==2 and (c.name=='176' or c.name=='2254' or c.name=='9146' or c.name=='G-Bus') then
       cy=cy+4
       if c.name=='9146' then radius=14 end
      end
      if c.name=='737' then cy=row==1 and 210 or 273;radius=14 end
      knob(c,n,labels[c.name][n],x,cy,radius,w-2)
     end
    end
   end
  end
 end
 if not section or section=='eq' then
 panel(337,619)
 local eqp=fx.models.eq and fx.models.eq.name=='EQP-1A'
 local exciter=fx.models.eq and fx.models.eq.name=='Exciter'
 local q=title('eq',exciter and 'Exciter' or 'EQ',1,337,162)
 if q and q.name=='Smooth' then
  hit({key='smoothGraph',kind='button',navigation=true,label='Open Smooth',
    click=function()showGraph(E.drum_fx(t)[q.bank or 'eq'])end},5,363,154,58)
  knob(q,3,'Threshold',42,465,19,80)
  knob(q,4,'Amount',122,465,19,78)
  knob(q,1,'Low',42,553,19,78)
  knob(q,2,'High',122,553,19,78)
  local resolution=math.floor(get(q,9)+.5)
  button('smoothResolution','Smooth Resolution',6,595,152,21,false,function()
   set(q,9,(math.floor(read(q.bank or 'eq',8,2)+.5)+1)%4)
  end,q.params[9].options[resolution+1])
 elseif q and q.name=='7-Band Parametric EQ' then
  local key=q.bank or 'eq'
  local band=page(key)
  actions.thumbnail(key,band,2,361)
  hit({key='paramGraph',kind='button',label='Open 7-Band EQ',navigation=true,
    click=function()showGraph(E.drum_fx(t)[key])end},2,361,160,78)
  for i=1,7 do
   button('paramBand'..i,'Band '..i,3+(i-1)*22.6,444,21,23,band==i,function()page(key,i)end,tostring(i),true)
  end
  local n=(band-1)*5
  knob(q,n+1,'Freq',29,508,16,52)
  knob(q,n+2,'Gain',82,508,16,50)
  knob(q,n+3,'Q',135,508,16,50)
  switch(q,n+4,nil,5,554,92)
  switch(q,n+5,'In',5,584,92)
  knob(q,36,'Output',130,581,15,60)
 elseif q and q.name=='901 II' then
  local view=skin.dynamic901.state(t,q.bank or 'eq')
  local page=view.page
  local row=q.rows[page]
  for j,label in ipairs({'Hz','Oct','C/Exp','dBu'})do
   knob(q,row[j],label,22+(j-1)*40,515,13,39)
  end
  local mode=(page==1 or page==4) and 'Shelf' or 'Defeat'
  for j,label in ipairs({'In',mode,'Below','Fast'})do
   local n=row[4+j]
   local on=get(q,n)>.5
   button('custom901Switch'..j,label,({4,34,82,125})[j],551,({28,46,41,35})[j],26,on,
    function()set(q,n,on and 0 or 1)end,label)
  end
  for j,label in ipairs({'LF','LM','HM','HF'})do
   local left=4+(j-1)*39.5
   button('custom901Page'..j,label,left,585,37.5,28,page==j,function()view.page=j end,label,true)
   rect(left+2,582,33.5,2,skin.dynamic901.colors[j])
  end
  local graph=skin.dynamic901
  hit({key='custom901Spec',kind='button',label='Spec',tooltip=true,help='Toggle Spectrum Analyzer',click=function()
   local index=E.drum_fx(t)[q.bank or 'eq']
   if index then set(q,35,R.TrackFX_GetParam(t,index,34)>.5 and 0 or 1) end
  end},5+graph.specX,362,graph.specWidth,graph.header)
  hit({key='custom901Open',kind='button',navigation=true,label='Show Graph',tooltip=true,help='Show Graph',click=function()
   local index=E.drum_fx(t)[q.bank or 'eq']
   showGraph(index)
  end},5,362+graph.header,154,120-graph.header)
 elseif q and exciter then
  for bank,heading in ipairs({'Big Bottom','Aural Exciter'})do
   local top=359+(bank-1)*129
   if bank==2 then rect(5,top,154,1,{83,80,78})end
   text(heading,72,top+14,118,13,ink,true)
   local n=6+bank
   local on=get(q,n)>.5
   button('customExciterIn'..bank,heading..' In',134,top+4,27,19,on,
    function()set(q,n,on and 0 or 1)end,'In')
   local names=bank==1 and {'Drive','Tune','Mix'} or {'Tune','Harmonics','Mix'}
   for i,label in ipairs(names)do
    knob(q,3*(bank-1)+i,label,82+(i-2)*54,top+74,19,52)
   end
  end
 elseif q and q.name=='560' then
  local bands={'16k','8k','4k','2k','1k','500','250','125','63','31'}
  local function travel(v)
   local a=math.abs(v)
   return .5+(v<0 and -1 or 1)*(a<=4 and a/16 or .25+(a-4)/32)
  end
  local function gain(f)
   local a=math.abs(f-.5)
   return (f<.5 and -1 or 1)*(a<=.25 and a*16 or 4+(a-.25)*32)
  end
  for n,hz in ipairs(bands)do
   local y=373+(n-1)*25
   local v=get(q,n)
   local x=42+84*travel(v)
   text(hz,18,y,31,11,ink,true)
   text(('%+.1f'):format(v),146,y,33,10)
   for j=-4,4 do rect(84+j*10.5,y-6,1,12,ink)end
   rect(40,y-2,88,4,black)
   if n==5 then grad(x-6,y-8,13,16,{255,91,81},{157,20,24})
   else grad(x-6,y-8,13,16,{252,253,255},{146,166,186}) end
   rect(x,y-7,1,14,black)
   local function writeGain(nextValue)set(q,n,nextValue)end
   hit({key='custom_eq_'..(n-1),kind='knob',horizontal=true,travel=84*scale,toFraction=travel,fromFraction=gain,
    label=hz..' Hz',tooltip=true,help=('560 • %s Hz • %+.1f dB'):format(hz,v),
    value=v,lo=-12,hi=12,default=0,eqReset=true,set=writeGain},4,y-11,125,22)
   hit({key='custom_eq_'..(n-1)..'Value',kind='value',label='560 '..hz..' Hz Gain',
    value=v,shown=('%+.1f'):format(v),lo=-12,hi=12,set=writeGain},129,y-11,34,22)
  end
 elseif q and q.name=='BAX' then
  for n,label in ipairs({'Low Cut','Low Hz','Low dB','High dB','High Hz','High Cut'})do
   local i=({5,3,1,2,4,6})[n]
   knob(q,n,label,i%2==1 and 41 or 123,400+85*math.floor((i-1)/2),18,80)
  end
 elseif q and q.name=='UV' then
  local radius=15
  for i,n in ipairs({1,3,7,11})do
   local cy=382+(i-1)*50
   local mid=i==2 or i==3
   knob(q,n,'',22,cy,radius,40)
   text(({'HF','HMF','LMF','LF'})[i],143,cy-9,38,10,ink,true)
   if mid then
    knob(q,n+1,'',62,cy,radius,38)
    switch(q,n+3,'Focus',124,cy,38)
   end
   knob(q,mid and n+2 or n+1,'',mid and 102 or 86,cy,radius,mid and 42 or 68)
  end
  knob(q,13,'',43,587,radius,70)
  knob(q,14,'',119,585,radius,65)
  text('HPF',43,564,50,10)
  text('Trim',119,562,50,10)
 elseif q and q.name=='Envelope' then
  local mode=math.floor(get(q,5)+.5)
  switch(q,5,nil,10,369,144)
  for n,label in ipairs(mode==2 and {'High dB','High Hz','Low dB','Low Hz'} or {'Attack','Freq A','Sustain','Freq S'})do
   local x=n%2==1 and 42 or 122
   local y=n<=2 and 441 or 537
   if n==4 and mode==0 then
    switch(q,6,'Auto Gain',85,y-11,74)
   else knob(q,n,label,x,y,23,76) end
  end
 elseif q and eqp then
  local function bank(top,heading,controls)
   local half=#heading*3.1+5
   line(6,top+6,82-half,top+6,ink)
   line(82+half,top+6,158,top+6,ink)
   text(heading,82,top+6,2*half-4,10,ink,true)
   local cy=top+48
   for _,item in ipairs(controls)do
    local n,x,label=item[1],item[2],item[3]
    local pot=#q.params[n].options==0
    text(label,x,top+19,51,10,ink,true)
    knob(q,n,'',x,cy,pot and 14 or 15,52)
    if pot then
     -- Engraved numbers share the pointer sweep without quantizing the pot.
     for i=0,10 do
      local a=skin.angle(q,i/10)
      local dx,dy=math.sin(a),-math.cos(a)
      line(x+dx*14.5,cy+dy*14.5,x+dx*16,cy+dy*16,ink)
      text(i,x+dx*20.5,cy+dy*20.5,11,9,ink,true)
     end
     if n==6 then
      text('Sharp',x-14,cy+34,27,9,ink,true)
      text('Broad',x+14,cy+34,27,9,ink,true)
     end
    end
   end
  end
  bank(359,'LOW FREQUENCY',{{2,29,'BOOST'},{3,82,'ATTEN'},{1,135,'Hz'}})
  bank(443,'HIGH BOOST',{{5,29,'BOOST'},{6,82,'BANDWIDTH'},{4,135,'kHz'}})
  bank(533,'HIGH ATTENUATION',{{8,44,'ATTEN'},{7,120,'kHz'}})
 elseif q and q.name=='A-Range' then
  -- Each band gets separate full-travel horizontal gain and frequency controls.
  for i,row in ipairs(q.rows)do
   local top=359+(i-1)*64
   local band=({'HF','HM','LM','LF'})[i]
   if i>1 then rect(5,top,154,1,{95,90,83})end
   text(band,16,top+12,26,11,ink,true)
   local function slider(n,cy,freq)
    local p=q.params[n]
    local v=get(q,n)
    local start,travel=16,132
    local cx=start+travel*(v-p.lo)/(p.hi-p.lo)
    local label=band..(freq and ' Frequency' or ' Gain')
    local shown=freq and number(tonumber(p.options[math.floor(v+.5)+1]))..'Hz' or ('%+.1f dB'):format(v)
    if not freq then text(shown,82,top+11,80,12);text('Gain / Hz',136,top+11,50,10)end
    local count=freq and 3 or 10
    for j=0,count do
     local pos=start+travel*j/count
     rect(pos,cy-5,1,10,ink)
     if freq then text(number(tonumber(p.options[j+1])),pos,cy+12,30,10,j==math.floor(v+.5) and {255,217,102} or ink)end
    end
    rect(start-3,cy-2,travel+6,5,black)
    rect(cx-8,cy-7,16,15,black)
    grad(cx-7,cy-6,14,13,freq and {169,171,174} or {246,231,190},freq and {89,86,96} or {171,149,115})
    rect(cx-1,cy-6,2,13,black)
    hit({key='custom_eq_'..(n-1),kind='knob',horizontal=true,travel=travel*scale,
     options=freq and p.options or nil,label=label,tooltip=true,help='A-Range • '..label..' • '..shown,
     value=v,lo=p.lo,hi=p.hi,default=p.default,eqReset=true,
     set=function(nextValue)set(q,n,nextValue)end},5,cy-9,154,freq and 16 or 18)
    if freq then
     hit({key='custom_eq_value_'..n,kind='value',label=label,shown=shown,options=p.options,
      parse=skin.parser(q,n,'Freq',function(a)return p.options[a+1]..' Hz'end,v,p.options),
      value=v,lo=p.lo,hi=p.hi,set=function(a)set(q,n,a)end},1,cy+7,162,11)
    end
   end
   slider(row[1],top+25,false)
   slider(row[3],top+44,true)
   local n=row[1]
   local p=q.params[n]
   hit({key='custom_eq_value_'..n,kind='value',label=band..' Gain',value=get(q,n),lo=p.lo,hi=p.hi,
    set=function(v)set(q,n,v)end},42,top+4,80,14)
  end
 elseif q and q.name=='737' then
  for i,row in ipairs(q.rows)do
   local cy=393+(i-1)*62
   knob(q,row[1],({'HF','HMF','LMF','LF'})[i],30,cy,12.5,55)
   if row[4] then
    switch(q,row[2],'Q',60,cy-24,40)
    switch(q,row[3],'×10',60,cy+1,40)
    knob(q,row[4],'Freq',132,cy,12.5,56)
   else switch(q,row[2],nil,82,cy-12,72)end
  end
 elseif q and q.name=='ATB' then
  text('Gain',35,366,60,12)
  text('Freq',129,366,60,12)
  for i,row in ipairs(q.rows)do
   local cy=397+(i-1)*60
   knob(q,row[1],'',35,cy,17,64)
   if row[2]>0 then
    switch(q,row[2],nil,99,cy-10,60)
    if row[4] then
     local on=get(q,row[4])>.5
     button('customATBHPF','80 Hz High Pass',98,cy+15,62,22,on,
      function()set(q,row[4],on and 0 or 1)end,'HPF 80 Hz')
    end
   else
    knob(q,row[3],'',129,cy,17,64)
   end
   text(({'HF','HMF','LMF','LF'})[i],82,cy,31,10,ink,true)
  end
 elseif q then
  local ssl=q.name=='Brown' or q.name=='Black' or q.name=='Pink'
  local api=q.name=='550'
  local four=api and get(q,1)>.5
  local rows=q.rows
  if api then
   rows=four and {{19,20,18},{17,0,16},{15,0,14},{12,13,11}} or {{8,9,7},{6,10,5},{3,4,2}}
   button('custom550','550 Model',58,360,48,20,true,function()set(q,1,four and 0 or 1)end,four and 'B' or 'A')
  end
  local gainX=api and 35 or #rows==2 and 56 or 32
  local freqX=164-gainX
  text('Gain',gainX,366,50,12)
  local isa=q.name=='ISA 110'
  if ssl or isa then text('Q',isa and 70 or 82,366,38,12)end
  if #rows>2 then text('Freq',isa and 111 or freqX,366,50,12)end
  for i,row in ipairs(rows)do
   local h=240/#rows
   local y=368+(i-.5)*h
   local radius=#rows==2 and 36 or #rows==3 and (row[2]>0 and 21 or 22) or row[4] and 14 or 15
   if i>1 and not four then rect(5,y-h/2+6,154,1,{83,80,78})end
   if api then radius=#rows==3 and 25 or 18 end
   local edge=i==1 or i==#rows
   local range=15
   if ssl then
    if q.name=='Pink' then range=edge and (i==1 and 20 or 18) or 22
    elseif q.name=='Black' and (not edge or get(q,row[2])>0) then range=18 end
   end
   knob(q,row[1],'',gainX,y,radius,isa and row[4] and 44 or api and 68 or #rows==2 and 96 or 56,ssl and function(v)return ('%+.1f'):format(v*range)end)
   if row[2]>0 then
    if api and row[2]==10 then
     local on=get(q,10)>.5
     button('custom550BP','550A Band Pass',68,y-11,28,23,on,function()set(q,10,on and 0 or 1)end,'BP')
    elseif edge then
     if api then
      switch(q,row[2],'Shelf',70,y-11,24,nil,i==1 and 'high' or 'low')
     else
      local caption=ssl and (q.name=='Pink' and (i==1 and '×3' or '÷3') or 'Bell') or nil
      switch(q,row[2],caption,60,y-11,44)
     end
    else
     knob(q,row[2],'',row[4] and 70 or 82,y,radius,isa and 32 or 38,ssl and function(v)return number(.5*(q.name=='Black' and 9 or 5)^v)end)
    end
   end
   if row[3]>0 then knob(q,row[3],'',row[4] and 111 or freqX,y,radius,api and 68 or isa and row[4] and 48 or row[4] and 40 or 56)
   else text(#rows==3 and '12k' or q.name=='610-A' and (i==1 and '10k' or '100') or i==1 and 'Treble' or 'Bass',127,y,58,13) end
   if row[4] then switch(q,row[4],isa and 'X3' or nil,132,y-11,29)end
  end
 end
 end
 if section=='tape' then
  panel(0,102)
  local d=fx.models.tape
  if d and d.editor=='exciter' and fx.tape then
   local low=page('satExciter')==2
   local name=low and 'Big Bottom' or 'Exciter'
   local toggle=low and 7 or 8
   local active=get(d,toggle)>.5
   local enabled=R.TrackFX_GetEnabled(t,fx.tape)
   button('satPage','Change Saturation Page',2,2,94,19,false,
    function()page('satExciter',low and 1 or 2)end,name,true)
   button('satBank',name..' On',98,2,34,19,active,
    function()set(d,toggle,active and 0 or 1)end,'On')
   button('customIntape','Exciter And Big Bottom In',134,2,27,19,enabled,
    function()E.custom_enable(t,d,not enabled)end,'In')
   for j,label in ipairs(low and {'Drive','Tune','Mix'} or {'Tune','Harm','Mix'})do
    local n=low and j or j+3
    local cx=28+(j-1)*54
    local p=d.params[n]
    text(label,cx,33,50,12,ink,true)
    dial('tape',n-1,'',cx,61,17,p.lo,p.hi,p.default,
     function(v)return number(v)..((n==2 or n==4) and 'Hz' or '%')end,
     false,nil,50,d,label=='Harm' and 'Harmonics' or label)
   end
   return
  end
  local transformer=d and d.editor=='transformer'
  local edge=transformer and 79 or d and d.name=='Vintage Exciter' and 86 or 90
  local titleWidth=not d and 162 or d.name=='Silky' and 132 or edge-2
  local label=not d and 'Saturation' or transformer and 'Transformer' or d.name
  rect(1,2,162,19,{26,26,28})
  text(label,1+titleWidth/2,11,titleWidth-2,titleWidth<90 and 11 or 12,ink,true)
  if d and fx.tape then
   local enabled=R.TrackFX_GetEnabled(t,fx.tape)
   button('customIntape',label..' In',134,2,27,19,enabled,
    function()E.custom_enable(t,d,not enabled)end,'In')
  else
   text(d and 'Loading' or '—',82,60,158,12)
  end
  if d and fx.tape and (d.editor=='color' or d.name=='Vintage Exciter') then
   local color=d.editor=='color'
   local toggle=color and 3 or 4
   local on=get(d,toggle)>.5
   button('satMode',color and 'Auto Gain' or 'Heavy',edge,2,132-edge,19,on,
    function()set(d,toggle,on and 0 or 1)end,color and 'Auto' or 'Heavy')
   local function control(n,cx,label,fmt)
    local p=d.params[n]
    text(label,cx,33,50,12,ink,true)
    dial('tape',n-1,'',cx,61,17,p.lo,p.hi,p.default,fmt,false,nil,color and 74 or 50,d,label)
   end
   if color then
    control(1,42,'Drive',dbText);control(2,122,'Output',dbText)
   else
    control(1,28,'Input',dbText)
    control(3,82,'Mix',function(v)return ('%.1f'):format(v)end)
    control(2,136,'Output',dbText)
   end
  elseif transformer and fx.tape then
   local drive=get(d,4)>.5
   button('transformerDrive','Z-Drive',edge,2,132-edge,19,drive,function()set(d,4,drive and 0 or 1)end)
   for n,label in ipairs({'Low','High','Harm'})do
    local cx=28+(n-1)*54
    text(label,cx,33,50,12,ink,true)
    dial('tape',n-1,'',cx,61,17,0,100,0,function(v)return number(v)..'%'end,
      false,nil,50,d,n==3 and 'Harmonics' or label)
   end
  elseif d and fx.tape then
   for n,label in ipairs({'High Texture','Low Texture'})do
    dial('tape',n-1,'',n==1 and 42 or 122,52,22,0,100,0,
     function(v)return number(v)..'%' end,false,nil,78,d,label)
   end
  end
 end
 if section and section~='output' then return end
 panel(619,954)
 dial('pan',0,'Pan',34,663,16,-1,1,0,function(v)return math.abs(v)<.005 and 'C' or math.floor(math.abs(v)*100+.5)..(v<0 and ' L' or ' R')end)
 local buttons={
  {'routing','Routing',routing},{'sends','Sends',sendsOpen},{'plugins','Plugins',plugins},
  {'monitor',mon==2 and 'Auto Monitor' or 'Monitor',mon>0},{'polarity','Polarity',value('B_PHASE')~=0},
  {'record','Record',armed},{'solo','Solo',value('I_SOLO')~=0},{'mute','Mute',value('B_MUTE')~=0}}
 for i,b in ipairs(buttons)do
  button(b[1],b[2],6,702+(i-1)*31,56,28,b[3],actions[b[1]],'',actions[b[1]]~=nil)
 end
 if not section then nameplate()end
end
