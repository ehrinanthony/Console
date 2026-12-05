"""Final audio overload, polarity-linked stereo, silence and bypass fixtures."""
from pathlib import Path
import sys
root=Path(__file__).parent;sys.path.insert(0,str(root/'libs'))
import numpy as np
from scipy.io import wavfile
runtime=root.parent/'tests/runtime';sr=48000;t=np.arange(sr*10)/sr;x=np.zeros(len(t))
for index,(db,hz) in enumerate(((-120,31),(-60,1000),(-30,17500),(-12,31),(0,1000),(12,17500),(24,31))):
 select=(t>=.2+index)&(t<1.1+index);x[select]=10**(db/20)*np.sin(2*np.pi*hz*t[select])
x[(t>=7.3)&(t<7.6)]=1;x[(t>=7.6)&(t<7.9)]=-1
wavfile.write(runtime/'robustness-input.wav',sr,np.column_stack((x,-.25*x)).astype('float32'))
lua='''local R=reaper;local path=R.GetResourcePath()..'/'
assert(path:match('tests[/\\\\]runtime[/\\\\]$'))
R.Main_OnCommand(40859,0);R.Main_SaveProjectEx(0,path..'Final Robustness.rpp',8)
R.GetSetProjectInfo(0,'PROJECT_SRATE',48000,true);R.GetSetProjectInfo(0,'PROJECT_SRATE_USE',1,true)
R.GetSetProjectInfo_String(0,'APPLYFX_FORMAT','ZXZhdyAAAQ==',true);R.GetSetProjectInfo_String(0,'OPENCOPY_CFGIDX','1',true)
local master=R.GetMasterTrack(0)
for i=R.GetTrackNumSends(master,1)-1,0,-1 do R.RemoveTrackSend(master,1,i) end
local rows={}
for mode=0,3 do
 for shift=2,3 do
  R.InsertTrackAtIndex(R.CountTracks(0),false);local tr=R.GetTrack(0,R.CountTracks(0)-1);R.SetOnlyTrackSelected(tr)
  R.SetEditCurPos(0,false,false);R.Main_OnCommand(40289,0);R.InsertMedia(path..'robustness-input.wav',0)
  local fx=R.TrackFX_AddByName(tr,'JS: Ehrin/sub_master.jsfx',false,-1);assert(fx>=0)
  R.TrackFX_SetNamedConfigParm(tr,fx,'instance_oversample_shift',tostring(shift))
  R.TrackFX_SetParam(tr,fx,15,0);R.TrackFX_SetParam(tr,fx,16,-15)
  R.TrackFX_SetParam(tr,fx,17,mode==0 and 0 or 15)
  R.TrackFX_SetParam(tr,fx,18,mode==2 and 5 or 0)
  R.TrackFX_SetParam(tr,fx,19,mode==3 and 4 or 0)
  R.TrackFX_SetParam(tr,fx,20,mode==1 and 0 or 2)
  R.TrackFX_SetParam(tr,fx,21,mode==0 and 0 or 1)
  local item=R.GetTrackMediaItem(tr,0);R.SetMediaItemInfo_Value(item,'B_LOOPSRC',0);R.SetMediaItemSelected(item,true)
  R.Main_OnCommand(40209,0);assert(R.CountTakes(item)>1)
  rows[#rows+1]=mode..','..shift..'\\t'..R.GetMediaSourceFileName(R.GetMediaItemTake_Source(R.GetActiveTake(item)),'')
  R.SetMediaTrackInfo_Value(tr,'B_MUTE',1)
  local f=assert(io.open(path..'../final-robustness-files.tsv','w'));f:write(table.concat(rows,'\\n'));f:close()
 end
end
return 'Rendered eight final overload/bypass/silence fixtures'
'''
(root.parent/'tests/render_final_robustness.lua').write_text(lua)
