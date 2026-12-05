from pathlib import Path
import re
root=Path(__file__).resolve().parent.parent
src=(root/'tests/Shadow Studios Installed Template Source.rpp').read_text(encoding='utf-8-sig')
tracks=[];stack=[];start=None
lines=src.splitlines()
for i,line in enumerate(lines):
 s=line.strip()
 if s.startswith('<'):
  if s.startswith('<TRACK '):start=i
  stack.append(s.split()[0])
 elif s=='>':
  closed=stack.pop()
  if closed=='<TRACK':tracks.append(lines[start:i+1])
out=['<REAPER_PROJECT 0.1 7.86 1','  SAMPLERATE 48000','  MASTERHWOUT 0 1 1 0 0 0 0 -1']
count=0
for track in tracks:
 name=next((x.strip() for x in track if x.strip().startswith('NAME ')),'NAME Test')
 out+=['  <TRACK', '    '+name,'    MAINSEND 0','    <FXCHAIN']
 for i,line in enumerate(track):
  if line.strip().startswith('<JS Ehrin/'):
   j=i+1
   while track[j].strip()!='>':j+=1
   out+=['      BYPASS 0 0 0']+track[i:j+1]+['      WAK 0 0'];count+=1
 out+=['    >','  >']
out+=['>']
runtime=root/'tests/runtime'
(runtime/'Console Loading Probe.rpp').write_text('\n'.join(out),encoding='utf-8')
(runtime/'loading_probe.lua').write_text('''local dir=reaper.GetResourcePath()..'/'
local function log(s)local f=assert(io.open(dir..'loading-result.txt','a'));f:write(s..'\\n');f:close()end
log('Starting '..reaper.time_precise())
local start=reaper.time_precise()
reaper.Main_openProject(dir..'Console Loading Probe.rpp')
log('Loaded '..reaper.CountTracks(0)..' tracks in '..(reaper.time_precise()-start)..' seconds')
reaper.defer(function()log('Responsive after load');dofile(dir..'bridge.lua')end)
''',encoding='utf-8')
print(f'{len(tracks)} tracks; {count} enabled Console effects')
