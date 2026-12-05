-- Native track selection and user-configured Main-section keyboard actions.
return function(R)
 local M={}
 local function normalize(s)
  s=s:lower():gsub('control%+','ctrl+'):gsub('return','enter'):gsub('delete','del'):gsub('insert','ins'):gsub('page%s*up','pgup'):gsub('page%s*down','pgdn'):gsub('%s+','')
  local ctrl,alt,shift=s:find('ctrl+',1,true),s:find('alt+',1,true),s:find('shift+',1,true)
  s=s:gsub('ctrl%+',''):gsub('alt%+',''):gsub('shift%+','')
  return (ctrl and 'ctrl+' or '')..(alt and 'alt+' or '')..(shift and 'shift+' or '')..s
 end
 local specials={[8]='Backspace',[9]='Tab',[13]='Enter',[27]='Esc',[32]='Space',
  [1818584692]='Left',[1919379572]='Right',[30064]='Up',[1685026670]='Down',
  [1752132965]='Home',[6647396]='End',[1885828464]='PgUp',[1885824110]='PgDn',
  [6909555]='Ins',[6579564]='Del'}
 for i=1,9 do specials[26160+i]='F'..i end
 for i=10,12 do specials[6697264+i-10]='F'..i end
 function M.shortcut(key,cap)
  if key<=0 then return nil end
  local ctrl,shift,alt=cap&4~=0,cap&8~=0,cap&16~=0
  if ctrl and key>=1 and key<=26 then key=key+64
  elseif key>=257 and key<=282 then key=key-257+65;ctrl=true;alt=true
  elseif alt and key>=288 and key<=382 then key=key-256 end
  local name=specials[key]
  if not name and key>=33 and key<=126 then name=string.char(key):upper() end
  if not name then return nil end
  return normalize((ctrl and 'Ctrl+' or '')..(alt and 'Alt+' or '')..(shift and 'Shift+' or '')..name)
 end
 function M.select_all()
  R.SetTrackSelected(R.GetMasterTrack(0),false)
  for i=0,R.CountTracks(0)-1 do R.CSurf_OnSelectedChange(R.GetTrack(0,i),1) end
  R.SetCursorContext(0,nil);R.TrackList_AdjustWindows(false);R.UpdateArrange()
 end
 function M.command(shortcut)
  -- Query current assignments, so shortcut edits take effect without restarting.
  local section=R.SectionFromUniqueID(0)
  local i=0
  while true do
   local cmd=R.kbd_enumerateActions(section,i)
   if not cmd or cmd<=0 then return nil end
   for j=0,R.CountActionShortcuts(section,cmd)-1 do
    local ok,desc=R.GetActionShortcutDesc(section,cmd,j)
    if ok and normalize(desc)==shortcut then return cmd end
   end
   i=i+1
  end
 end
 function M.key(key,cap)
  local shortcut=M.shortcut(key,cap)
  if not shortcut then return false end
  if shortcut=='ctrl+a' then M.select_all();return true end
  local cmd=M.command(shortcut)
  if not cmd then return false end
  R.SetCursorContext(0,nil)
  R.Main_OnCommandEx(cmd,0,0)
  return true
 end
 function M.track_menu(t,x,y,isBus)
  if not R.IsTrackSelected(t) then R.SetOnlyTrackSelected(t) end
  R.SetCursorContext(0,nil)
  if not R.Console_ShowTrackMenu then
   R.MB('Restart REAPER to load the Console native-menu extension. If this persists, reinstall the updated Console package.','Console Menu',0)
   return false
  end
  local result=R.Console_ShowTrackMenu(t,math.floor(x),math.floor(y),isBus or false)
  if result<0 then R.MB('The native track menu could not be opened.','Console Menu',0) end
  return result
 end
 return M
end
