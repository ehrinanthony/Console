"""Independent diode-OR + AC-coupling transient validation in ngspice."""
from compressor_spice import netlist,run,Spice,np,VCA_DB_PER_V,ATTACK_R,RELEASE_R
from compressor_stereo import simulate_stereo
from compressor_diodes import source_table
from pathlib import Path
import re,json

def stereo_net(ratio,attack,release,frequency,right_gain,phase):
    original=netlist(ratio=ratio,attack=attack,release=release,frequency=frequency,duration=.15)
    lines=original.splitlines();out=[]
    # Duplicate each nonlinear detector, sharing attack/link and feedback CV.
    names={'input','n','x','out','a','b','c','d'}
    for line in lines:
        if line.startswith(('Brect','Eamp','D4 ','D5 ','D6 ','R38 ','R39 ','R40 ','R41 ','R42 ','R43 ','R44 ','R45 ','Dknee','Rswitch')):
            for ch in ('l','r'):
                words=line.split();words[0]+=ch
                if line.startswith('Brect'):
                    out.extend([f'Bvca{ch} vca{ch} 0 V=V(input{ch})*exp({VCA_DB_PER_V*np.log(10)/20}*V(cv))',f'Chp{ch} vca{ch} hp{ch} 6.8u',f'Rhp{ch} hp{ch} 0 10k',f'Brect{ch} 0 n{ch} I=abs(V(hp{ch}))*{33000/47000/20000}'])
                else:
                    out.append(' '.join([words[0]]+[w+ch if w in names else w for w in words[1:]]))
        elif line.startswith('Vin '):
            out.extend([f'Binl inputl 0 V=(time<.002?0:sin({2*np.pi*frequency}*(time-.002)))',f'Binr inputr 0 V=(time<.002?0:{right_gain}*sin({2*np.pi*frequency}*(time-.002)+{phase*np.pi/180}))'])
        elif line.startswith('.save'):out.append('.save time v(cv)')
        else:out.append(line)
    return '\n'.join(out)

if __name__=='__main__':
    s=Spice();rows=[];sr=192000;times=np.arange(round(.15*sr))/sr
    for ratio,attack,release,f,rg,phase in ((2,0,0,1000,1,0),(4,0,0,1000,1,90),(10,0,0,1000,.1,0),(4,5,4,1000,1,180),(4,0,0,30,1,0),(4,0,4,30,.5,70)):
        net=stereo_net(ratio,attack,release,f,rg,phase)
        t,cv=run(s,net);actual=-np.interp(times,t,cv)*VCA_DB_PER_V
        x=np.column_stack((np.sin(2*np.pi*f*(times-.002)),rg*np.sin(2*np.pi*f*(times-.002)+phase*np.pi/180)))
        x[times<.002]=0
        auto=release==4
        pred,res=simulate_stereo(x,sr,ATTACK_R[attack],91000 if auto else RELEASE_R[release],.47e-6,750000,6.8e-6 if auto else 0.,source_table(ratio,r43=1600000),vca=VCA_DB_PER_V,oversample=1)
        error=pred-actual
        row=dict(ratio=ratio,attack=attack,release=release,frequency=f,right_gain=rg,phase=phase,rmse_db=float(np.sqrt(np.mean(error**2))),max_error_db=float(abs(error).max()),solver_residual=res)
        rows.append(row);print(row,flush=True)
    Path(__file__).with_name('stereo-detector-spice-validation.json').write_text(json.dumps(rows,indent=2))
