-- @description Ehrin - Convert Sub-Master Tracks In Current Project
local dir=debug.getinfo(1,'S').source:sub(2):match('^(.*[/\\])')
local E=dofile(dir..'engine.lua')
reaper.Undo_BeginBlock2(0)
local ok,result=xpcall(E.convert_project,debug.traceback)
reaper.Undo_EndBlock2(0,'Convert Sub-Master Tracks',-1)
reaper.MB(ok and (result..' Sub-Master tracks converted. New processing is bypassed. Save the project or template when ready.') or result,'Sub-Master Conversion',0)
