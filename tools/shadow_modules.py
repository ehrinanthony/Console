"""Build catalog entries from the editable, standalone JSFX sources."""
import json
import re

def entries(folder):
    studio = [
        ('gain','Clipper','1 2',0),
        ('filters','Stereo Width','1',2),
        ('filters','Mid/Side','1 2',3),
        ('comp','5-Band Comp','1 2 3 4 / '+' / '.join(' '.join(str(5+7*b+j) for j in range(7)) for b in range(5))+' / 51',50),
        ('comp','True Peak Limit','1 2 3 4',0),
    ]
    for slot, name, layout, detector in [
        ('filters','Sine Kick','1 4 5 8 / 2 3 6',7),
        ('eq','Smooth','1 2 3 4 / 5 6 7 8 / 9 10 11 12',0),
        ('comp','Transient Shaper','1 2',0),
        ('gain','Color','1 2 3',0),
        ('tape','Vintage Exciter','1 3 2 4',0),
        ('gain','Transformer Saturation','1 2 / 3 4',0),
        ('comp','De-Esser','1 2 / 3 4',5),
        ('eq','7-Band Parametric EQ',' / '.join(' '.join(str(i+j) for j in range(1,6)) for i in range(0,35,5))+' / 36 37',0)
    ] + studio:
        key='custom_'+slot+'_'+name.replace(' ','_').replace('/','_')
        visible=set(layout.split())-{'/'}
        source=(folder/(key+'.jsfx')).read_text(encoding='utf8')
        params=[]
        for n,default,spec in re.findall(r'^slider(\d+):([^<]+)<([^>]+)>',source,re.M):
            if n not in visible:
                continue
            limits,_,opts=spec.partition('{')
            lo,hi,step=limits.split(',')
            options=','.join(json.dumps(x) for x in opts.rstrip('}').split(',') if x)
            params.append(f'[{n}]={{lo={lo},hi={hi},step={step},default={default},options={{{options}}}}}')
        assert len(params)==len(layout.replace('/',' ').split())
        extra=f'detector={detector},' if detector else ''
        if (slot,name,layout,detector) in studio:
            extra+='studio=true,'
        yield key, f' {{{extra}slot="{slot}",name="{name}",id="{key}",layout="{layout}",meter=0,params={{'+','.join(params)+'}},'
