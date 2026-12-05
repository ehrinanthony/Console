"""Independent ngspice checks with TI's 1989 NE5534 macromodel.
LTspice batch launch timed out here; the same circuit files are retained for it.
The full component model is a reference, not a hardware measurement.
"""
from model import HERE,RESEARCH,np,signal,optimize
from spice_reference import Spice,ct
import json

MODEL=(HERE/'sources/NE5534.301').read_text(errors='replace').replace('\x1a','')
# Algebraically identical linear POLY sources, avoiding external XSPICE code
# model libraries. All original device values remain unchanged.
MODEL=MODEL.replace('EGND 99  0 POLY(2) (3,0) (4,0) 0 .5 .5','BEGND 99 0 V=.5*V(3)+.5*V(4)')
MODEL=MODEL.replace('FB    7 99 POLY(5) VB VC VE VLP VLN 0 2.893E6 -3E6 3E6 3E6 -3E6','BFB 7 99 I=2.893E6*I(VB)-3E6*I(VC)+3E6*I(VE)+3E6*I(VLP)-3E6*I(VLN)')

def run(lines,analysis,vecs):
    s=Spice()
    lines=lines+MODEL.splitlines()+[analysis,'.end']
    args=(ct.c_char_p*(len(lines)+1))(*[x.encode() for x in lines],None)
    assert s.dll.ngSpice_Circ(args)==0,s.messages
    assert s.dll.ngSpice_Command(b'run')==0,s.messages
    result={v:s.vector(v) for v in vecs}
    s.dll.ngSpice_Command(b'destroy all')
    return result

def circuit(amp=1,f=1000,dc=False):
    # Minimum mic gain: transformer ~20dB plus ~0dB amplification.
    # C3/C4/C54 are shorted for the DC MIDBAND transfer study only.
    # HF compensations and actual feedback resistors remain in both studies.
    lines=['SSL 82E01 two-amplifier minimum gain reference',
      'Vpos vp 0 18','Vneg vn 0 -18',
      'Vin sec 0 0' if dc else f'Vin sec 0 sin(0 {amp} {f})',
      'R7 sec 0 150k','R9 inv1 gnd3 619','R10 inv1 mid 10k','R11 mid out1 10k',
      'Rpot1 inv1 wiper .1','Rpot2 wiper pot2 9999.9','R69 pot2 inv2 619',
      'R71 inv2 out2 10.7k','C56 inv2 out2 100p','R70 plus2 0 5.11k',
      'X1 sec inv1 vp vn out1 cc1a cc1b NE5534','C58 cc1a cc1b 22p',
      'X9 plus2 inv2 vp vn out2 cc9a cc9b NE5534','C57 cc9a cc9b 22p',
      'R12 out1 wiper 100k','R73 wiper vn 1meg','R66 out2 out 100','Rload out 0 100k']
    lines+=['Rg3 gnd3 0 .001','Rmid mid 0 .001','Rcouple out1 wiper .001'] if dc else ['C3 gnd3 0 100u','C4 mid 0 100u','C54 out1 wiper 220u']
    return lines

def main():
    lines=circuit(dc=True)
    (HERE/'tests/82E01-amplifier-dc.cir').write_text('\n'.join(lines+MODEL.splitlines()+['.dc Vin -25 25 .02','.end']))
    out=run(lines,'.dc Vin -25 25 .02',['v(sec)','v(out)'])
    x=out['v(sec)'];y=-out['v(out)'];offset=float(np.interp(0,x,y));y-=offset
    # Soft corner with finite asymptotic rail. Fit separate positive/negative
    # headroom, retaining the macro-model's small measured asymmetry.
    gain=float(np.polyfit(x[abs(x)<2],y[abs(x)<2],1)[0])
    def transfer(v,up,dn,width):
        rail=np.where(v>=0,up,dn)
        a=abs(gain*v);t=np.clip(a-(rail-width),0,2*width)
        return np.sign(v)*np.where(a<rail-width,a,rail-width+t-t*t/(4*width))
    # Beyond the power rails the macro-model reverses phase. That is outside
    # its valid input/common-mode range, not a reliable musical clipping target.
    valid=abs(x)<=18
    fit=optimize.least_squares(lambda p:transfer(x[valid],*p)-y[valid],[15.9,15.9,.1],bounds=([14,14,.001],[18,18,2]))
    result={'source':'SSL 82E01 schematic + TI SLOJ049 NE5534 macro-model (1989)',
      'simulator':'ngspice shared library from installed KiCad; LTspice launch timed out',
      'configuration':'minimum mic gain, +/-18V, 22pF op-amp compensation; DC study shorts coupling capacitors',
      'gain':gain,'positive_rail_v':float(fit.x[0]),'negative_rail_v':float(fit.x[1]),'knee_width_v':float(fit.x[2]),
      'dc_fit_domain_v':[-18,18], 'outside_fit_domain':'Stable rail limiting; no attempted reproduction of macro-model phase inversion outside supply rails.',
      'dc_fit_max_error_v':float(max(abs(transfer(x[valid],*fit.x)-y[valid]))), 'dc_fit_rms_error_v':float(np.sqrt(np.mean((transfer(x[valid],*fit.x)-y[valid])**2))),
      'removed_dc_offset_v':offset,'scope':'DC transfer fit. Does not establish hardware slew/recovery or core accuracy.'}
    np.savez(HERE/'results/amplifier-dc.npz',x=x,y=y,fit=transfer(x,*fit.x))
    saved=HERE/'results/amplifier-spice.json'
    rows=json.loads(saved.read_text()).get('transient_small_signal',[]) if saved.exists() else []
    for f in ([] if len(rows)==4 else [20,1000,10000,20000]):
        lines=circuit(1,f)
        (HERE/f'tests/82E01-amplifier-{f}Hz.cir').write_text('\n'.join(lines+MODEL.splitlines()+[f'.tran .2u .1 .05 .2u','.end']))
        d=run(lines,'.tran .2u .1 .05 .2u',['time','v(sec)','v(out)'])
        t=d['time'];sel=t>.075
        mat=np.column_stack([np.sin(2*np.pi*f*t[sel]),np.cos(2*np.pi*f*t[sel]),np.ones(sum(sel))])
        coeff=np.linalg.lstsq(mat,-d['v(out)'][sel],rcond=None)[0]
        rows.append(dict(frequency=f,gain_db=float(20*np.log10(np.linalg.norm(coeff[:2]))),phase_degrees=float(np.degrees(np.arctan2(coeff[1],coeff[0])))))
    result['transient_small_signal']=rows
    (HERE/'results/amplifier-spice.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))

if __name__=='__main__':main()
