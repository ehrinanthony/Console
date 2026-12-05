"""Deterministic audio-rate clock drives abrupt and smooth knob changes."""
from pathlib import Path
import sys
root=Path(__file__).parent
sys.path.insert(0,str(root/'libs'))
import numpy as np
from scipy.io import wavfile
runtime=root.parent/'tests/runtime'
sr=44100;t=np.arange(sr*12)/sr
x=sum(np.sin(2*np.pi*f*t+.1*i) for i,f in enumerate((31,83,213,719,1831,4307,10313)))*.00003
wavfile.write(runtime/'automation-input.wav',sr,np.column_stack((x,np.zeros(len(x)))).astype('float32'))
source=(root/'prototypes/console_prewarp.jsfx').read_text()
driver='''
teststep=floor(testclock/.037);
teststep!=lastteststep ? (
 lastteststep=teststep;
 slider1=30*pow(15,.5+.5*sin(teststep*.73));
 slider4=200*pow(12.5,.5+.5*sin(teststep*.91));
 slider7=600*pow(7000/600,.5+.5*sin(teststep*.37));
 slider10=1500*pow(16000/1500,.5+.5*sin(teststep*.57));
 slider2=sin(teststep*.23);slider5=sin(teststep*.43);slider8=sin(teststep*.63);slider11=sin(teststep*.83);
 slider6=.5+.5*sin(teststep*.19);slider9=.5+.5*sin(teststep*.29);
 slider14=floor(teststep/23)%2;slider15=floor(teststep/31)%2;
 dirty=1;
);
'''
for variant in ('sos','matrix','clear'):
 text=source.replace('@block\n','@block\n'+driver).replace('@sample\n','@sample\ntestclock+=1/srate;\n')
 text=text.replace('desc:Ehrin Research - Prewarped SSL Circuits','desc:Ehrin Research - Automation '+variant)
 if variant=='matrix':text=text.replace('base[394] ? process_sos(x,ch,base) : ','')
 if variant=='clear':text=text.replace('memcpy(nextbank+200,active+200,80)','memset(nextbank+200,0,80)')
 (runtime/f'Effects/Ehrin/automation_{variant}.jsfx').write_text(text)
lua='''local R=reaper;local path=R.GetResourcePath()..'/'
assert(path:match('tests[/\\\\]runtime[/\\\\]$'))
R.Main_OnCommand(40859,0);R.Main_SaveProjectEx(0,path..'Automation Stress.rpp',8)
R.GetSetProjectInfo(0,'PROJECT_SRATE',44100,true);R.GetSetProjectInfo(0,'PROJECT_SRATE_USE',1,true)
R.GetSetProjectInfo_String(0,'APPLYFX_FORMAT','ZXZhdyAAAQ==',true);R.GetSetProjectInfo_String(0,'OPENCOPY_CFGIDX','1',true)
local master=R.GetMasterTrack(0)
for i=R.GetTrackNumSends(master,1)-1,0,-1 do R.RemoveTrackSend(master,1,i) end
local rows={}
for _,variant in ipairs({'sos','matrix','clear'}) do
 for model=0,2 do
  R.InsertTrackAtIndex(R.CountTracks(0),false)
  local tr=R.GetTrack(0,R.CountTracks(0)-1);R.SetOnlyTrackSelected(tr)
  R.SetEditCurPos(0,false,false);R.Main_OnCommand(40289,0);R.InsertMedia(path..'automation-input.wav',0)
  local fx=R.TrackFX_AddByName(tr,'JS: Ehrin/automation_'..variant..'.jsfx',false,-1);assert(fx>=0)
  R.TrackFX_SetParam(tr,fx,12,model);R.TrackFX_SetParam(tr,fx,15,1);R.TrackFX_SetParam(tr,fx,21,0)
  R.TrackFX_SetNamedConfigParm(tr,fx,'instance_oversample_shift','2')
  local item=R.GetTrackMediaItem(tr,0);R.SetMediaItemInfo_Value(item,'B_LOOPSRC',0);R.SetMediaItemLength(item,12,false);R.SetMediaItemSelected(item,true)
  R.Main_OnCommand(40209,0);assert(R.CountTakes(item)>1)
  rows[#rows+1]=variant..','..model..'\\t'..R.GetMediaSourceFileName(R.GetMediaItemTake_Source(R.GetActiveTake(item)),'')
  R.SetMediaTrackInfo_Value(tr,'B_MUTE',1)
  local f=assert(io.open(path..'../automation-stress-files.tsv','w'));f:write(table.concat(rows,'\\n'));f:close()
 end
end
return 'Automation stress rendered'
'''
(root.parent/'tests/render_automation_stress.lua').write_text(lua)
