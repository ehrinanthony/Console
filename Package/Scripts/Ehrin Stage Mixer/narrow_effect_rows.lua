-- One-based parameter numbers match effect_models and custom_catalog.
-- Build the visible rows only on a panel cache miss.
local notes={'1/16','1/8','1/8 D','1/4','1/4 D','1/2','1/2 D','1/1'}
local function num(v)return ('%.3f'):format(v):gsub('0+$',''):gsub('%.$','')end
local function format(d,n,k,u,v,get)
 local p=d.params[n]
 local name=d.name
 if d.timings and (n==4 or n==5) then
  v=d.timings[n-3][math.floor(get(6)+.5)+1][math.floor(v+.5)+1]
 elseif name=='Abbey' and n==6 then return ({'100 ms','250 ms','500 ms','1 s','2 s','5 s'})[math.floor(v+.5)]
 elseif name=='1973' and k=='Thresh' and v>=20 then return 'Off'
 elseif name=='CL 1B' and n==1 and v<=-60 then return 'Off'
 elseif name=='SMC 2BM' and n==1 and get(3)>.5 then v=v*4
 elseif name=='DrumVerb' and n==1 and v<=-79.99 then return 'Off'
 elseif name=='4000' and n==2 and v>=20.1 then return 'Limit'
 elseif name=='160' and n==2 and v>=119.995 then return '∞:1'
 else
  local opt=p.options[math.floor((v-p.lo)/p.step+.5)+1]
  if opt then
   if not tonumber(opt) then
    local ms=opt:match('^([%d.]+e[+%-]%d+) ms$')
    if ms then return num(tonumber(ms)/1000)..' s' end
    return opt
   end
   v=tonumber(opt)
  end
 end
 if u=='pan' then return v==0 and 'C' or num(math.abs(v))..(v<0 and 'L' or 'R')end
 if u=='Hz' and v>=1000 then return num(v/1000)..'k'end
 if u=='ms' and v>=1000 then return num(v/1000)..' s'end
 return num(v)..((u=='' or u=='%' or u==':1') and '' or ' ')..u
end
return function(d,page,get,set,selectPage,split)
 local name=d.name
 local rows={}
 local function add(r)rows[#rows+1]=r end
 local function dial(n,label,unit,fixed)
  local p=assert(d.params[n],name..' '..n)
  local v=get(n)
  if fixed and name=='CL 1B' then v=n==4 and 1 or 50 end
  local function show(a)return format(d,n,label,unit or '',a,get)end
  add{n=n,label=label,value=v,shown=show(v),fixed=fixed,show=show,unit=unit}
 end
 local function gain(n,k)dial(n,k or 'Gain','dB')end
 local function th(n,u)dial(n,'Thresh',u or 'dB')end
 local function atk(n,f)dial(n,'Attack','ms',f)end
 local function rel(n,f)dial(n,'Release','ms',f)end
 local function ratio(n)dial(n,'Ratio',':1')end
 local function io()gain(1,'Input');gain(2,'Output')end
 local function title(text)add{title=text}end
 local function key(label,on,click,extra)
  local b=extra or {};b.label=label;b.on=on;b.click=click;return b
 end
 local function buttons(...)add{buttons={...}}end
 local function toggle(n,label,invert)
  local v=get(n)>.5
  return key(label,v~=(invert or false),function()set(n,v and 0 or 1)end,{n=n})
 end
 local function option(n,v,label)
  return key(label,math.abs(get(n)-v)<.0001,function()set(n,v)end,{n=n})
 end
 local function cycle(n,caption,options)
  local p=d.params[n]
  local v=math.floor(get(n)+.5)
  local text=(options or p.options)[v-p.lo+1] or tostring(v)
  if caption=='Ratio' and tonumber(text) then text=text..':1'end
  if text=='Compress' then text='Comp' end
  return key(text,false,function()set(n,v>=p.hi and p.lo or v+1)end,{n=n,help=caption..' · '..text})
 end
 local function selector(n,caption,options)title(caption);buttons(cycle(n,caption,options))end
 local function tab(i,label)
  return key(label,page==i,function()selectPage(i)end,{nav=name~='5-Band Comp' or i==6})
 end
 local function pages(labels)
  buttons(key(labels[page],true,function()selectPage(page%#labels+1)end,{nav=true,help=table.concat(labels,' / ')}))
 end
 if d.space then
  dial(1,'Decay','s');dial(2,'Pre-Delay','ms');dial(3,'Size','%');dial(4,'Diffusion','%');dial(5,'Damping','%');dial(6,'Width','%')
 elseif name=='DrumVerb' or name=='Dark Reverb' then
  local i=1
  if name=='DrumVerb' then th(1);i=2 end
  dial(i,'Decay','s');dial(i+1,'Pre-Delay','ms');dial(i+2,'Damping','Hz');dial(i+3,'Diffusion','%')
 elseif name=='Roominator' then
  dial(1,'Mic Dist','ft');dial(2,'Size','ft');dial(3,'Tone','%');dial(4,'Level','%');buttons(toggle(5,'Self Destruct'))
 elseif name=='Slapback Delay' then dial(1,'Delay','ms');gain(2,'Feedback')
 elseif name=='Delay' or name=='Duck Delay' then
  local duck=name=='Duck Delay'
  if duck then
   buttons(toggle(1,'Sync'))
   if get(1)<.5 then dial(2,'Tempo','BPM')end
  else
   local label=num(get(7))
   for i,v in ipairs(d.notes)do if math.abs(get(7)-v/16)<.0001 then label=notes[i]end end
   title(label)
  end
  local function note(i)return option(duck and 3 or 7,duck and i-1 or d.notes[i]/16,notes[i])end
  for i=1,5,2 do buttons(note(i),note(i+1))end
  if duck then
   buttons(note(7));dial(4,'Feedback','%');dial(5,'Damping','Hz');th(6);dial(7,'Hold','ms');rel(8)
  else buttons(note(7),note(8));gain(2,'Feedback')end
 elseif name=='Chorus' then
  dial(3,'Rate','Hz');dial(1,'Length','ms');dial(2,'Voices');dial(4,'Pitch')
 elseif name=='Dimension' then
  local first=get(4)
  local one=first==1 or first==0 and get(1)+get(2)+get(3)==0
  buttons(key('Off',false,function()set(4,2);for i=1,3 do set(i,0)end end,{red=true}))
  for i=1,4 do
   local on=i==1 and one or i>1 and get(i-1)>.5
   buttons(key(tostring(i),false,function()
    if i==1 then set(4,one and 2 or 1)
    else
     if first==0 then set(4,one and 1 or 2)end
     set(i-1,on and 0 or 1)
    end
   end,{accent=on}))
  end
 elseif d.modulation then
  local labels=({ensemble={'Rate','Depth'},rotary={'Drive','Balance','Distance','Width'},mistress={'Rate','Range','Color'},
   grey_flange={'Manual','Width','Speed','Regen'},script_phase={'Speed'},univibe={'Speed','Intensity'}})[d.modulation]
  for i,label in ipairs(labels)do dial(i,label)end
  if d.modulation=='rotary' then for i,s in ipairs({'Slow','Stop','Fast'})do buttons(option(5,i-1,s))end
  elseif d.modulation=='mistress' then buttons(toggle(4,'Filter Matrix'))end
 elseif name=='ADT' then
  dial(1,'Rate','Hz');buttons(tab(1,'1'),tab(2,'2'),tab(3,'3'),tab(4,'4'))
  for i,b in ipairs(rows[#rows].buttons)do b.accent=get(i*5+1)>.5 end
  local n=2+5*(page-1)
  dial(n,'V Pan','pan');dial(n+1,'Delay','ms');dial(n+2,'Motion','ms');dial(n+3,'Level','%');buttons(toggle(n+4,'V'..page..' In'))
 elseif name=='Exciter' then
  buttons(toggle(5,'Bottom'));dial(1,'Drive','%');dial(2,'Tune','Hz')
  buttons(toggle(6,'Exciter'));dial(3,'Tune','Hz');dial(4,'Harm','%')
 elseif d.splitter then
  dial(1,'Lo / Mid','Hz');dial(2,'Mid / Hi','Hz')
  for i,label in ipairs({'Low','Mid','High'})do
   local route,pre,nextSend=split(i)
   title(label);buttons(route)
   if nextSend then buttons(pre,nextSend)elseif pre then buttons(pre)else title('')end
  end
 elseif name=='1176' or name=='176' then
  io()
  if name=='1176' then dial(3,'Attack');dial(4,'Release');selector(5,'Ratio')
  else atk(4);rel(5);selector(3,'Ratio')end
 elseif name=='9146' then io();ratio(3);atk(4);rel(5)
 elseif name=='160' then
  dial(1,'Thresh','mV');ratio(2);gain(3,'Output');buttons(cycle(4,'Meter'))
 elseif name=='130' then
  io();th(4);atk(5);rel(6,get(7)>.5);buttons(cycle(3,'Ratio'),toggle(7,'Auto'))
 elseif name=='2254' then gain(1,'Input');th(4,'dBu');gain(2,'Output');selector(3,'Ratio');selector(5,'Recovery')
 elseif name=='2500' then
  pages({'Comp','Shape'})
  if page==1 then gain(1,'Input');th(4,'dBu');gain(2,'Output');selector(3,'Ratio')
  else atk(5);rel(6);dial(7,'Variable','ms',get(6)~=6);buttons(cycle(8,'Path',{'New','Old'}));buttons(cycle(9,'Knee'));buttons(cycle(10,'Weight'))end
 elseif name=='33609 / C' then
  pages({'Comp','Limit'})
  if page==1 then th(1,'dBu');gain(3,'Makeup');dial(4,'Recovery');buttons(cycle(2,'Ratio'));buttons(cycle(5,'Attack'))
  else dial(6,'Limit','dBu');dial(7,'Recovery');buttons(cycle(8,'Attack'))end
  buttons(toggle(9,'C'),toggle(10,'L'))
 elseif name=='4000' then
  pages({'Comp','Gate'})
  if page==1 then th(3);ratio(2);dial(4,'Release','s');buttons(toggle(5,'Fast'))
  else th(6);gain(7,'Range');dial(8,'Release','s');buttons(toggle(10,'Fast'));buttons(cycle(9,'Mode'))end
 elseif name=='670' then
  selector(4,'Matrix',{'L/R','M/S'});gain(1,'Input');dial(2,'Thresh');title('Time')
  local lo=d.params[3].lo
  for i=1,4,3 do buttons(option(3,lo+i-1,tostring(i)),option(3,lo+i,tostring(i+1)),option(3,lo+i+1,tostring(i+2)))end
 elseif name=='737' then
  for i,k in ipairs({'Thresh','Ratio','Attack','Release'})do dial(7+i,k)end
  buttons(toggle(13,'Link'),toggle(15,'Fast'))
 elseif name=='Abbey' then dial(5,'Hold','%');dial(6,'Recovery');selector(4,'Mode')
 elseif name=='Alpha' then
  pages({'Comp','Timing','Tone'})
  if page==1 then th(1,'dBu');ratio(2);gain(3);dial(15,'Mix','%');buttons(toggle(8,'M/S'));buttons(toggle(10,'Feed Fwd'))
  elseif page==2 then atk(4);rel(5);dial(13,'SC Freq','Hz');buttons(toggle(6,'Auto Atk'));buttons(toggle(7,'Auto Rel'));buttons(cycle(14,'Sidechain'))
  else gain(11,'Niveau');dial(12,'Pivot','Hz');dial(16,'Soft Clip','dBu');buttons(toggle(17,'EQ In'));buttons(toggle(18,'Clip'));buttons(toggle(9,'Warm'))end
 elseif name=='CL 1B' then
  gain(1);ratio(2);th(3,'dBu');atk(4,get(6)==0);rel(5,get(6)==0);buttons(cycle(6,'Timing'));buttons(cycle(7,'Meter'))
 elseif name=='G-Bus' then th(17);gain(18,'Make-Up');selector(21,'Ratio');selector(19,'Attack');selector(20,'Release')
 elseif name=='LA-2A' then dial(1,'Gain');dial(2,'Peak Red.');selector(3,'Mode')
 elseif name=='Shadow' then
  pages({'Optical','Discrete'})
  if page==1 then th(1,'dBu');gain(2)else th(3,'dBu');ratio(4);gain(5);atk(6);rel(7)end
  buttons(cycle(11,'Transformer'));buttons(toggle(10,'SC 90'));buttons(toggle(8,'O'),toggle(9,'D'))
 elseif name=='Stressor' then
  gain(1,'Input');gain(4,'Output');atk(2);rel(3);buttons(cycle(5,'Ratio'));buttons(toggle(6,'DHP'),toggle(12,'6k'));buttons(toggle(13,'Audio HP'))
  local function dist(i)
   local on=get(7)==i or get(7)==3
   return key('D'..(i+1),on,function()set(7,on and 0 or i)end)
  end
  buttons(dist(1),dist(2))
 elseif name=='TG12413' then
  io();dial(3,'SC HPF');atk(4);rel(5);buttons(cycle(6,'Mode'));buttons(cycle(7,'Sensitivity'),toggle(8,'THD'))
 elseif name=='Vari-Mu' then gain(1,'Input');th(2);gain(3,'Output');atk(4);dial(5,'Recovery');buttons(cycle(6,'Mode'));buttons(toggle(7,'SC 70'))
 elseif name=='1973' or name=='SMC 2BM' then
  buttons(tab(1,'Low'),tab(2,'Mid'));buttons(tab(3,'High'),tab(4,'Main'))
  if page==4 then
   dial(1,'Lo Split','Hz');dial(2,'Hi Split','Hz');gain(4,'Output')
   if name=='1973' then dial(5,'Mix','%');buttons(toggle(3,'Big'),toggle(6,'Air'))
   else gain(5,'Balance');buttons(toggle(3,'×4'))end
  elseif name=='1973' then
   local n=7+5*(page-1);th(n);gain(n+1);atk(n+2);rel(n+3);buttons(cycle(n+4,'Status'))
  else
   local n=6+7*(page-1);th(n);ratio(n+1);gain(n+2);atk(n+3);rel(n+4);buttons(toggle(n+6,'Solo'),toggle(n+5,'In'))
  end
 elseif name=='5-Band Comp' then
  buttons(tab(1,'1'),tab(2,'2'),tab(3,'3'));buttons(tab(4,'4'),tab(5,'5'),tab(6,'X'))
  if page==6 then for i=1,4 do dial(i,'Split '..i,'Hz')end
  else
   local n=5+7*(page-1);th(n);ratio(n+1);gain(n+4);atk(n+2);rel(n+3);buttons(toggle(n+6,'Solo'),toggle(n+5,'In',true))
  end
 elseif name=='Compactor' then gain(1,'Low');gain(2,'High');dial(3,'Limit','dBFS')
 elseif name=='De-Esser' then dial(1,'Freq','Hz');th(2);gain(3,'Range');buttons(toggle(4,'Solo Removal'))
 elseif name=='Transient Shaper' then dial(1,'Punch','%');dial(2,'Sustain','%')
 elseif name=='True Peak Limit' then
  buttons(key('Reset',false,function()set(4,1-get(4))end));th(1);dial(2,'Ceiling','dBTP');dial(3,'Target','LUFS')
 end
 return rows
end

