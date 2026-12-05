from pathlib import Path
import sys
root=Path(__file__).parent;sys.path.insert(0,str(root/'libs'))
import numpy as np
from scipy.io import wavfile
for sr in (44100,48000):
 x=np.zeros((sr*2,2),np.float32);x[round(sr*.1)]=(.25,.125)
 wavfile.write(root.parent/f'tests/runtime/resampler-impulse-{sr}.wav',sr,x)
lua='''local R=reaper;local path=R.GetResourcePath()..'/'
assert(path:match('tests[/\\\\]runtime[/\\\\]$'))
R.Main_OnCommand(40859,0);R.Main_SaveProjectEx(0,path..'Internal Resampler.rpp',8)
R.GetSetProjectInfo_String(0,'APPLYFX_FORMAT','ZXZhdyAAAQ==',true);R.GetSetProjectInfo_String(0,'OPENCOPY_CFGIDX','1',true)
local master=R.GetMasterTrack(0)
for i=R.GetTrackNumSends(master,1)-1,0,-1 do R.RemoveTrackSend(master,1,i) end
local rows={}
for _,sr in ipairs({44100,48000}) do
 R.GetSetProjectInfo(0,'PROJECT_SRATE',sr,true);R.GetSetProjectInfo(0,'PROJECT_SRATE_USE',1,true)
 for quality=1,4 do
  R.InsertTrackAtIndex(R.CountTracks(0),false);local tr=R.GetTrack(0,R.CountTracks(0)-1);R.SetOnlyTrackSelected(tr)
  R.SetEditCurPos(0,false,false);R.Main_OnCommand(40289,0);R.InsertMedia(path..'resampler-impulse-'..sr..'.wav',0)
  local fx=R.TrackFX_AddByName(tr,'JS: Ehrin/fir_passthrough.jsfx',false,-1);assert(fx>=0)
  R.TrackFX_SetParam(tr,fx,0,quality)
  local item=R.GetTrackMediaItem(tr,0);R.SetMediaItemInfo_Value(item,'B_LOOPSRC',0);R.SetMediaItemSelected(item,true)
  R.Main_OnCommand(40209,0);assert(R.CountTakes(item)>1)
  local _,pdc=R.TrackFX_GetNamedConfigParm(tr,fx,'pdc')
  rows[#rows+1]=sr..','..quality..','..tostring(pdc)..'\\t'..R.GetMediaSourceFileName(R.GetMediaItemTake_Source(R.GetActiveTake(item)),'')
  R.SetMediaTrackInfo_Value(tr,'B_MUTE',1)
  local f=assert(io.open(path..'../internal-resampler-files.tsv','w'));f:write(table.concat(rows,'\\n'));f:close()
 end
end
return 'Rendered eight internal resampler cases'
'''
(root.parent/'tests/render_internal_resampler.lua').write_text(lua)
