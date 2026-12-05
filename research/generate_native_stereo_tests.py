"""Use a native high-rate project to isolate solver accuracy from resampling."""
from pathlib import Path
import sys,json
root=Path(__file__).parent;sys.path.insert(0,str(root/'libs'))
import numpy as np
from scipy.io import wavfile
runtime=root.parent/'tests/runtime';sr=176400;t=np.arange(sr*4)/sr
gate=np.clip((t-.1)*2000,0,1)*np.clip((.6-t)*2000,0,1)
signals=[]
for name,freq,right in (('low',30,.4),('high',1000,0)):
 x=np.column_stack((.5*np.sin(2*np.pi*freq*t)*gate,right*np.sin(2*np.pi*freq*t+.7)*gate)).astype('float32')
 wavfile.write(runtime/f'stereo-{name}.wav',sr,x);signals.append(name)
cal=json.loads((root/'hardware-revision-calibration.json').read_text())
lua='''local R=reaper;local path=R.GetResourcePath()..'/'
assert(path:match('tests[/\\\\]runtime[/\\\\]$'))
R.Main_OnCommand(40859,0);R.Main_SaveProjectEx(0,path..'Stereo Circuit Probe.rpp',8)
R.GetSetProjectInfo(0,'PROJECT_SRATE',176400,true);R.GetSetProjectInfo(0,'PROJECT_SRATE_USE',1,true)
R.GetSetProjectInfo_String(0,'APPLYFX_FORMAT','ZXZhdyAAAQ==',true);R.GetSetProjectInfo_String(0,'OPENCOPY_CFGIDX','1',true)
local master=R.GetMasterTrack(0)
for i=R.GetTrackNumSends(master,1)-1,0,-1 do R.RemoveTrackSend(master,1,i) end
local rows={}
for revision=0,1 do
 for ratio=0,2 do
  for _,mode in ipairs({0,1}) do
   local name=mode==0 and 'low' or 'high';local attack=mode==0 and 0 or 3;local release=mode==0 and 0 or 4
   R.InsertTrackAtIndex(R.CountTracks(0),false)
   local tr=R.GetTrack(0,R.CountTracks(0)-1);R.SetOnlyTrackSelected(tr)
   R.SetEditCurPos(0,false,false);R.Main_OnCommand(40289,0);R.InsertMedia(path..'stereo-'..name..'.wav',0)
   local fx=R.TrackFX_AddByName(tr,'JS: Ehrin/bus_stereo_probe.jsfx',false,-1);assert(fx>=0)
   R.TrackFX_SetParam(tr,fx,0,CALIBRATION)
   R.TrackFX_SetParam(tr,fx,1,attack);R.TrackFX_SetParam(tr,fx,2,release);R.TrackFX_SetParam(tr,fx,3,ratio)
   R.TrackFX_SetParam(tr,fx,4,1);R.TrackFX_SetParam(tr,fx,5,1);R.TrackFX_SetParam(tr,fx,6,revision)
   local item=R.GetTrackMediaItem(tr,0);R.SetMediaItemInfo_Value(item,'B_LOOPSRC',0);R.SetMediaItemSelected(item,true)
   R.Main_OnCommand(40209,0);assert(R.CountTakes(item)>1)
   rows[#rows+1]=table.concat({revision,ratio,attack,release,name},',')..'\\t'..R.GetMediaSourceFileName(R.GetMediaItemTake_Source(R.GetActiveTake(item)),'')
   R.SetMediaTrackInfo_Value(tr,'B_MUTE',1)
   local f=assert(io.open(path..'../stereo-circuit-files.tsv','w'));f:write(table.concat(rows,'\\n'));f:close()
  end
 end
end
return 'Rendered 12 stereo compressor circuit traces'
'''.replace('CALIBRATION',str(cal['input_calibration_db']))
(root.parent/'tests/render_stereo_circuit.lua').write_text(lua)
