-- Creates a populated 160-channel session for the chosen desk. Run playback manually.
local R = reaper
local desks = {
  {"8024-EQ", "2254-Bus"}, {"610A-EQ", "176-Bus"}, {"2448-EQ", "2500-Bus"},
  {"A-Range-EQ", "CB9146-Bus"}, {"ISA110-EQ", "ISA130-Bus"}
}
local ok, answer = R.GetUserInputs("160 stereo channels / eight submasters", 1,
  "1 Neve / 2 UA / 3 API / 4 Trident / 5 ISA", "3")
local desk = desks[tonumber(answer)]
if not ok or not desk then return end
local _, script = R.get_action_context()
local audio = script:match("^(.*[/\\])") .. "benchmark-stereo.wav"
local previous = R.EnumProjects(-1, "")
R.Main_OnCommand(40859, 0)
if R.EnumProjects(-1, "") == previous then return end

local function fx(tr, id)
  local index = R.TrackFX_AddByName(tr, "JS: Ehrin Classics/" .. id .. ".jsfx", false, -1)
  assert(index >= 0, "Missing effect " .. id)
  return index
end

local template_track
local function strip(name, depth)
  local i = R.CountTracks(0)
  R.InsertTrackAtIndex(i, false)
  local tr = R.GetTrack(0, i)
  R.GetSetMediaTrackInfo_String(tr, "P_NAME", name, true)
  R.SetMediaTrackInfo_Value(tr, "I_FOLDERDEPTH", depth)
  if template_track then
    R.TrackFX_CopyToTrack(template_track, 0, tr, 0, false)
    assert(R.TrackFX_GetCount(tr) == 1, "Channel EQ copy failed")
    return tr
  end
  local eq = fx(tr, desk[1])
  for p = 0, R.TrackFX_GetNumParams(tr, eq)-1 do
    local _, label = R.TrackFX_GetParamName(tr, eq, p, "")
    local val
    if label == "Transformer solver" or label == "Module" then val = 1
    elseif label:match("^550B.*gain %(dB%)") then val = 7
    elseif label == "100 Hz shelf (dB)" or label == "10 kHz shelf (dB)" then val = 2
    elseif not label:match("^550") and label:match("gain %(dB%)") then val = 3 end
    if val then R.TrackFX_SetParam(tr, eq, p, val) end
  end
  template_track = tr
  return tr
end

local function populate()
  R.GetSetProjectInfo(0, "PROJECT_SRATE", 48000, true)
  R.GetSetProjectInfo(0, "PROJECT_SRATE_USE", 1, true)
  R.SetMediaTrackInfo_Value(R.GetMasterTrack(0), "D_VOL", .05)
  for g = 1, 8 do
    local bus = strip("Submaster " .. g, 1)
    fx(bus, desk[2])
    R.SetMediaTrackInfo_Value(bus, "D_VOL", .25)
    for j = 1, 20 do
      local n = (g-1)*20+j
      local tr = strip(desk[1] .. " input " .. n, j == 20 and -1 or 0)
      local source = assert(R.PCM_Source_CreateFromFile(audio), "Missing benchmark-stereo.wav")
      local item = R.AddMediaItemToTrack(tr)
      local take = R.AddTakeToMediaItem(item)
      R.SetMediaItemTake_Source(take, source)
      R.SetMediaItemTakeInfo_Value(take, "D_STARTOFFS", (n % 151)/151)
      R.SetMediaItemInfo_Value(item, "B_LOOPSRC", 1)
      R.SetMediaItemInfo_Value(item, "D_LENGTH", 120)
    end
  end
end

R.Undo_BeginBlock()
R.PreventUIRefresh(1)
local success, message = pcall(populate)
R.PreventUIRefresh(-1)
R.Undo_EndBlock("Create 160-track classic console benchmark", -1)
R.TrackList_AdjustWindows(false)
R.UpdateArrange()
if not success then R.ShowMessageBox(tostring(message), "Console benchmark", 0) end
