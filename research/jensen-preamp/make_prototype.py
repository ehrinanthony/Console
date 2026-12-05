"""Write standalone JSFX sources; never installs or rebuilds Console."""
from model import HERE,np,signal,optimize
import json

def number(x):
    return np.format_float_positional(float(x),precision=17,trim='-')

def main():
    core=json.loads((HERE/'results/core-fit.json').read_text())
    amp=json.loads((HERE/'results/amplifier-spice.json').read_text())
    assert amp['dc_fit_max_error_v']<.2,'Amplifier fit must pass before source generation'
    p=core['parameters'];thresholds=core['stop_thresholds_mVs']
    # Fit the published transformer-only HF magnitude/phase anchors. The
    # entire low-frequency state model remains separate from this linear fit.
    def response(params,f):
        fp,q,fz=params;s=2j*np.pi*np.asarray(f);w=2*np.pi*fp
        return w*w*(1+s/(2*np.pi*fz))/(s*s+s*w/q+w*w)
    def residual(logp):
        params=np.exp(logp);h=response(params,[20000,55000,140000])
        return np.r_[(20*np.log10(abs(h))-[.1,.2,-3])/.15,(np.angle(h[0])*180/np.pi+5)/2]
    fit=optimize.least_squares(residual,np.log([110000,.65,120000]),bounds=(np.log([50000,.3,50000]),np.log([400000,2,1000000])))
    fp,q,fz=np.exp(fit.x)
    hf={'pole_hz':fp,'q':q,'zero_hz':fz,'predicted_gain_db':(20*np.log10(abs(response(np.exp(fit.x),[20000,55000,140000])))).tolist(),'phase_20k_degrees':float(np.angle(response(np.exp(fit.x),20000))*180/np.pi)}
    (HERE/'results/hf-fit.json').write_text(json.dumps(hf,indent=2))
    states=['flux','previous_e']+[f'z{i}' for i in range(9)]+['h1','h2','ax','ay','lastamp','dcx','dcy']
    # Storage lives in dedicated per-channel blocks so the same code is
    # independently exercised by the numeric EEL-subset test host.
    load='\n'.join(f'{s}=base[{i}];' for i,s in enumerate(states))
    save='\n'.join(f'base[{i}]={s};' for i,s in enumerate(states))
    loss=f'loss={number(p[0])}*next+{number(p[1])}*next*q2+{number(p[2])}*next*q2*q2;'
    deriv=f'deriv={number(p[0])}+{number(3*p[1])}*q2+{number(5*p[2])}*q2*q2;'
    hyst='\n'.join(f'v=z{i}+next-flux;loss+={number(p[3+i])}*max(-{number(t)},min({number(t)},v));abs(v)<{number(t)} ? deriv+={number(p[3+i])};' for i,t in enumerate(thresholds))
    final='\n'.join(f'z{i}=max(-{number(t)},min({number(t)},z{i}+next-flux));loss+={number(p[3+i])}*z{i};' for i,t in enumerate(thresholds))
    params=[]
    for factor in [2,4,8]:
        h=signal.firwin(32*factor+1,1/factor,window=('kaiser',8.6))
        h[abs(h)<1e-16]=0
        params.append((factor,h))
    setup='\n'.join(f'quality=={j} ? (factor={factor};ntaps={len(h)};\n'+ '\n'.join(f'coeff[{i}]={number(v)};' for i,v in enumerate(h))+'\n);' for j,(factor,h) in enumerate(params))
    # Unroll the polyphase coefficient accesses, omitting structural zeros.
    # Runtime inner loops still remain bounded and independent of host blocks.
    head=f'''desc:Console 4000 Jensen Input (Prototype)
// Early SSL 82E01 / vintage Jensen JE-115K-E approximation, 2026-12-05.
// Original DSP; transformer fit to Jensen 1977 data; amplifier fit to TI SPICE.
// Not a measured capture or certified clone. See included Read Me and report.
// Minimum hardware mic gain; -18 dBFS RMS = -20 dBu primary at Saturation 0.
// Drive/output use reciprocal gains. Saturation can still reduce loudness.
slider1:0<0,36,0.1>Saturation (dB)
slider2:1<0,1,1{{Out,In}}>Color
slider3:1<0,2,1{{Economy 2x,High 4x,Reference 8x}}>Processing Quality
slider4:0<-36,0,.1>-Automatic Output Trim (dB)
in_pin:Left
in_pin:Right
out_pin:Left
out_pin:Right
@init
coeff=0;inL=512;inR=640;downL=1024;downR=1536;
stateL=2048;stateR=2112;dryL=2200;dryR=2300;
function setup() local(k,w,d) (
 quality=floor(max(0,min(2,slider3))+.5);
 {setup}
 irate=srate*factor;dt=.5/irate;
 // Flux state, in millivolt-seconds; 150 ohm source / 150k secondary load.
 coupling=1500/1695;
 k=2*irate;w=2*$pi*{number(fp)};
 d=k*k+w*k/{number(q)}+w*w;
 hb0=w*w*(1+k/(2*$pi*{number(fz)}))/d;hb1=2*w*w/d;hb2=w*w*(1-k/(2*$pi*{number(fz)}))/d;
 ha1=2*(w*w-k*k)/d;ha2=(k*k-w*k/{number(q)}+w*w)/d;
 // Measured SPICE small-signal path phase: -8.027 degrees at 20kHz.
 w=2*$pi*141800;ab0=w/(k+w);aa1=(w-k)/(w+k);
 dc_a=exp(-2*$pi*.2/irate);slew=6000000/irate;
 drive_smooth=1-exp(-1/(.005*irate));color_smooth=1-exp(-1/(.01*srate));
 memset(512,0,1664);input_pos=0;output_pos=0;
 fade=0;fade_step=1/max(1,.01*srate);last_quality=quality;last_rate=srate;
 pdc_delay=32;pdc_bot_ch=0;pdc_top_ch=2;ext_tail_size=ceil(5*srate);
);
function process(vin,base) local({','.join(states)},next,q2,loss,deriv,v,delta,e,volts,filtered,rail,a,t,clipped,result,iter,active) (
 {load}
 // Input clamp covers extreme host signals far beyond either analogue rail.
 vin=max(-200,min(200,vin));next=flux;active=1;
 loop(6,
  active ? (
   q2=next*next;{loss}{deriv}
   {hyst}
   e=1000*coupling*vin-loss;
   delta=(next-flux-dt*(previous_e+e))/(1+dt*deriv);
   next-=delta;abs(delta)<.000000000001 ? active=0;
  );
 );
 q2=next*next;{loss}
 {final}
 e=1000*coupling*vin-loss;flux=next;previous_e=e;
 v=e/(1000*coupling);
 // Small broadband residual fitted to the same transformer's 1kHz THD plot.
 v/=sqrt(1+{number(p[12])}*v*v);
 filtered=hb0*v+h1;h1=hb1*v-ha1*filtered+h2;h2=hb2*v-ha2*filtered;
 volts=filtered*{number(10**(19.7/20))};
 v=ab0*(volts+ax)-aa1*ay;ax=volts;ay=v;
 v*={number(amp['gain'])};rail=v>=0?{number(amp['positive_rail_v'])}:{number(amp['negative_rail_v'])};
 a=abs(v);t=max(0,min({number(2*amp['knee_width_v'])},a-(rail-{number(amp['knee_width_v'])})));
 clipped=a<rail-{number(amp['knee_width_v'])}?a:rail-{number(amp['knee_width_v'])}+t-t*t/{number(4*amp['knee_width_v'])};
 v<0?clipped=-clipped;
 clipped=max(lastamp-slew,min(lastamp+slew,clipped));lastamp=clipped;
 result=clipped-dcx+dc_a*dcy;dcx=clipped;dcy=result;
 {save}
 result/{number(10**(19.7/20)*amp['gain'])};
);
memset(2200,0,133);dry_pos=0;
setup();drive=10^(slider1/20);color=slider2;
@slider
drive_target=10^(max(0,min(36,slider1))/20);color_target=slider2>=.5;
slider4=-max(0,min(36,slider1));
floor(max(0,min(2,slider3))+.5)!=last_quality || srate!=last_rate ? setup();
@block
srate!=last_rate ? setup();
@sample
// Audio remains stereo; additional REAPER channels are left untouched.
input_pos=(input_pos+32)%33;inL[input_pos]=spl0;inR[input_pos]=spl1;
dryL[dry_pos]=spl0;dryR[dry_pos]=spl1;
dryread=(dry_pos+1)%33;dry_left=dryL[dryread];dry_right=dryR[dryread];dry_pos=dryread;
phase=0;
loop(factor,
 uL=0;uR=0;j=0;k=phase;
 loop(ceil((ntaps-phase)/factor),
  c=coeff[k]*factor;
  c!=0 ? (idx=(input_pos+j)%33;uL+=c*inL[idx];uR+=c*inR[idx];);
  j+=1;k+=factor;
 );
 drive+=(drive_target-drive)*drive_smooth;
 calibration={number(.775*.1/(10**(-18/20)))};
 // Compensation occurs before the downsampler: exact reciprocal through moves.
 output_pos=(output_pos+256)%257;
 downL[output_pos]=process(uL*calibration*drive,stateL)/(calibration*drive);
 downR[output_pos]=process(uR*calibration*drive,stateR)/(calibration*drive);
 // Read the decimator at phase zero to retain precisely 32 samples latency.
 phase==0 ? (
  wet_left=0;wet_right=0;k=0;
  loop(ntaps,c=coeff[k];c!=0?(idx=(output_pos+k)%257;wet_left+=c*downL[idx];wet_right+=c*downR[idx];);k+=1;);
 );
 phase+=1;
);
fade=min(1,fade+fade_step);color+=(color_target-color)*color_smooth;
blend=fade*color;
spl0=dry_left+blend*(wet_left-dry_left);spl1=dry_right+blend*(wet_right-dry_right);
'''
    path=HERE/'Effects/4000-Jensen-Input.jsfx';path.write_text(head)
    print('Wrote',path,'bytes',path.stat().st_size,'HF fit',hf)

if __name__=='__main__':main()
