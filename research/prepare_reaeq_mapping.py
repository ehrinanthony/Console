from fit_reaeq_prototype import *
folder=root/'research/live-reaeq';rows=[]
for f in (0,1,10,20,30,50,100,200,500,1000,2000,5000,10000,15000,20000,24000,30000):
 rows.append('{f='+str(f)+',chunk='+json.dumps(encode([dict(type=8,frequency=f,gain_db=0,bandwidth=1)]))+'}')
(folder/'mapping.lua').write_text('return {'+','.join(rows)+'}')
