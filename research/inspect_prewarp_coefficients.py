"""Distinguish native coefficient conversion from host oversampling response."""
from pathlib import Path
root=Path(__file__).parent
source=(root/'validate_prewarp_circuit.py').read_text()
start=source.index("for line in (root.parent/")
end=source.index('    total=47000',start)
replacement='''from scipy.signal import sosfreqz
for line in (root.parent/'tests/prewarp-coefficients.tsv').read_text().splitlines():
    values=list(map(float,line.split('\\t')));shift=int(values[0]);gmem=values[1:]
    rate=gmem[0];assert gmem[1]==1
    model=0;shape=1;setting=f'coefficients-{shift}';sr=44100
    n=int(gmem[2]);co=np.array(gmem[10:10+5*n]).reshape(-1,5)
    sos=np.column_stack((co[:,:3],np.ones(n),co[:,3:]))
    f=np.geomspace(20,20000,400);_,h=sosfreqz(sos,worN=f,fs=rate)
    warped=rate/np.pi*np.tan(np.pi*f/rate)
'''
source=source[:start]+replacement+source[end:]
source=source.replace('prewarp-circuit-validation.json','prewarp-coefficient-validation.json')
exec(compile(source,str(root/'validate_prewarp_circuit.py'),'exec'),{'__file__':str(root/'validate_prewarp_circuit.py')})
