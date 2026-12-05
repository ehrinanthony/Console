"""Small ctypes client of the installed ngspice shared-library public API."""
import ctypes as ct
import os
from pathlib import Path
from circuit_reference import np, pink_lf

class Complex(ct.Structure):
    _fields_=[('real',ct.c_double),('imag',ct.c_double)]
class Vector(ct.Structure):
    _fields_=[('name',ct.c_char_p),('type',ct.c_int),('flags',ct.c_short),
              ('real',ct.POINTER(ct.c_double)),('complex',ct.POINTER(Complex)),('length',ct.c_int)]

class Spice:
    def __init__(self,path=r'C:\Program Files\KiCad\10.0\bin\ngspice.dll'):
        self.directory=os.add_dll_directory(str(Path(path).parent))
        self.dll=ct.CDLL(path); self.messages=[]
        charcb=ct.CFUNCTYPE(ct.c_int,ct.c_char_p,ct.c_int,ct.c_void_p)
        exitcb=ct.CFUNCTYPE(ct.c_int,ct.c_int,ct.c_bool,ct.c_bool,ct.c_int,ct.c_void_p)
        self.callbacks=[charcb(lambda s,i,u:self.messages.append(s.decode(errors='replace')) or 0),
                        charcb(lambda s,i,u:0),exitcb(lambda *args:0)]
        self.dll.ngSpice_Init.argtypes=[ct.c_void_p]*7
        self.dll.ngSpice_Init(*self.callbacks,None,None,None,None)
        self.dll.ngSpice_Circ.argtypes=[ct.POINTER(ct.c_char_p)]
        self.dll.ngSpice_Command.argtypes=[ct.c_char_p]
        self.dll.ngGet_Vec_Info.argtypes=[ct.c_char_p]
        self.dll.ngGet_Vec_Info.restype=ct.POINTER(Vector)
    def vector(self,name):
        v=self.dll.ngGet_Vec_Info(name.encode())
        if not v: raise ValueError((name,self.messages))
        v=v.contents
        if v.complex: return np.array([v.complex[i].real+1j*v.complex[i].imag for i in range(v.length)])
        return np.array([v.real[i] for i in range(v.length)])
    def ac(self,circuit,out):
        self.dll.ngSpice_Command(b'destroy all')
        lines=circuit.spice(out).splitlines()
        strings=(ct.c_char_p*(len(lines)+1))(*[s.encode() for s in lines],None)
        assert self.dll.ngSpice_Circ(strings)==0,self.messages
        assert self.dll.ngSpice_Command(b'run')==0,self.messages
        return self.vector('frequency').real,self.vector(out)

if __name__=='__main__':
    import json
    spice=Spice();results=[]
    for pos in (-1,-.5,0,.5,1):
        for r in (0,10000,47000):
            c=pink_lf(pos,r);f,h=spice.ac(c,'out');ref=c.solve(f,'out')
            error=float(np.max(abs(h-ref)))
            assert error<1e-5,(pos,r,error)
            results.append(dict(position=pos,resistance=r,max_complex_error=error))
    path=Path(__file__).parent/'pink-lf-spice-validation.json'
    path.write_text(json.dumps(results,indent=2))
    print('PASS:',len(results),'Pink LF circuit settings, maximum complex error',max(r['max_complex_error'] for r in results))
