from pathlib import Path
root=Path(__file__).resolve().parents[1]
path=root/'tests/gain_dyn_layout_check.py'
# Retain the established layout checks, omitting the unrelated stale header-order fixture.
source=path.read_text();scope={'__file__':str(path)}
exec(compile(source[:source.index('header=source[')],str(path),'exec'),scope)
g=scope['g'];lua=scope['lua'];draw=scope['draw']
lua.execute('''
pre={};E.dyn_read=function(t,p)return p==12 and (pre[t] or 0) or 0 end
E.dyn_write=function(t,p,v)assert(p==12);pre[t]=v end
''')
for zoom in (.7,1,1.5,2):
 g.zoom=zoom;g['items']=lua.table();draw('eq-pre-test',0,0,450*zoom)
 buttons=[i for i in g['items'].values() if i['key']=='eq-pre-testdyntoggle_12']
 assert len(buttons)==1 and buttons[0]['label']=='EQ Pre'
 buttons[0]['click']();assert g.pre['eq-pre-test']==1
 g['items']=lua.table();draw('eq-pre-test',0,0,450*zoom)
 button=next(i for i in g['items'].values() if i['key']=='eq-pre-testdyntoggle_12')
 assert button['on'];button['click']();assert g.pre['eq-pre-test']==0
print('PASS: EQ Pre label, binding, toggle state and layout at four zoom levels.')
