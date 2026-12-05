-- Exercise REAPER's own JSFX loader, audio renderer and saved effect IDs.
-- All test tracks and rendered takes go into a fresh project in the temp folder.
local R = reaper
local _, script = R.get_action_context()
local wave = script:match("^(.*[/\\])") .. "benchmark-stereo.wav"
local previous = R.EnumProjects(-1, "")
R.Main_OnCommand(40859, 0)
if R.EnumProjects(-1, "") == previous then return end
local tmp = os.getenv("TEMP") or os.getenv("TMPDIR") or R.GetResourcePath()
local folder = tmp .. "/Ehrin-Console-Check-" .. R.genGuid():gsub("[{}]", "")
R.RecursiveCreateDirectory(folder, 0)
R.Main_SaveProjectEx(0, folder .. "/Check.rpp", 0)
R.GetSetProjectInfo(0, "PROJECT_SRATE", 48000, true)
R.GetSetProjectInfo(0, "PROJECT_SRATE_USE", 1, true)

local rows = {}
local function setup(id)
  local i = R.CountTracks(0)
  R.InsertTrackAtIndex(i, false)
  local tr = R.GetTrack(0, i)
  R.SetOnlyTrackSelected(tr)
  R.GetSetMediaTrackInfo_String(tr, "P_NAME", id, true)
  local ix = R.TrackFX_AddByName(tr, "JS: Ehrin Classics/" .. id .. ".jsfx", false, -1)
  assert(ix >= 0, "FX missing: " .. id)
  local item = R.AddMediaItemToTrack(tr)
  local orig = R.AddTakeToMediaItem(item)
  R.SetMediaItemTake_Source(orig, assert(R.PCM_Source_CreateFromFile(wave), "Missing benchmark-stereo.wav"))
  R.SetMediaItemInfo_Value(item, "D_LENGTH", 1)
  R.SelectAllMediaItems(0, false)
  R.SetMediaItemSelected(item, true)
  local function set(label, value)
    for p = 0, R.TrackFX_GetNumParams(tr, ix)-1 do
      local _, name = R.TrackFX_GetParamName(tr, ix, p, "")
      if name == label then
        assert(R.TrackFX_SetParam(tr, ix, p, value), label)
        return
      end
    end
    error("Missing control: " .. label)
  end
  local function measure()
    R.SetActiveTake(orig)
    local count = R.CountTakes(item)
    R.Main_OnCommand(40209, 0)
    assert(R.CountTakes(item) > count, "REAPER did not render a new take")
    local accessor = assert(R.CreateTakeAudioAccessor(R.GetActiveTake(item)))
    local n = 9600
    local data = R.new_array(n * 2)
    local rc = R.GetAudioAccessorSamples(accessor, 48000, 2, .6, n, data)
    R.DestroyAudioAccessor(accessor)
    assert(rc == 1, "No rendered audio")
    local a = data.table()
    local power = 0
    for k=1,#a do power = power + a[k]*a[k] end
    assert(power > 0 and power < math.huge, "Silent or invalid render")
    return 10*math.log(power/#a,10)
  end
  return set,measure
end
local function check(label, fn)
  local ok, val = pcall(fn)
  rows[#rows+1] = label .. (ok and " PASS   " or " FAIL   ") .. tostring(val)
end
for _,id in ipairs({"2254-Bus","176-Bus","2500-Bus","CB9146-Bus","ISA130-Bus"}) do
  check(id,function()
    local set,measure = setup(id)
    set("Input trim (dB)",12)
    set("Compressor",0)
    local dry = measure()
    set("Compressor",1)
    local reduction = dry-measure()
    assert(reduction > 1, string.format("Only %.2f dB reduction",reduction))
    return string.format("%.2f dB gain reduction",reduction)
  end)
end
for i,m in ipairs({"550A","550B"}) do
  check(m,function()
    local set,measure = setup("2448-EQ")
    set("Input transformer",0)
    set("Module",i-1)
    local band = i==1 and "Mid" or "Low mid"
    set(m.." "..band.." frequency (Hz)",i==1 and 0 or 4)
    local flat = measure()
    set(m.." "..band.." gain (dB)",10)
    local boost = measure()-flat
    set(m.." "..band.." gain (dB)",0)
    local cut = measure()-flat
    assert(boost > 1 and cut < -.25,string.format("Boost %.2f / cut %.2f dB",boost,cut))
    return string.format("Test recording RMS changed %+.2f / %+.2f dB",boost,cut)
  end)
end
local result = table.concat(rows,"\n")
local f = io.open(folder.."/Results.txt","w")
if f then f:write(result); f:close() end
R.UpdateArrange()
R.ShowMessageBox(result.."\n\n"..folder, "Classic console audio check", 0)
