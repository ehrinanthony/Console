"""Generate the standalone REAPER editor from each processor's visible slider ABI."""
from pathlib import Path
import math, re, json

ROOT=Path(__file__).resolve().parents[1]
FX=ROOT/'Package/Effects'
MARK='// Console standalone editor (tools/fx_windows.py)'
IMPORT='import console_face.jsfx-inc\n'
WARNING='!lookup_ready ? (gfx_set(1,.3,.2);gfx_x=8;gfx_y=18;gfx_drawstr("Missing Console Detector Table. Reinstall Console."););'
SLIDER=re.compile(r'^slider(\d+):([^<\n]+)<([^>\n]+)>(.*)$',re.M)


def raw(source):
    """Recover the source exactly for DSP generation and reference tests."""
    if MARK not in source:
        return source
    s,tail=source.split(MARK,1)
    s=s.replace(IMPORT,'',1)
    if WARNING in tail:
        s+='@gfx 420 54\n'+WARNING+'\n'
    return s


def family(name):
    for pattern,colors in [
        ('Exciter|204',('392f2a','ffb760','9c4824')),
        ('LA-2A|670|\b176|CL 1B|610|Vari-Mu',('51453d','f4d79f','181919')),
        ('1176|Stressor|160|G-Bus',('303336','f6d87e','171819')),
        ('550|2448|2500|ISA',('233653','ffce71','1457a8')),
        ('33609|2254|1073|8024|9146',('364552','f2d896','963b30')),
        ('A-Range|Abbey|TG12413|ATB',('503c41','f0c688','682a33')),
        ('Pink|Black|Brown|4000',('3d4547','a8dfc9','275c64')),
        ('Shadow|SMC|1973|Alpha',('253634','d7df9c','1b2224')),
    ]:
        if re.search(pattern,name,re.I):
            return colors
    return '323234','efbf81','373839'


def render(source):
    if source.startswith('desc:Console EQ - 901 II '):
        return source
    s=raw(source)
    title=re.search(r'^desc:(.*)$',s,re.M)[1].strip()
    group='Studio'
    match=re.match(r'Console Custom (\w+) - (.*)',title)
    if match:
        group={'Comp':'Dynamics','Eq':'EQ','Gain':'Preamp','Filters':'Filters'}[match[1]]
        title=match[2]
    else:
        title=re.sub(r'^(Console Lab - |Console - |Console |Ehrin )','',title)
    plate,accent,cap=family(title)
    controls=[]
    meters=[]
    for ns,default,spec,label in SLIDER.findall(s):
        label=label.strip()
        if label.startswith('-'):
            if re.search('GR|Reduction',label):
                meters.append(ns)
            continue
        limits,_,enum=spec.partition('{')
        lo,hi,step=limits.rstrip(',').split(',')
        assert float(hi)>float(lo) and float(step)>0,(title,spec)
        opts=[opt.strip() for opt in enum.rstrip('}').split(',')] if enum else []
        opts=[re.sub(r'\b[a-z]',lambda m:m[0].upper(),v) if re.fullmatch('[a-zA-Z ]+',v) else v for v in opts]
        if opts:
            assert len(opts)==round((float(hi)-float(lo))/float(step))+1,(title,spec)
        label=re.sub(r'\b[a-z]',lambda m:m[0].upper(),label.split(' (')[0]) + (' ('+label.split(' (',1)[1] if ' (' in label else '')
        controls.append((ns,label,lo,hi,step,default,'|'.join(opts)))
    assert controls and len(controls)+sum(t[3].startswith('-') for t in SLIDER.findall(s))==len(re.findall(r'^slider\d+:',s,re.M))
    wide=title=='Exciter'
    cols=3 if wide else min(6,max(2,len(controls) if len(controls)<7 else math.ceil(min(12,len(controls))/2)))
    rows=min(2,math.ceil(len(controls)/cols))
    pages=math.ceil(len(controls)/(cols*rows))
    # Keep the same parameter order in the host while grouping related controls.
    multiband=title in ('SMC 2BM','1973')
    api=title in ('550A','550B')
    if multiband:
        cols,rows,pages=(7 if title=='SMC 2BM' else 6),2,3
    if api:
        cols,rows,pages=(3 if title=='550A' else 4),3,1
    width=max(480,cols*127+48)
    pitch=152 if cols<=3 else 133
    start=76+(65 if meters else 0)
    if wide: pitch=184
    opto=title=='LA-2A'
    if opto: width=650
    height=315 if opto else start+rows*pitch+39
    out=[MARK,f'@gfx {width} {height}',f'cf_begin({width},{height},{json.dumps(title)},{json.dumps(group)},0x{plate},0x{accent},{pages});']
    if meters:
        for i,n in enumerate(meters):
            label=({2:['Optical','Discrete'],3:['Low','Mid','High']}.get(len(meters),['GR']*len(meters)))[i]
            out.append(f'cf_meter({width*(i+.5)/len(meters):.1f},72,{min(230 if opto else 300,width//len(meters)-48)},slider{n},"{label}  dB");')
    if api:
        for j in range(1,cols):
            out.append(f'cf_box({24+j*(width-48)/cols},78,1,{height-129},0x101d2d);')
    if wide:
        for j,heading in enumerate(['BIG BOTTOM','AURAL EXCITER']):
            out.append(f'cf_text("{heading}",{width/2},{start+j*pitch+3},{width-50},14,cf_accent);')
    for i,(n,label,lo,hi,step,default,options) in enumerate(controls):
        page=i//(cols*rows)
        row=(i//cols)%rows
        count=min(cols,len(controls)-(i//cols)*cols)
        cell=(width-48)/cols
        cx=width*.5+(i%cols-(count-1)/2)*cell
        cy=start+row*pitch+pitch*.5+(9 if wide else 0)
        color='202122' if wide and 'Tune' not in label else cap
        condition=f'cf_page=={page}'
        if multiband:
            common,band=(5,7) if title=='SMC 2BM' else (6,5)
            if i<common:
                condition='1'
                cx=width/2+(i-(common-1)/2)*cell
                cy=start+pitch*.5
            else:
                condition=f'cf_page=={(i-common)//band}'
                cx=width/2+((i-common)%band-(band-1)/2)*cell
                cy=start+pitch*1.5
        if api:
            pos=([(0,0),(0,1),(0,2),(1,0),(1,1),(2,0),(2,1),(2,2),(1,2)] if title=='550A'
                 else [(0,0),(0,1),(0,2),(1,0),(1,1),(2,0),(2,1),(3,0),(3,1),(3,2)])[i]
            cx=24+(pos[0]+.5)*cell
            cy=start+(pos[1]+.5)*pitch
        if opto:
            cx,cy=[(118,169),(532,169),(325,204)][i]
            cell=172
        if title in ('550A','550B'):label=label.removeprefix(title+' ')
        if wide:label=label.replace('Big Bottom ','').replace('Exciter ','')
        if '550' in title and 'Frequency' in label:color='888681'
        out.append(f'slider_show(slider{n},0);')
        out.append(f'{condition} ? cf_knob({n},{cx:.2f},{cy:.2f},{cell:.2f},{53 if opto and i<2 else 35 if cols<=3 else 27},{json.dumps(label)},{lo},{hi},{step},{default},{json.dumps(options)},0x{color});')
    out.append('cf_end();')
    if '@gfx' in s:
        assert s.split('@gfx')[1].strip()=='420 54\n'+WARNING
        s=s.split('@gfx')[0]
        out.append(WARNING)
    return s.replace('@init\n',IMPORT+'@init\n',1).rstrip()+'\n'+'\n'.join(out)+'\n'


def build():
    template=Path(__file__).with_name('console_face.jsfx-inc').read_bytes()
    files=list(FX.rglob('*.jsfx'))
    for directory in {p.parent for p in files}:
        (directory/'console_face.jsfx-inc').write_bytes(template)
    for path in files:
        data=path.read_bytes()
        src=data.decode('utf8').replace('\r\n','\n')
        output=render(src)
        assert raw(output).rstrip()==raw(src).rstrip() and render(output)==output,path
        path.write_bytes(output.replace('\n','\r\n' if b'\r\n' in data else '\n').encode('utf8'))
    print(f'Generated {len(files)} standalone editors')


if __name__=='__main__':
    build()
