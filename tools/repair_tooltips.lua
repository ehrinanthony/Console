-- @description Console - Repair Knob Values
-- Run once from REAPER's Action List, then reopen Console.
local R=reaper
local folder=R.GetResourcePath()..'/Scripts/Ehrin Stage Mixer/'
local changes={
 {'\u{c3}\u{a2}\u{e2}\u{201a}\u{ac}\u{e2}\u{20ac}\u{153}','\u{2013}'},
 {'\u{c3}\u{a2}\u{e2}\u{201a}\u{ac}\u{c2}\u{a2}','\u{2022}'},
 {'\u{c3}\u{201a}\u{c2}\u{b7}','\u{b7}'},
 {'\u{c3}\u{a2}\u{e2}\u{201a}\u{ac}\u{c2}\u{a6}','\u{2026}'},
 {'\u{e2}\u{2c6}\u{17e}','\u{221e}'},
 {'\u{e2}\u{20ac}\u{201d}','\u{2014}'}
}
local function read(path)
 local f=assert(io.open(path,'rb'))
 local s=assert(f:read('*a'));f:close()
 return s
end
local function write(path,s)
 local f=assert(io.open(path,'wb'))
 local ok,msg=f:write(s)
 assert(f:close());assert(ok,msg)
end
local function repair()
 local todo={}
 for _,name in ipairs({'drums_ui.lua','console.lua'})do
  local original=read(folder..name)
  local text=original
  for _,pair in ipairs(changes)do text=text:gsub(pair[1],pair[2])end
  if original~=text then
   assert(load(text,name,'t',{}))
   todo[#todo+1]={name=name,old=original,new=text}
  end
 end
 if #todo==0 then return 'No damaged text found. Reopen Console if it is already running.' end
 local backup=folder..'Backups/Tooltip-'..os.date('%Y%m%d-%H%M%S')..'/'
 R.RecursiveCreateDirectory(backup,0)
 for _,v in ipairs(todo)do
  write(backup..v.name,v.old)
  assert(read(backup..v.name)==v.old)
 end
 for _,v in ipairs(todo)do
  local path=folder..v.name
  assert(read(path)==v.old,'Console files changed. Run the repair again.')
  local ok,msg=pcall(function()
   write(path,v.new)
   assert(read(path)==v.new)
  end)
  if not ok then write(path,v.old);error(tostring(msg)..'\nBackup in '..backup)end
 end
 return 'Repaired Console text. Close and reopen the Console mixer to reload it.\n\nBackup in '..backup
end
local ok,msg=pcall(repair)
R.MB(ok and msg or 'Repair failed.\n'..tostring(msg),'Console Knob Values',0)
