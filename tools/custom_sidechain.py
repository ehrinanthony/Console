"""Add a private stereo detector path without changing existing slider IDs."""
import re


def route(s, key, slot):
    if slot not in ('comp','filters'):
        return s, None
    existing = re.search(r'^slider(\d+):.*-Console detector pair offset',s,re.M)
    if existing:
        return s, int(existing[1])
    # As in the 4000 strip, dynamic pins follow the track channel count.
    s = re.sub(r'^(?:in|out)_pin:.*\n','',s,flags=re.M)
    n = max(map(int,re.findall(r'^slider(\d+):',s,re.M)))+1
    assert n<=64
    s=s.replace('@init',f'slider{n}:0<0,126,1>-Console detector pair offset\n@init',1)
    sample=f'''@sample
key_pair=slider{n};
key_on=key_pair>=2 && key_pair+1<num_ch;
'''
    if slot=='filters':
        tap='key_on ? (spl(key_pair)=spl0; spl(key_pair+1)=spl1;);\n'
        if key=='custom_filters_Gate_Exp':
            # The key precedes gate gain. The gate still acts on aligned program audio.
            s=s.replace('gate_peak=max(',tap+'gate_peak=max(',1)
            s=s.replace('spl0=(spl0+route_mix','key_on || key_pair==1 ? (spl0=dry_l;spl1=dry_r;);\nspl0=(spl0+route_mix')
            assert tap in s and 'spl0=dry_l' in s
        else:
            sample+='program_l=spl0; program_r=spl1;\n'
            s+='\n'+tap+'key_on || key_pair==1 ? (spl0=program_l; spl1=program_r;);\n'
    else:
        sample+='''key_l=spl0; key_r=spl1;
key_on ? (
 key_l=spl(key_pair); key_r=spl(key_pair+1);
 spl(key_pair)=0; spl(key_pair+1)=0;
);
'''
        s=detector(s,key.removeprefix('custom_comp_'))
    return s.replace('@sample\n',sample,1),n


def detector(s, model):
    """Keep each original gain element and substitute only its sensing signal."""
    def edit(old,new):
        nonlocal s
        assert old in s,(model,old)
        s=s.replace(old,new,1)

    def sense(start,end,left='key_l',right='key_r'):
        a=s.index(start,s.index('@sample'))
        b=s.index(end,a)
        part=s[a:b]
        edit(part,re.sub(r'\b[lr]\b',lambda m:left if m[0]=='l' else right,part))

    if model in ('130','176','2254','2500','9146'):
        edit('l=spl0*input_gain; r=spl1*input_gain;', 'l=key_l*input_gain; r=key_r*input_gain;')
        edit('spl0=l*mix_gain','spl0=spl0*input_gain*mix_gain')
        edit('spl1=r*mix_gain','spl1=spl1*input_gain*mix_gain')
    elif model in ('1176','LA-2A','Abbey'):
        # Each 1176 sense amp needs its own coupling capacitor state.
        left,right={'1176':('pre(fet(key_l*inputGain,104))','pre(fet(key_r*inputGain,124))'),
                    'LA-2A':('key_l*scale','key_r*scale'),'Abbey':('key_l','key_r')}[model]
        edit('max(abs(l),abs(r))',f'(key_on ? max(abs({left}),abs({right})) : max(abs(l),abs(r)))')
    elif model=='160':
        edit('q=.5*(l*l+r*r);','''sense_l=key_on ? stage(key_l*volts,inputRail) : l;
sense_r=key_on ? stage(key_r*volts,inputRail) : r;
q=.5*(sense_l*sense_l+sense_r*sense_r);''')
    elif model=='Stressor':
        edit('mono && abs(spl0-spl1)>0','mono && (abs(spl0-spl1)>0 || abs(key_l-key_r)>0)')
        sense('  filtered ? (','  // Rectifier','sense_l','sense_r')
        edit('  filtered ? (','''  sense_l=key_on ? keyL.inputAmp(key_l*ig) : l;
  !mono ? sense_r=key_on ? keyR.inputAmp(key_r*ig) : r;
  filtered ? (''')
    elif model=='737':
        sense('sl=slider29',';', 'key_l','key_r')
        sense('sr=slider29',';', 'key_l','key_r')
    elif model in ('33609___C','CL_1B','Shadow','Compactor'):
        for line in s.splitlines():
            if ('detect(' in line or 'fl=lp(20,spl0' in line or 'env=max(peak,' in line) and 'function' not in line:
                keyed=line.replace('spl0','key_l').replace('spl1','key_r').replace('env=max(peak,','env=max(max(abs(key_l),abs(key_r)),')
                if 'discdb=' in line:
                    keyed=re.sub(r'\b([lr])\b',r'(key_\1*og)',line)
                if keyed!=line: edit(line,keyed)
    elif model in ('TG12413','Variable_Mu','670','Alpha'):
        # Feed the same trim and stereo matrix to the detector and program.
        line=next(line for line in s.splitlines() if 'l=' in line and 'spl0' in line and 'r=' in line)
        pair=line[line.index('l='):]
        keyed=re.sub(r'\b([lr])\b',r'sense_\1',pair.replace('spl0','key_l').replace('spl1','key_r'))
        edit(line,line+'\n'+keyed)
        if model=='670':
            matrix=next(line for line in s.splitlines() if 'a=slider4?' in line)
            edit(matrix,matrix+'\n'+re.sub(r'\b([lrab])\b',r'sense_\1',matrix))
            edit('detect(21,a,b)','detect(21,sense_a,sense_b)')
        else:
            sense('fl=lp(2',';', 'sense_l','sense_r')
            sense('fr=lp(2',';', 'sense_l','sense_r')
            sense('detect(2',';', 'sense_l','sense_r')
    elif model in ('1973','SMC_2BM'):
        # Split the key independently of the audible crossover.
        a=s.index('l0=lp(82,');b=s.index('db0=detect(',a)
        split=s[a:s.index(';',s.index('r1=spl1',a))+1]
        keyed=split.replace('spl0','key_l').replace('spl1','key_r')
        for i in range(82,86): keyed=keyed.replace(f'lp({i},',f'lp({i+100},')
        if model=='SMC_2BM':
            keyed='''key_l=color(146,key_l-lp(152,key_l,coupling),0.322,0.009);
key_r=color(148,key_r-lp(153,key_r,coupling),0.322,0.009);
'''+keyed
        part=s[b:s.index(';',s.index('db2=detect(',b))+1]
        edit(part,re.sub(r'\b([lr][012])\b',r'key_\1',keyed+'\n'+part))
    elif model=='G-Bus':
        # Run the key through matching polyphase upsamplers at every active rate.
        a=s.index('sl=(spl0+');b=s.index('compmix=',a)
        core=s[a:b]
        edit(core,'sense_l=key_on?key_l:spl0;sense_r=key_on?key_r:spl1;\n'+core.replace('spl0','sense_l').replace('spl1','sense_r'))
        edit('memset(71000,0,8192);','memset(71000,0,8192);memset(90000,0,8192);')
        for line in s.splitlines():
            if 'os_up(spl0,' in line or 'spl0=7' in line and '[77' in line:
                path=re.sub(r'\b7\d{4}\b',lambda m:str(int(m[0])+19000) if int(m[0])>=71000 else m[0],line)
                edit(line,line+'\n key_on ? ('+path.strip().replace('spl0','key_l').replace('spl1','key_r')+');')
    else:
        raise ValueError(model)
    assert 'key_l' in s,model
    return s
