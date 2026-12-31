from pathlib import Path
import runpy

lua = runpy.run_path(str(Path(__file__).with_name('channel_modes_check.py')))['lua']
lua.execute('''
function R.EnumProjects()return 0 end
function R.TrackFX_Delete(t,i)table.remove(t.fx,i+1);return true end
local function switch(m)
 local j=M.mode_begin(m,0)
 while not M.mode_step(j)do end
 M.mode_finish(j)
end
local manual=R.TrackFX_AddByName(channel,'JS: Ehrin/custom_eq_550.jsfx',false,-1)
for _,m in ipairs(M.track_views)do
 switch(m)
 for _,t in ipairs(tracks)do
  assert(M.view(0,t)==m and M.stages_ready(t,m))
  for i=0,#t.fx-1 do
   if M.fx_family(t,i)~=m and M.fx_family(t,i) then assert(not R.TrackFX_GetEnabled(t,i))end
  end
 end
 assert(#master.fx==0 and channel.fx[manual+1].enabled)
end
switch('API')
local eq=M.classic_find(channel,'2448-EQ')
R.TrackFX_SetEnabled(channel,eq,false)
local guid=R.TrackFX_GetFXGUID(channel,eq)
switch('Drums');switch('API')
assert(not R.TrackFX_GetEnabled(channel,eq) and R.TrackFX_GetFXGUID(channel,eq)==guid)
local plan=M.cleanup_plan(0);assert(plan.count>0);M.cleanup(plan)
assert(M.cleanup_plan(0).count==0 and channel.fx[manual+1].enabled)
assert(#channel.fx==3 and #bus.fx==3)
switch('Drums')
local a=M.drum_id('Ehrin/custom_comp_1176.jsfx')
local b=M.drum_id('Ehrin/custom_comp_737.jsfx')
M.custom_select(channel,'comp',a)
M.custom_select(channel,'comp',b)
local plan=M.cleanup_plan(0)
M.custom_select(channel,'comp',a)
assert(not pcall(M.cleanup,plan),'Selection changed after confirmation')
M.custom_select(channel,'comp',b)
local index=M.drum_fx(channel).comp
local id=R.TrackFX_GetFXGUID(channel,index)
R.TrackFX_SetEnabled(channel,index,false)
M.cleanup(M.cleanup_plan(0))
local f=M.drum_fx(channel)
assert(f.comp and not f.all[a.id] and not R.TrackFX_GetEnabled(channel,f.comp))
assert(R.TrackFX_GetFXGUID(channel,f.comp)==id and M.cleanup_plan(0).count==0)
assert(M.drum_fx(bus).busEQ and #channel.fx==2)
''')
print('PASS: All modes on tracks and buses, bypass recall, manual inserts and cleanup')
