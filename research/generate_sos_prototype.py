"""Research variant: equivalent SOS conversion with matrix fallback."""
from pathlib import Path
import subprocess,sys
root=Path(__file__).parent
subprocess.run([sys.executable,str(root/'generate_integrated_jsfx.py')],check=True)
text=(root/'prototypes/console_v5.jsfx').read_text()
initial='\n'.join(f'{name}={60000+i*100};' for i,name in enumerate(('qr_ar','qr_ai','qr_qr','qr_qi','qr_rr','qr_ri','unused6','unused7','qr_vr','qr_vi','qr_pr','qr_pi','qr_zr','qr_zi','qr_pp','qr_zp')))
text=text.replace('// Frequency values',initial+'\n'+(root/'qr_sos.eel').read_text()+'\n// Frequency values')
text=text.replace('local(model,lr,mr,hr,fr,qm,qh,total)','local(model,lr,mr,hr,fr,qm,qh,total,n,k,ns,ok,offset)')
text=text.replace('base[390]=model;', '''n=0;ok=1;k=0;
 loop(model==2?4:2,
  offset=k*(model==2?30:100);ns=make_sos(base+offset,model==2,base+300+5*n);
  ns<0?ok=0:n+=ns;k+=1;
 );
 base[393]=n;base[394]=ok;
 base[390]=model;''')
text=text.replace('base[390]==2 ? process_pink','base[394] ? process_sos(x,ch,base) : base[390]==2 ? process_pink')
# Root pairing can change between settings; SOS delay states are not physical
# capacitor states and must never be blindly copied into a different cascade.
# Start the new cascade from zero and let the existing 20 ms crossfade settle it.
# State-space fallback can retain states only with identical circuit topology.
text=text.replace('active[391]==nextbank[391] ?', 'active[391]==nextbank[391] && active[392]==nextbank[392] && !active[394] && !nextbank[394] ?')
text=text.replace('desc:Ehrin Research - Integrated SSL Circuits','desc:Ehrin Research - SOS SSL Circuits')
(root/'prototypes/console_sos.jsfx').write_text(text)
print('SOS prototype',len(text),'bytes')
