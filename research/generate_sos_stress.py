"""Native SOS endpoint/random sweep fixture (research-only debug parameters)."""
from pathlib import Path
import json,random
root=Path(__file__).parent
text=(root/'prototypes/console_sos.jsfx').read_text()
text=text.replace('in_pin:Left','options:gmem=EhrinSSLResearch\nslider24:0<0,1,1>-SOS Active\nslider25:0<0,8,1>-SOS Stages\nin_pin:Left')
text=text.replace('slider23=gr;', 'slider24=active[394];slider25=active[393];gmem[0]=active[394];gmem[1]=active[393];i=0;loop(40,gmem[10+i]=active[300+i];i+=1;);slider23=gr;')
(root.parent/'tests/runtime/Effects/Ehrin/console_sos_stress.jsfx').write_text(text)
rng=random.Random(1555);cases=[]
for i in range(180):
    model=i%3;shape=i//3%2
    settings=[200,0,.5,1000,0,.68,3000,0,.68,8000,0,.5,model,shape,shape,1,0,0,4,4,1,0]
    for p,lo,hi in ((0,30,450),(3,200,2500),(6,600,7000),(9,1500,16000)):
        settings[p]=rng.uniform(lo,hi) if i>=54 else (lo,hi,(lo+hi)/2)[i//18]
    for p in (1,4,7,10):settings[p]=rng.uniform(-1,1) if i>=54 else (-1,0,1)[i//6%3]
    for p in (5,8):settings[p]=rng.random() if i>=54 else (0,.5,1)[i//18]
    cases.append(dict(sr=(44100,96000,192000)[i//6%3],settings=settings))
(root/'sos-stress-settings.json').write_text(json.dumps(cases,indent=2))
lua='local cases={\n'+',\n'.join('{sr='+str(c['sr'])+',settings={'+','.join(str(x) for x in c['settings'])+'}}' for c in cases)+'\n}\n'
lua+='''local R=reaper;local path=R.GetResourcePath()..'/'
assert(path:match('tests[/\\\\]runtime[/\\\\]$'))
R.Main_OnCommand(40859,0);R.Main_SaveProjectEx(0,path..'SOS Stress.rpp',8)
R.GetSetProjectInfo_String(0,'APPLYFX_FORMAT','ZXZhdyAAAQ==',true);R.GetSetProjectInfo_String(0,'OPENCOPY_CFGIDX','1',true)
local master=R.GetMasterTrack(0)
for i=R.GetTrackNumSends(master,1)-1,0,-1 do R.RemoveTrackSend(master,1,i) end
R.gmem_attach('EhrinSSLResearch')
local rows={}
for ci,c in ipairs(cases) do
 R.GetSetProjectInfo(0,'PROJECT_SRATE',c.sr,true);R.GetSetProjectInfo(0,'PROJECT_SRATE_USE',1,true)
 R.InsertTrackAtIndex(R.CountTracks(0),false)
 local t=R.GetTrack(0,R.CountTracks(0)-1);R.SetOnlyTrackSelected(t)
 R.SetEditCurPos(0,false,false);R.Main_OnCommand(40289,0);R.InsertMedia(path..'impulse_float.wav',0)
 local fx=R.TrackFX_AddByName(t,'JS: Ehrin/console_sos_stress.jsfx',false,-1);assert(fx>=0)
 for p,v in ipairs(c.settings) do R.TrackFX_SetParam(t,fx,p-1,v) end
 local item=R.GetTrackMediaItem(t,0);R.SetMediaItemInfo_Value(item,'B_LOOPSRC',0);R.SetMediaItemLength(item,.25,false);R.SetMediaItemSelected(item,true)
 R.Main_OnCommand(40209,0);assert(R.CountTakes(item)>1)
 local row={tostring(ci),tostring(c.sr),tostring(R.gmem_read(0)),tostring(R.gmem_read(1))}
 for i=10,49 do row[#row+1]=string.format('%.17g',R.gmem_read(i)) end
 rows[#rows+1]=table.concat(row,'\\t')
 R.SetMediaTrackInfo_Value(t,'B_MUTE',1)
 local f=assert(io.open(path..'../sos-stress-coefficients.tsv','w'));f:write(table.concat(rows,'\\n'));f:close()
end
return 'SOS stress complete: '..#rows
'''
(root.parent/'tests/render_sos_stress.lua').write_text(lua)
print('Generated 180 native endpoint/random cases')
