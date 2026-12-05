-- Five source tracks feeding five matching stereo submasters in a new project tab.
local desks = {
  {"Neve 8024", "8024-EQ", "2254-Bus"},
  {"UA 610-A", "610A-EQ", "176-Bus"},
  {"API 2448", "2448-EQ", "2500-Bus"},
  {"Trident A-Range", "A-Range-EQ", "CB9146-Bus"},
  {"Focusrite ISA", "ISA110-EQ", "ISA130-Bus"}
}

local function track(name, depth)
  local i = reaper.CountTracks(0)
  reaper.InsertTrackAtIndex(i, true)
  local tr = reaper.GetTrack(0, i)
  reaper.GetSetMediaTrackInfo_String(tr, "P_NAME", name, true)
  reaper.SetMediaTrackInfo_Value(tr, "I_FOLDERDEPTH", depth)
  return tr
end

local function add(tr, id)
  local fx = reaper.TrackFX_AddByName(tr, "JS: Ehrin Classics/" .. id .. ".jsfx", false, -1)
  if fx < 0 then error("REAPER could not load " .. id .. ". Check the Effects folder against README.md.") end
end

local previous = reaper.EnumProjects(-1, "")
reaper.Main_OnCommand(40859, 0)
if reaper.EnumProjects(-1, "") == previous then return end
reaper.Undo_BeginBlock()
local ok, message = pcall(function()
  reaper.GetSetProjectInfo(0, "PROJECT_SRATE", 48000, true)
  reaper.GetSetProjectInfo(0, "PROJECT_SRATE_USE", 1, true)
  for _, d in ipairs(desks) do
    local bus = track(d[1] .. " submaster", 1)
    add(bus, d[2])
    add(bus, d[3])
    add(track(d[1] .. " input", -1), d[2])
  end
end)
reaper.Undo_EndBlock("Set up classic console auditions", -1)
reaper.TrackList_AdjustWindows(false)
reaper.UpdateArrange()
if not ok then reaper.ShowMessageBox(tostring(message), "Console audition", 0) end
