from pathlib import Path
root=Path(__file__).resolve().parent.parent
scripts=root/'Package/Scripts/Ehrin Stage Mixer'
engine=scripts/'engine.lua'
s=engine.read_text(encoding='utf-8-sig').replace("dofile(dir..'console.lua')(M,R)","dofile(dir..'console.lua')(M,R)\ndofile(dir..'modes.lua')(M,R)")
engine.write_text(s,encoding='utf-8')
p=scripts/'Ehrin Stage Mixer.lua'
s=p.read_text(encoding='utf-8-sig')
s=s.replace('-- @description Ehrin Stage Mixer','-- @description Console').replace('-- @version 5.8','-- @version 6.0')
# Preserve legacy paths/extstate/action IDs for existing shortcuts and projects.
s=s.replace("'Ehrin Stage Mixer'","'Console'").replace("'Stage Mixer Adjustment'","'Console Adjustment'")
s=s.replace('local bulkJob=nil','local bulkJob=nil\nlocal modeJob=nil')
s=s.replace("key:match('^comp%d+$'))", "key:match('^comp%d+$') or key:match('^n80_%d+$'))")
s=s.replace("or key=='compIn'\n", "or key=='compIn' or key:match('^n80toggle_%d+$')\n")
marker='local function context_menu()'
code='''local function cancel_mode()
 if not modeJob then return end
 local job=modeJob;modeJob=nil
 R.Undo_BeginBlock2(job.project)
 local ok,err=xpcall(function()E.mode_rollback(job)end,debug.traceback)
 R.Undo_EndBlock2(job.project,'Roll Back Console Mode Switch',-1)
 routeNotice=ok and 'Mode Switch Cancelled — Previous Processing Restored' or 'Mode Rollback Failed'
 routeNoticeUntil=R.time_precise()+5
 if not ok then R.MB(err,'Console Mode',0)end
end
local function start_mode(target)
 if modeJob or bulkJob then return end
 if R.GetPlayStateEx(project)&5~=0 then R.MB('Stop playback before switching Console modes.','Console Mode',0);return end
 finish_drag();popup=nil;editor=nil
 modeJob=E.mode_begin(target,project)
end
local function process_mode()
 if not modeJob then return end
 if modeJob.project~=project then cancel_mode();return end
 if R.GetPlayStateEx(project)&5~=0 then return end
 local job=modeJob
 R.Undo_BeginBlock2(job.project)
 local ok,done=xpcall(function()
  local finished=E.mode_step(job)
  if finished then E.mode_finish(job)end
  return finished
 end,debug.traceback)
 R.Undo_EndBlock2(job.project,'Switch Console Mode ('..math.min(job.index-1,#job.tracks)..'/'..#job.tracks..')',-1)
 if not ok then cancel_mode();R.MB(done,'Console Mode',0)
 elseif done then
  modeJob=nil;scrollX=0;previousSelection={}
  routeNotice=job.target=='80' and '80 Mode — EQ / Compressor / Color DSP Pending' or '4000 Mode'
  routeNoticeUntil=R.time_precise()+6
 end
end
'''
s=s.replace(marker,code+marker)
s=s.replace("..'|Zoom In|Zoom Out|Reset Zoom|Open Track Routing|Convert Sub-Master Tracks|Set Recommended Processing Quality')", "..'|Zoom In|Zoom Out|Reset Zoom|Open Track Routing|Convert Sub-Master Tracks|Set Recommended Processing Quality|>Mode|'..(E.mode(project)=='80' and '!' or '')..'80|'..(E.mode(project)=='4000' and '!' or '')..'<4000')")
s=s.replace("elseif choice==7 then local n=E.upgrade_quality(true);routeNotice=n..' Effects Updated';routeNoticeUntil=R.time_precise()+3 end", "elseif choice==7 then local n=E.upgrade_quality(true);routeNotice=n..' Effects Updated';routeNoticeUntil=R.time_precise()+3\n elseif choice==8 then start_mode('80')\n elseif choice==9 then start_mode('4000') end")
s=s.replace('local function draw_bulk_progress()\n', '''local function draw_bulk_progress()
 if modeJob then
  local w=math.min(520*dpi,gfx.w-24);local x=(gfx.w-w)/2;local y=(gfx.h-90*dpi)/2
  hits={};hover=nil
  hit({key='modeBlock',kind='button',navigation=true,click=function()end},0,0,gfx.w,gfx.h)
  rect(x,y,w,90*dpi,{26,32,36})
  text(R.GetPlayStateEx(project)&5~=0 and 'Paused — Stop Playback To Continue' or string.format('Switching To %s: %d / %d',modeJob.target,modeJob.index-1,#modeJob.tracks),x+10*dpi,y+12*dpi,w-20*dpi,16*dpi)
  button('Cancel',x+w/2-45*dpi,y+48*dpi,90*dpi,26*dpi,false,cancel_mode,'cancelMode',false,true)
  return
 end
''')
s=s.replace("elseif not popup then context_menu() end", "elseif not popup and not modeJob and not bulkJob and (not hover or hover.kind=='windowHeader') then context_menu() end")
s=s.replace("if R.GetExtState(section,'close')=='1' then gfx.quit();return end", "if R.GetExtState(section,'close')=='1' then cancel_mode();gfx.quit();return end")
s=s.replace('if current~=project then cancel_bulk();', 'if current~=project then cancel_mode();cancel_bulk();')
s=s.replace(' if bulkJob then\n  -- Keep the last channel image', ' if bulkJob or modeJob then\n  -- Keep the last channel image')
s=s.replace('if key<0 or close then cancel_bulk();gfx.quit();return end','if key<0 or close then cancel_mode();cancel_bulk();gfx.quit();return end')
s=s.replace('if key==27 then cancel_bulk() elseif key==32', 'if key==27 then if modeJob then cancel_mode()else cancel_bulk()end elseif key==32')
s=s.replace('  process_bulk()\n', '  if modeJob then process_mode()else process_bulk()end\n')
s=s.replace('if not ok then cancel_bulk();R.MB', 'if not ok then cancel_mode();cancel_bulk();R.MB')
s=s.replace("R.atexit(function()\n cancel_bulk()", "R.atexit(function()\n cancel_mode();cancel_bulk()")
# A renderer module shares interaction semantics with 4000, not bitmap assets.
insert='''local render80=dofile(dir..'ui80.lua')({R=R,E=E,text=text,gradient=gradient,hit=hit,meter=draw_meter,analog=analog_loudness,draw_name=draw_name,
 sends=function(t)popup={track=t,guid=R.GetTrackGUID(t),page=0,x=gfx.mouse_x,y=gfx.mouse_y}end})
'''
s=s.replace('local function frame()\n',insert+'local function frame()\n')
s=s.replace('headerH=mixerWindow and 27*dpi or 0', "headerH=E.mode(project)=='80' and 0 or (mixerWindow and 27*dpi or 0)")
s=s.replace(' local cw=170*zoom-2 -- Trim one additional display pixel from each side.\n viewW=math.max(0,gfx.w-cw-2*zoom)\n contentW=#tracks*cw', ''' local is80=E.mode(project)=='80'
 if is80 then zoom=math.min(zoomFactor*dpi,(gfx.h-20)/916)end
 local cw=is80 and 140*zoom or 170*zoom-2
 local masterW=is80 and 190*zoom or cw
 local widths,positions={},{};contentW=0
 for i,t in ipairs(tracks)do positions[i]=contentW;widths[i]=is80 and E.is_sub(t) and 190*zoom or cw;contentW=contentW+widths[i]end
 viewW=math.max(0,gfx.w-masterW-2*zoom)''')
s=s.replace('local xx=(follow-1)*cw\n  if xx<scrollX then scrollX=xx elseif xx+cw>scrollX+viewW then scrollX=xx+cw-viewW end', 'local xx=positions[follow];local ww=widths[follow]\n  if xx<scrollX then scrollX=xx elseif xx+ww>scrollX+viewW then scrollX=xx+ww-viewW end')
old='for i,t in ipairs(tracks) do local x=2*zoom+(i-1)*cw-scrollX;if x+cw>=0 and x<viewW then contentH=draw_strip(t,x,cw,false) end end'
new='''for i,t in ipairs(tracks)do
  local x=2*zoom+positions[i]-scrollX;local ww=widths[i]
  if x+ww>=0 and x<viewW then
   if is80 then
    controlTrack=t;channels[#channels+1]={track=t,x=x,w=math.min(ww,hitLimit-x)}
    contentH=render80(t,x,0,ww-2*zoom,zoom,false)
   else contentH=draw_strip(t,x,ww,false)end
  end
 end'''
assert old in s;s=s.replace(old,new)
s=s.replace('contentH=draw_strip(master,mx,cw,true)', '''if is80 then
  controlTrack=master;channels[#channels+1]={track=master,x=mx,w=masterW-2*zoom}
  contentH=render80(master,mx,0,masterW-2*zoom,zoom,true)
 else contentH=draw_strip(master,mx,cw,true)end''')
s=s.replace(' draw_header()\n', ' if not is80 then draw_header()end\n')
p.write_text(s,encoding='utf-8')
# Stable parameters for the future DSP: no pretend processing or test tone.
sliders='''slider1:0<-20,20,.1>Input Gain (Pending)
slider2:0<-20,20,.1>Output Trim (Pending)
slider3:0<-16,16,.1>High Gain (Pending)
slider4:3<0,5,1{360 Hz,700 Hz,1.6 kHz,3.2 kHz,4.8 kHz,7.2 kHz}>Mid Frequency (Pending)
slider5:0<-18,18,.1>Mid Gain (Pending)
slider6:2<0,3,1{35 Hz,60 Hz,110 Hz,220 Hz}>Low Frequency (Pending)
slider7:0<-16,16,.1>Low Gain (Pending)
slider8:0<0,4,1{Off,50 Hz,80 Hz,160 Hz,300 Hz}>High Pass (Pending)
slider9:1<0,1,1{Out,In}>EQ In (Pending)
slider10:1<0,1,1{Out,In}>Color In (Pending)
slider11:0<-20,10,.1>Threshold (Pending)
slider12:0<0,20,.1>Make-Up (Pending)
slider13:1<0,4,1{1.5:1,2:1,3:1,4:1,6:1}>Ratio (Pending)
slider14:1<0,3,1{400 ms,800 ms,1.5 s,Auto}>Recovery (Pending)
slider15:1<0,1,1{Out,In}>Comp In (Pending)
slider16:0<0,60,.1>-Gain Reduction (Pending)
'''
for suffix,title in [('channel','EQ'),('sub','Sub-Master')]:
 body='desc:Console 80 '+title+' (DSP Pending)\n// Intentional transparent control placeholder. No EQ, saturation or compression.\n'+sliders
 body+='in_pin:Left\nin_pin:Right\nout_pin:Left\nout_pin:Right\n@init\npdc_delay=0;\n@block\nslider16=0;\n@sample\n// Pass every audio channel through unchanged.\n'
 (root/'Package/Effects/Ehrin'/('console80_'+suffix+'.jsfx')).write_text(body,encoding='utf-8')
print('Console UI, mode workflow and transparent 80 control placeholders written.')
