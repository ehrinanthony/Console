from pathlib import Path
import json
root=Path(__file__).resolve().parent.parent;folder=root/'research/dynamic-eq';folder.mkdir(exist_ok=True)
old=json.loads((root/'research/final-stress-settings.json').read_text());cases=[]
for case in old:
 s=case['settings']
 if s[12]>=2:continue
 s=s+[0]*(24-len(s));s[23]=0
 for i in (0,3,6,9):s[i]=round(s[i],2)
 for i in (1,4,7,10,5,8):s[i]=round(s[i],3)
 cases.append(s)
(folder/'stress-settings.json').write_text(json.dumps(cases))
(folder/'stress-settings.lua').write_text('return {'+','.join('{'+','.join(map(str,s))+'}' for s in cases)+'}')
print('Prepared',len(cases),'Brown/Black endpoint and random settings')
# Keep the current shipping reference at a separate path for later A/B tests.
