"""Keep Drums FX identities separate so bypass, edits and automation survive mode changes."""
from pathlib import Path
fx=Path(__file__).resolve().parents[1]/'Package/Effects'
def export(name,source,*changes):
    data=(fx/(source+'.jsfx')).read_text(encoding='utf8')
    data='desc:Console Ehrin '+name+'\n'+data.split('\n',1)[1]
    for old,new in changes:
        assert old in data,old
        data=data.replace(old,new)
    (fx/'Ehrin'/('drums_'+name.lower()+'.jsfx')).write_text(data,encoding='utf8',newline='\n')
# Apply the inverse of the same smoothed gain after the transformer so
# drive changes don't add a level step at the compressor input.
export('Gain','Ehrin Classics/80-Gain',
       ('@init\n','@init\n// Let REAPER suspend silent channels after the filter history settles.\next_tail_size=-1;\next_nodenorm=1;\n'),
       ('slider1:0<-24,24,.1>Input Gain (dB)','slider1:0<0,20,.1>Drive (dB)'),
       ('spl1+=wet*(magR.magnetize(spl1)-spl1);',
        'spl1+=wet*(magR.magnetize(spl1)-spl1);\n// Compensate drive before the next insert.\nspl0/=gain;spl1/=gain;'))
# Like drums_comp, drums_filters and drums_eq are maintained directly in
# Package/Effects/Ehrin. Regenerating them would discard their DSP optimizations.
export('Bus','Ehrin/sub_master',('Pink mode always','Drums always'),
       ('slider13:2','slider13:0'),('slider13=2','slider13=0'),('Sub-Master always uses the Pink circuit','Drums uses the Brown circuit'),
       ('slider13==2 && slider22','slider22'),('slider13==2 || compmix','slider22 || compmix'),('slider22:0','slider22:1'))
