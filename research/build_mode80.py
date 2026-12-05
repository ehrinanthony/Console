"""Connect the existing 8024 EQ and 2254 dynamics to Mode 80's stable ABI."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
FX = ROOT / 'Package/Effects'


def build():
    eq = (FX / 'Ehrin Classics/8024-EQ.jsfx').read_text()
    sections = dict(zip(*(lambda x: (x[1::2], x[2::2]))(re.split(r'^@(\w+)\s*\n', eq, flags=re.M))))
    for kind in ('channel', 'sub'):
        target = FX / f'Ehrin/console80_{kind}.jsfx'
        header = target.read_text().split('@init')[0]
        header = header.replace(' (DSP Pending)', '').replace(' (Pending)', '')
        header = re.sub(r'// Intentional[^\n]*', '// 8024 EQ/transformer with the original Mode 80 parameter order.', header)
        mapping = {1:'slider6', 2:'slider7', 3:'slider4', 4:'slider5', 5:'slider3',
                   6:'slider8', 7:'slider9', 8:'slider10', 9:'slider1',
                   10:'slider2' if kind == 'channel' else '0', 11:'0', 64:'0'}
        body = {k:re.sub(r'\bslider(\d+)\b', lambda m:mapping[int(m[1])], v) for k,v in sections.items()}
        body['init'] += '\npdc_delay=0; slider16=0;\n'
        if kind == 'sub':
            # Separate scalar state avoids the EQ's coefficient/state memory banks.
            body['init'] += '''
// Stereo-linked 2254 feedback detector. Threshold is dBu, 0 dBFS = +22 dBu.
c_smooth=1-exp(-1/(.005*srate)); c_slow=1-exp(-1/(1.5*srate));
c_wet=slider15; c_makeup=10^(slider12/20); c_trim=10^(slider2/20);
c_last=1; ext_gr_meter=0;
'''
            body['slider'] += '''
c_ratio=slider13<.5 ? 1.5 : slider13<1.5 ? 2 : slider13<2.5 ? 3 : slider13<3.5 ? 4 : 6;
c_ms=slider14<.5 ? 400 : slider14<1.5 ? 800 : slider14<2.5 ? 1500 : 100;
c_auto=slider14>2.5; c_threshold=slider11-22;
c_attack=1-exp(-1000/(srate*5)); c_release=1-exp(-1000/(srate*c_ms));
c_makeup_target=10^(slider12/20); c_trim_target=10^(slider2/20);
'''
            body['block'] += '''
slider16=-20*log10(max(.0000000001,1+c_wet*(c_last-1)));
ext_gr_meter=-slider16;
'''
            body['sample'] += '''
c_wet+=c_smooth*(slider15-c_wet);
c_makeup+=c_smooth*(c_makeup_target-c_makeup);
c_trim+=c_smooth*(c_trim_target-c_trim);
c_peak=max(abs(spl0),abs(spl1))*c_last;
c_level=20*log10(max(.0000000001,c_peak));
c_over=c_level-c_threshold;
abs(c_over)<3 ? c_over=(c_over+3)^2/12 : c_over=max(c_over,0);
c_target=c_over*(c_ratio-1);
c_memory+=c_slow*(c_reduction-c_memory);
c_recovery=c_auto ? c_release/(1+.5*min(30,c_memory)) : c_release;
c_speed=min(c_target>c_reduction ? c_attack : c_recovery,1/c_ratio);
c_reduction+=c_speed*(c_target-c_reduction);
c_last=10^(-min(160,c_reduction)/20);
// Comp Out bypasses makeup as well as gain reduction; trim always applies.
c_gain=(1+c_wet*(c_last*c_makeup-1))*c_trim;
spl0*=c_gain; spl1*=c_gain;
'''
        target.write_text(header + ''.join('@'+k+'\n'+body[k] for k in ('init','slider','block','sample')), encoding='utf-8')


if __name__ == '__main__':
    build()
