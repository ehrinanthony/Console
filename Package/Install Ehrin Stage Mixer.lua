-- Run this file from REAPER's Action List > ReaScript > Load, then Run.
-- Matching payload version 6.48, December 17, 2026. Console.
local R=reaper
local source=debug.getinfo(1,'S').source:sub(2):match('^(.*[/\\])')
local resource=R.GetResourcePath()..'/'
local files={
 'ColorThemes/Ehrin Stage Mixer.ReaperThemeZip',
 'Effects/Ehrin Classics/176-Bus.jsfx',
 'Effects/Ehrin Classics/2254-Bus.jsfx',
 'Effects/Ehrin Classics/2448-EQ.jsfx',
 'Effects/Ehrin Classics/2448-Filters.jsfx',
 'Effects/Ehrin Classics/2448-Gain.jsfx',
 'Effects/Ehrin Classics/2448-Input.jsfx',
 'Effects/Ehrin Classics/2500-Bus.jsfx',
 'Effects/Ehrin Classics/4000-Jensen-Input.jsfx',
 'Effects/Ehrin Classics/610-Input.jsfx',
 'Effects/Ehrin Classics/610A-EQ.jsfx',
 'Effects/Ehrin Classics/80-Filters.jsfx',
 'Effects/Ehrin Classics/80-Gain.jsfx',
 'Effects/Ehrin Classics/8024-EQ.jsfx',
 'Effects/Ehrin Classics/8024-Input.jsfx',
 'Effects/Ehrin Classics/A-Range-EQ.jsfx',
 'Effects/Ehrin Classics/A-Range-Filters.jsfx',
 'Effects/Ehrin Classics/A-Range-Gain.jsfx',
 'Effects/Ehrin Classics/A-Range-Input.jsfx',
 'Effects/Ehrin Classics/CB9146-Bus.jsfx',
 'Effects/Ehrin Classics/ISA-Filters.jsfx',
 'Effects/Ehrin Classics/ISA-Gain.jsfx',
 'Effects/Ehrin Classics/ISA-Input.jsfx',
 'Effects/Ehrin Classics/ISA110-EQ.jsfx',
 'Effects/Ehrin Classics/ISA130-Bus.jsfx',
 'Effects/Ehrin/channel_dynamics.jsfx',
 'Effects/Ehrin/console80_channel.jsfx',
 'Effects/Ehrin/console80_sub.jsfx',
 'Effects/Ehrin/console_detector_table.txt',
 'Effects/Ehrin/console_eq.jsfx',
 'Effects/Ehrin/console_filters.jsfx',
 'Effects/Ehrin/sub_master.jsfx',
 'Scripts/Ehrin Stage Mixer/Convert Sub-Master Tracks.lua',
 'Scripts/Ehrin Stage Mixer/Ehrin Stage Mixer.lua',
 'Scripts/Ehrin Stage Mixer/Processing Notes.md',
 'Scripts/Ehrin Stage Mixer/Read Me.txt',
 'Scripts/Ehrin Stage Mixer/classic/2448-hardware.png',
 'Scripts/Ehrin Stage Mixer/classic/2448-rotor-black.png',
 'Scripts/Ehrin Stage Mixer/classic/2448-rotor-blue.png',
 'Scripts/Ehrin Stage Mixer/classic/2448-rotor-inner.png',
 'Scripts/Ehrin Stage Mixer/classic/2448-rotor-outer.png',
 'Scripts/Ehrin Stage Mixer/classic/2448-rotor-red.png',
 'Scripts/Ehrin Stage Mixer/classic/2448-rotor-silver.png',
 'Scripts/Ehrin Stage Mixer/classic/2448-rotor-teal.png',
 'Scripts/Ehrin Stage Mixer/classic/610-bus-hd1.png',
 'Scripts/Ehrin Stage Mixer/classic/610-bus-hd2.png',
 'Scripts/Ehrin Stage Mixer/classic/610-finish.png',
 'Scripts/Ehrin Stage Mixer/classic/610-input-hd1.png',
 'Scripts/Ehrin Stage Mixer/classic/610-input-hd2.png',
 'Scripts/Ehrin Stage Mixer/classic/610-input-hd3.png',
 'Scripts/Ehrin Stage Mixer/classic/A-Range-bus-hd1.png',
 'Scripts/Ehrin Stage Mixer/classic/A-Range-bus-hd2.png',
 'Scripts/Ehrin Stage Mixer/classic/A-Range-bus-hd3.png',
 'Scripts/Ehrin Stage Mixer/classic/A-Range-bus-hd4.png',
 'Scripts/Ehrin Stage Mixer/classic/A-Range-input-hd1.png',
 'Scripts/Ehrin Stage Mixer/classic/A-Range-input-hd2.png',
 'Scripts/Ehrin Stage Mixer/classic/A-Range-input-hd3.png',
 'Scripts/Ehrin Stage Mixer/classic/A-Range-meters.png',
 'Scripts/Ehrin Stage Mixer/classic/API-bus-B-hd1.png',
 'Scripts/Ehrin Stage Mixer/classic/API-bus-B-hd2.png',
 'Scripts/Ehrin Stage Mixer/classic/API-bus-B-hd3.png',
 'Scripts/Ehrin Stage Mixer/classic/API-bus-B-hd4.png',
 'Scripts/Ehrin Stage Mixer/classic/API-bus-hd1.png',
 'Scripts/Ehrin Stage Mixer/classic/API-bus-hd2.png',
 'Scripts/Ehrin Stage Mixer/classic/API-bus-hd3.png',
 'Scripts/Ehrin Stage Mixer/classic/API-input-B-hd1.png',
 'Scripts/Ehrin Stage Mixer/classic/API-input-B-hd2.png',
 'Scripts/Ehrin Stage Mixer/classic/API-input-B-hd3.png',
 'Scripts/Ehrin Stage Mixer/classic/API-input-hd1.png',
 'Scripts/Ehrin Stage Mixer/classic/API-input-hd2.png',
 'Scripts/Ehrin Stage Mixer/classic/API-input-hd3.png',
 'Scripts/Ehrin Stage Mixer/classic/ISA-bus-hd1.png',
 'Scripts/Ehrin Stage Mixer/classic/ISA-bus-hd2.png',
 'Scripts/Ehrin Stage Mixer/classic/ISA-bus-hd3.png',
 'Scripts/Ehrin Stage Mixer/classic/ISA-input-hd1.png',
 'Scripts/Ehrin Stage Mixer/classic/ISA-input-hd2.png',
 'Scripts/Ehrin Stage Mixer/classic/ISA-input-hd3.png',
 'Scripts/Ehrin Stage Mixer/classic/ISA-meters.png',
 'Scripts/Ehrin Stage Mixer/classic/layouts.lua',
 'Scripts/Ehrin Stage Mixer/classic/specs.lua',
 'Scripts/Ehrin Stage Mixer/classic_fx.lua',
 'Scripts/Ehrin Stage Mixer/classic_master.lua',
 'Scripts/Ehrin Stage Mixer/classic_ui.lua',
 'Scripts/Ehrin Stage Mixer/console.lua',
 'Scripts/Ehrin Stage Mixer/engine.lua',
 'Scripts/Ehrin Stage Mixer/fader-handle.png',
 'Scripts/Ehrin Stage Mixer/modes.lua',
 'Scripts/Ehrin Stage Mixer/monitor-sends.png',
 'Scripts/Ehrin Stage Mixer/monitor_controls.lua',
 'Scripts/Ehrin Stage Mixer/monitor_icon.lua',
 'Scripts/Ehrin Stage Mixer/native.lua',
 'Scripts/Ehrin Stage Mixer/processing_stages.lua',
 'Scripts/Ehrin Stage Mixer/ui2448.lua',
 'Scripts/Ehrin Stage Mixer/ui80.lua',
 'UserPlugins/Source.txt',
 'UserPlugins/js_ReaScriptAPI-LICENSE.txt',
 'UserPlugins/reaper_console_menu64.dll',
 'UserPlugins/reaper_js_ReaScriptAPI64.dll',
}
local pending={}
for _,relative in ipairs(files) do
 local f,err=io.open(source..relative,'rb')
 if not f then R.MB('Keep this installer beside the Scripts, Effects, ColorThemes and UserPlugins folders.\n\n'..tostring(err),'Console',0);return end
 pending[relative]=f:read('*a');f:close()
end
-- A loaded extension cannot be upgraded in place. Do not install a partial update.
for _,relative in ipairs({'UserPlugins/reaper_console_menu64.dll','UserPlugins/reaper_js_ReaScriptAPI64.dll'})do
 local loaded=relative:find('console_menu',1,true) and R.Console_ShowTrackMenu or relative:find('js_ReaScriptAPI',1,true) and R.JS_Window_Show
 if loaded then
  local f=io.open(resource..relative,'rb');local existing=f and f:read('*a');if f then f:close()end
  if existing~=pending[relative]then
   R.MB('Close REAPER and run Install Console.cmd from this package to update the loaded extensions. Then reopen REAPER.','Console Installation',0);return
  end
 end
end
local backup=resource..'Scripts/Ehrin Stage Mixer/Backups/'..os.date('%Y%m%d-%H%M%S')..'/'
local function write(path,data)
 R.RecursiveCreateDirectory(path:match('^(.*)[/\\]'),0)
 local f=assert(io.open(path,'wb'));assert(f:write(data));f:close()
end
local ok,err=xpcall(function()
 for _,relative in ipairs(files) do
  if (relative~='UserPlugins/reaper_js_ReaScriptAPI64.dll' or not R.JS_Window_Show) and
     (relative~='UserPlugins/reaper_console_menu64.dll' or not R.Console_ShowTrackMenu) then
  local target=resource..relative
  local f=io.open(target,'rb')
  if f then local previous=f:read('*a');f:close();if previous~=pending[relative] then write(backup..relative,previous) end end
  write(target,pending[relative])
  end
 end
 local script=resource..'Scripts/Ehrin Stage Mixer/Ehrin Stage Mixer.lua'
 local command=R.AddRemoveReaScript(true,0,script,true)
 assert(command>0,'Could not register the mixer action.')
 R.AddRemoveReaScript(true,0,resource..'Scripts/Ehrin Stage Mixer/Convert Sub-Master Tracks.lua',true)
 R.SetExtState('EhrinStageMixer','command',R.ReverseNamedCommandLookup(command),true)
 -- Keep the user's current theme, theme-adjuster values, TCP and transport intact.
 -- The full console is the script; the bundled theme supplies an optional native MCP layout.
 if not EHRIN_INSTALL_NO_LAUNCH and R.Console_ShowTrackMenu then R.Main_OnCommand(command,0) end
 if not R.JS_Window_Show or not R.Console_ShowTrackMenu then R.MB('Restart REAPER once to load the native menu and window extensions.','Console',0) end
end,debug.traceback)
if not ok then R.MB(err,'Console Installation',0) end
