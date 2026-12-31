-- Effect-only catalog. Track tags distinguish the two independent Stillwell returns.
return function(base,compressors)
 local function param(lo,hi,step,default)
  return {lo=lo,hi=hi,step=step,default=default,options={}}
 end
 local list={}
 local function add(id,name,path,params,init,src)
  local d={id='effect_'..id,name=name,path=path,slot='effect',bank='effect',
   params=params,initial=init or {}}
  if src then d.slot=src.slot;d.meter=src.meter end
  list[#list+1]=d
  return d
 end
 -- ReaSamplOmatic exposes MIDI notes as normalized parameters 3 and 4.
 local click=add('Click','Custom Click','reasamplomatic',{
  [4]=param(0,127,1,12),[5]=param(0,127,1,19)},
  {1,.5,1.2739430133024143e-7,12/127,19/127,.5})
 click.sampler=true
 add('Splitter','3-Band Splitter','loser/3BandSplitter',{
  param(0,22000,1,200),param(0,22000,1,2000)}).splitter=true
 local function space(id,mode,decay,pre,size,diff,damping)
  local d=add(id,id..' Reverb','Ehrin/return_space.jsfx',{
   param(.15,mode==0 and 6 or 1,.01,decay),param(0,200,1,pre),param(0,100,1,size),
   param(0,100,1,diff),param(0,100,1,damping),param(0,150,1,100)},
   {decay,pre,size,diff,damping,100,mode})
  d.space=mode;d.menuGroup='Reverb'
 end
 space('Plate',0,2,0,100,20,74)
 space('Room',1,1,0,100,50,50)
 space('Hall',2,1,42,100,50,60)
 add('Roominator','Roominator','Ehrin/Roominator.jsfx',{
  param(5,20,.01,5.66),param(20,50,.1,30),param(0,100,1,50),param(0,100,1,100),param(0,1,1,1)},
  {5.66,30,50,100,1}).menuGroup='Reverb'
 local delay='sstillwell/delay_tempo'
 local function feedback(db)return param(-120,0,1,db)end
 add('Slap','Slapback Delay',delay,{param(1,500,1,110),feedback(-120)},
     {110,-120,0,0,-120,0,.25}).menuGroup='Delay'
 local sync=add('Delay','Delay',delay,{[2]=feedback(-12),[7]=param(1/16,1,1/16,.25)},
     {0,-12,0,0,-120,0,.25})
 sync.menuGroup='Delay'
 sync.notes={1,2,3,4,6,8,12,16}
 add('Chorus','Chorus','guitar/chorus',{
  param(1,250,.1,15),param(1,8,1,3),param(.1,16,.01,.5),param(0,1,.01,.7)},
  {15,3,.5,.7,0,-100}).menuGroup='Modulation'
 add('Dimension','Dimension','Ehrin/return_dimension.jsfx',{
  param(0,1,1,0),param(0,1,1,0),param(0,1,1,0),param(0,2,1,0)},{0,0,0,1}).menuGroup='Modulation'
 local function modulation(id,name,defaults,selector)
  local params={}
  for n,v in ipairs(defaults)do params[n]=param(0,10,.01,v)end
  if selector then params[#defaults]=param(0,selector,1,defaults[#defaults])end
  local d=add(id,name,'Ehrin/return_'..id..'.jsfx',params,defaults)
  d.menuGroup='Modulation'
  d.modulation=id
 end
 modulation('ensemble','Ensemble',{5,5})
 modulation('rotary','Rotary Speaker',{2,5,5,7,0},2)
 modulation('mistress','Mistress',{5,5,5,0},1)
 modulation('grey_flange','Grey Flange',{5,5,5,5})
 modulation('script_phase','Script Phase',{5})
 modulation('univibe','UniVibe',{5,5})
 -- Dedicated stereo wet returns. Keep slider numbers stable for automation.
 local function wet(id,name,group,spec,units)
  local d=add(id,name,'Ehrin/return_'..id..'.jsfx',spec)
  d.menuGroup=group;d.units=units
 end
 local function decay(v)return param(.15,4,.01,v)end
 local function predelay(v)return param(0,80,.1,v)end
 local function damping()return param(1500,12000,1,6000)end
 local function diffusion()return param(0,100,1,75)end
 wet('drumverb','DrumVerb','Reverb',{param(-80,0,.1,-30),decay(.85),predelay(18),damping(),diffusion()},
  {'dB','s','ms','Hz','%'})
 wet('dark_reverb','Dark Reverb','Reverb',{decay(.8),predelay(12),damping(),diffusion()},{'s','ms','Hz','%'})
 wet('duck_delay','Duck Delay','Delay',{param(0,1,1,1),param(30,300,.1,120),param(0,6,1,3),
  param(0,85,.1,30),param(1500,16000,1,6500),param(-70,-10,.1,-42),param(0,500,1,80),param(10,1000,1,180)},
  {'','BPM','','%','Hz','dB','ms','ms'})
 local adt,units={param(.05,2,.01,.3)},{'rate'}
 for i,pan in ipairs({-80,-30,30,80})do
  for j,v in ipairs({param(-100,100,1,pan),param(12,70,.1,9+9*i),param(0,5,.01,1.5),param(0,100,1,100),param(0,1,1,1)})do
   adt[#adt+1]=v;units[#units+1]=({'pan','ms','ms','%',''})[j]
  end
 end
 wet('adt','ADT','Modulation',adt,units)
 local exc=base.eq.Exciter
 local e=exc.params
 add('Exciter','Exciter','Ehrin/return_exciter.jsfx',{e[1],e[2],e[4],e[5],e[7],e[8]},nil,exc)
 -- Inherit all model-specific controls, but give returns their own recall keys.
 local function compressor(src)
  local id=src.name=='1176' and 'effect_1176' or 'effect_'..src.id
  list[#list+1]=setmetatable({id=id,bank='effect',menuGroup='Compressor',path='Ehrin/'..src.id..'.jsfx'},{__index=src})
 end
 for _,src in ipairs(compressors)do compressor(src)end
 return list
end
