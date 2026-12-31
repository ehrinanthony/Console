"""Bind the rack panel artwork to the actual JSFX slider numbers."""
import json,re
from pathlib import Path
here=Path(__file__).parent
layouts=json.loads((here/'layout.json').read_text())
common=(here/'controls.eel').read_text(encoding='utf8')
types=['dial','button','horizontal','vertical','model','ratio','leds']

def panel(key,src,meter):
    info=layouts[key]
    params={}
    for n,v,s,label in re.findall(r'^slider(\d+):([^<]+)<([^>]+)>(.*)$',src,re.M):
        if label.startswith('-'):continue
        spec,_,opts=s.partition('{')
        lo,hi,step=spec.rstrip(',').split(',')[:3]
        params[int(n)]=(lo,hi,step,v,label,opts.rstrip('}').split(',') if opts else [])
    assert list(params)==info['indices'],(key,list(params),info['indices'])
    # Hide only the host's generic widgets. IDs, ranges and automation are unchanged.
    src=re.sub(r'^(slider\d+:[^<\n]+<[^>\n]+>)(?!-)',r'\1-',src,flags=re.M)
    src=src.replace('@init',f'options:want_all_kb\nimport console_entry.jsfx-inc\nfilename:0,{key}.png\n@init',1)
    if key=='custom_eq_550':
        src=re.sub(r'!visibility_ready \|\| visible_module!=slider1 \? \(.*?\n\);','',src,flags=re.S)
    src,_,warning=src.partition('@gfx')
    a=info['plates'][0]
    w,h=a['w'],a['h']
    scale=min(1,1100/w,720/h)
    controls=common
    if key in ('custom_eq_560','custom_eq_nvelope','custom_eq_UV'):
        # Keep the raw automation in Hz or dB while changing the physical travel.
        controls=controls.replace('cp_raw=min(hi,max(lo,cp_raw+delta*(hi-lo)*(cp_fine?0.15:1)));',
            """delta*=cp_fine?0.15:1;
      kind==7 ? cp_raw=min(hi,max(lo,cp_raw*exp(delta*log(hi/lo)))) :
      kind==8 ? (
        amount=sign(cp_raw)*(abs(cp_raw)<=4 ? abs(cp_raw)/16 : 0.25+(abs(cp_raw)-4)/32)+delta;
        cp_raw=sign(amount)*min(12,abs(amount)<=0.25 ? abs(amount)*16 : 4+(abs(amount)-0.25)*32);
      ) : cp_raw=min(hi,max(lo,cp_raw+delta*(hi-lo)));""").replace('delta=kind==2 ?', 'delta=(kind==2 || kind==8) ?')
        controls=controls.replace('min(1,max(0,(slider(n)-lo)/(hi-lo)))',
            """kind==7 ? log(max(lo,slider(n))/lo)/log(hi/lo) :
  kind==8 ? 0.5+sign(slider(n))*(abs(slider(n))<=4 ? abs(slider(n))/16 : 0.25+(abs(slider(n))-4)/32) :
  min(1,max(0,(slider(n)-lo)/(hi-lo)))""")
    code=[src.rstrip(),f'@gfx {round(w*scale)} {round(h*scale)+25}',f'cp_width={w}; cp_height={h};',controls]
    add=code.append
    add('cp_iw>0 ? (')
    for index,plate in enumerate(info['plates']):
        if len(info['plates'])==2:add('slider1<.5 ? (' if not index else ') : (')
        add(f"gfx_blit(0,1,0,0,{plate['top']},{w},{h},cp_x,cp_y,{w}*cp_scale,{h}*cp_scale);")
        for p in plate['parts']:
            n,x,y,r,k=[p[i] for i in ('n','x','y','r','type')]
            rx,ry={'horizontal':(r+10,16),'vertical':(28,r+30),'button':(r,18),
                   'ratio':(r,86),'leds':(r,16),'model':(r,28)}.get(k,(r,r))
            add(f'cp_hit({n},{x},{y},{rx},{ry});')
        for p in plate['parts']:
            n,x,y,r,k=[p[i] for i in ('n','x','y','r','type')]
            lo,hi,step,v,label,opts=params[n]
            kind=types.index(k)
            if key=='custom_eq_560':kind=8
            if key=='custom_eq_nvelope' and n in (2,4) or key=='custom_eq_UV' and n in (5,9):kind=7
            add(f'cp_f=cp_control({n},{kind},{lo},{hi},{step},{v},{x},{y},{r});')
            if 'sx' in p:
                sx,sy,sw,sh,c=[p[i] for i in ('sx','sy','sw','sh','count')]
                angle='0'
                if k=='dial':angle='(cp_f-.5)*4.65'
                if k=='button':sx=f'{sx}+floor(cp_f*{c-1}+.5)*{sw+4}'
                if k=='horizontal':x=f'{x}+(cp_f-.5)*{2*r}'
                if k=='vertical':
                    add(f'cp_fader({x},{n});')
                    y=f'{y}-(cp_f-.5)*{2*r}'
                add(f'cp_tile({sx},{sy},{sw},{sh},{x},{y},{angle});')
            if k=='ratio':
                for i in range(4):add(f'slider5=={3-i} || slider5==4 ? (gfx_set(1,.7,.28,1);cp_dot(749,{65+43*i},5));')
            if k=='leds':add('gfx_set(1,.3,.17,1);cp_dot(220+24*slider5,60,5);')
        for j,m in enumerate(plate['meters']):
            db={'custom_comp_1973':'max(slider23,max(slider24,slider25))','custom_comp_Shadow':f'slider{12+j}',
                'custom_comp_160':'slider4==2?slider5:slider4==0?-slider6:-slider7',
                'custom_comp_CL_1B':'slider7==1?slider8:slider7==0?-slider9:-slider10'}.get(key,f'slider{meter}')
            assert db!='slider0',key
            add(f"cp_meter({m['x']},{m['y']},{m['w']},{m['h']},{db});")
        for j,b in enumerate(plate['bars']):
            idx=12 if key=='custom_filters_Gate_Exp' else meter+j
            add(f"cp_bar({b['x']},{b['y']},{b['n']},{b['pitch']},{int(b['vertical'])},slider{idx});")
        if key=='custom_comp_G-Bus':
            add('cp_angle=1.55*min(1,slider23/20)-.775;gfx_set(.9,.9,.9,1);cp_line(233+72*tan(cp_angle),224,233+168*sin(cp_angle),296-168*cos(cp_angle));')
    if len(info['plates'])==2:add(');')
    add('cp_hover && !ce_edit ? cp_pin=cp_hover; cp_read=cp_active?cp_active:cp_pin; gfx_setfont(1,"Arial",14);gfx_set(.89,.9,.9,1);gfx_x=10;gfx_y=gfx_h-20;')
    add('!cp_read ? gfx_drawstr("Shift: Fine    /    Double-Click Knob Or Fader To Reset, Value To Edit");')
    for n,(_,_,_,_,label,opts) in params.items():
        title=label.replace('"',"'").replace('%','%%')
        add(f'cp_read=={n} ? (')
        if opts:
            add(f'gfx_drawstr("{title}    ");')
            for j,opt in enumerate(opts):
                add(f'slider{n}=={j+float(params[n][0])} ? gfx_drawstr("{opt.strip()}");')
        elif key=='custom_eq_UV' and n in (3,7):
            add(f'gfx_printf("{title}    %.2f",slider{n}*(1+slider{n+3}));')
        else:add(f'gfx_printf("{title}    %.2f",slider{n});')
        factor=f'(1+slider{n+3})' if key=='custom_eq_UV' and n in (3,7) else '1'
        lo,hi,step=params[n][:3]
        if opts:
            add('ce_found=0;')
            for j,opt in enumerate(opts):
                add(f'ce_option({n},{j+float(lo)},"{opt.strip()}");')
        add(f'ce_field({n},{n},8,gfx_h-24,min(gfx_w-8,max(100,gfx_x)),24,{lo},{hi},{step},{factor},{int(bool(opts))});')
        add(');')
    add('ce_end();')
    if warning:add(warning.split('\n',1)[1])
    add(') : (gfx_set(1,.7,.4,1);gfx_x=10;gfx_y=10;gfx_drawstr("Panel Missing - Reinstall Console");')
    for n in params:add(f'!cp_fallback ? slider_show(slider{n},1);')
    add('cp_fallback=1;);')
    return '\n'.join(code)+'\n'
