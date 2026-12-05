"""Independent nonlinear SPICE model of the 82E26 detector and 82E27 timing.

Matched D4/D6 are retained explicitly. The full-wave input is idealized and
the sidechain VCA uses the datasheet exponential gain law. Audio is omitted.
"""
from spice_reference import Spice,ct,np
from compressor_reference import ATTACK_R,RELEASE_R,VCA_DB_PER_V
from pathlib import Path

def netlist(ratio=4,attack=0,release=0,amplitude=1,frequency=1000,duration=.5,scale=1.,diode_n=1.75,diode_is=2.52e-9):
    selected={2:'b',4:'a',10:'c'}[ratio]
    lines=['82E26 detector / 82E27 timing reference',
      'Vminus vm 0 -12','Vplus vp 0 12',
      f'Vin input 0 SIN(0 {amplitude} {frequency})',
      f'Brect 0 n I=abs(V(input))*{scale*33000/47000/20000}*exp({VCA_DB_PER_V*np.log(10)/20}*V(cv))',
      'Eamp out 0 0 n 1e7',
      'D4 x out diode','D5 out n diode','D6 link out diode',
      'R38 n x 1meg','R39 x a 510k','R40 x b 270k','R41 x d 68k',
      'R42 c vm 1.2meg','R43 a vm 1.6meg','R44 b vm 3.9meg','R45 d vp 620k',
      'Dknee b d diode',f'Rswitch {selected} n .001',
      f'Rattack link timing {ATTACK_R[attack]}','Rleak timing 0 3.3meg',
      # Normalize the 100R/1559R output divider into unity-gain LP control.
      'Ecv cvsource 0 timing 0 1','Rcv cvsource cv 93.97','Ccv cv 0 100n',
      f'.model diode D(Is={diode_is} N={diode_n})',
      '.options reltol=1e-6 abstol=1e-12 vntol=1e-8 method=gear',
      f'.tran 0.00001 {duration} 0 0.000002',
      '.save time v(timing) v(cv) v(x) v(out) v(link) v(n) i(Vin) @D4[id] @D6[id]']
    if release==4:lines+=['Cfast timing middle .47u','Rfast timing middle 91k','Cslow middle 0 6.8u','Rslow middle 0 750k']
    else:lines+=['Ctiming timing 0 .47u',f'Rrelease timing 0 {RELEASE_R[release]}']
    return '\n'.join(lines+['.end'])

def run(spice,net):
    spice.dll.ngSpice_Command(b'destroy all');spice.messages=[]
    lines=net.splitlines();strings=(ct.c_char_p*(len(lines)+1))(*[s.encode() for s in lines],None)
    assert spice.dll.ngSpice_Circ(strings)==0,spice.messages
    assert spice.dll.ngSpice_Command(b'run')==0,spice.messages
    return spice.vector('time'),spice.vector('cv')

if __name__=='__main__':
    s=Spice();net=netlist(duration=.1)
    Path(__file__).with_name('compressor-reference.cir').write_text(net)
    t,cv=run(s,net)
    print('Samples',len(t),'mean GR',float(np.mean(-cv[t>.08]*VCA_DB_PER_V)))
    print('Final diode currents',s.vector('@d4[id]')[-1],s.vector('@d6[id]')[-1])
