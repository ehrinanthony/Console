from fit_reaeq_prototype import *
f=json.loads((out/'fits.json').read_text())[0]
chunks={str(i):encode([b]) for i,b in enumerate(f['bands'])}
(out/'diagnostic-chunks.lua').write_text('return {'+','.join('['+json.dumps(k)+']='+json.dumps(v) for k,v in chunks.items())+'}')
s=(root/'tests/reaeq_characterize.lua').read_text().replace('calibration_chunks.lua','diagnostic-chunks.lua').replace('characterization','diagnostic')
start=s.index('for _,typ in ipairs');end=s.index('local index=1',start)
s=s[:start]+"for i=0,7 do tasks[#tasks+1]={kind='cal',typ=i,freq=0,sr=48000}end\n"+s[end:]
s=s.replace("chunks[task.typ..','..task.freq]",'chunks[tostring(task.typ)]')
(root/'tests/reaeq_diagnostic.lua').write_text(s)
