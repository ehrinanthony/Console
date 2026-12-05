from fit_reaeq_prototype import *
folder=root/'research/live-reaeq';folder.mkdir(exist_ok=True)
tasks=[]
for typ in (0,8):
 for f in (1000,18000):
  for bw in (.1,.5,1,2,4):
   tasks.append(dict(typ=typ,f=f,bw=bw,chunk=encode([dict(type=typ,frequency=f,gain_db=6,bandwidth=bw)])))
(folder/'probe.lua').write_text('return {'+','.join('{typ='+str(t['typ'])+',f='+str(t['f'])+',bw='+str(t['bw'])+',chunk='+json.dumps(t['chunk'])+'}' for t in tasks)+'}')
s=(root/'tests/reaeq_corrected_validation.lua').read_text()
start=s.index('local tasks={}');end=s.index('local i=1;',start)
s=s[:start]+"local tasks=dofile(root..'research/live-reaeq/probe.lua')\n"+s[end:]
s=s.replace("local rows={'source\\tkind\\tfile'}","local rows={'typ\\tfreq\\tbw\\tfile\\tp0\\tn0\\tp1\\tn1\\tp2\\tn2'}")
s=s.replace("R.TrackFX_SetEnabled(t,ref,task.kind=='Reference');R.TrackFX_SetEnabled(t,eq,task.kind=='ReaEQ')","R.TrackFX_SetEnabled(t,ref,false);R.TrackFX_SetEnabled(t,eq,true);assert(R.TrackFX_SetNamedConfigParm(t,eq,'vst_chunk',task.chunk))")
s=s.replace("out..task.source","out..'Padded Impulse 48000.wav'")
old="rows[#rows+1]=task.source..'\\t'..task.kind..'\\t'..R.GetMediaSourceFileName(R.GetMediaItemTake_Source(R.GetActiveTake(item)),'')"
new="local row={task.typ,task.f,task.bw,R.GetMediaSourceFileName(R.GetMediaItemTake_Source(R.GetActiveTake(item)),'')};for p=0,2 do row[#row+1]=R.TrackFX_GetParam(t,eq,p);row[#row+1]=R.TrackFX_GetParamNormalized(t,eq,p)end;rows[#rows+1]=table.concat(row,'\\t')"
assert old in s;s=s.replace(old,new)
for name in ('corrected-validation.tsv','corrected-error.txt','corrected-done.txt'):s=s.replace("out..'"+name,"root..'research/live-reaeq/"+name)
(root/'tests/live_reaeq_probe.lua').write_text(s)
