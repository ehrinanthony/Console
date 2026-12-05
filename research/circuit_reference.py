"""Independent ideal-op-amp AC references transcribed from original SSL drawings.

Ground is node '0'. Resistances are ohms, capacitances farads. No plugin DSP
coefficients are used here. Models intentionally exclude semiconductor nonlinearity.
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent/'libs'))
import numpy as np

class Circuit:
    def __init__(self):
        self.parts=[]; self.sources=[]; self.nodes={}
    def node(self,n):
        if n!='0' and n not in self.nodes: self.nodes[n]=len(self.nodes)
    def resistor(self,name,a,b,r):
        assert r>0
        self.node(a); self.node(b); self.parts.append((name,a,b,1/r,0))
    def capacitor(self,name,a,b,c):
        self.node(a); self.node(b); self.parts.append((name,a,b,0,c))
    def opamp(self,name,plus,minus,out):
        for n in (plus,minus,out): self.node(n)
        self.sources.append((name,plus,minus,out,0,True))
    def voltage(self,name,out,value=1):
        self.node(out); self.sources.append((name,out,'0',out,value,False))
    def solve(self,freq,out):
        n=len(self.nodes); m=n+len(self.sources)
        g=np.zeros((m,m)); c=np.zeros((m,m)); rhs=np.zeros(m)
        for _,a,b,conductance,cap in self.parts:
            for matrix,value in ((g,conductance),(c,cap)):
                for u,v,sign in ((a,a,1),(b,b,1),(a,b,-1),(b,a,-1)):
                    if u!='0' and v!='0': matrix[self.nodes[u],self.nodes[v]]+=sign*value
        for k,(_,plus,minus,output,value,is_opamp) in enumerate(self.sources,n):
            g[self.nodes[output],k]=1
            if plus!='0': g[k,self.nodes[plus]]=1
            if minus!='0': g[k,self.nodes[minus]]=-1
            rhs[k]=value
        a=g[None,:,:]+2j*np.pi*np.asarray(freq)[:,None,None]*c[None,:,:]
        return np.linalg.solve(a,np.broadcast_to(rhs,(len(freq),m))[...,None])[:,self.nodes[out],0]
    def spice(self,out,frequencies='dec 100 1 100000'):
        lines=['SSL original schematic reference, ideal opamps']
        for name,a,b,g,c in self.parts:
            lines.append(f'{"R" if g else "C"}{name} {a} {b} {1/g if g else c:.12g}')
        for name,plus,minus,output,value,opamp in self.sources:
            lines.append(f'E{name} {output} 0 {plus} {minus} 1e9' if opamp else f'V{name} {output} 0 AC {value}')
        return '\n'.join(lines+[f'.ac {frequencies}',f'.print ac vr({out}) vi({out})','.end',''])

def gain_pot(c,a,b,w,pos,total=22000):
    """Linear, centre-tapped pot, fixed centre tap to ground via 4k7.

    Positive pos places the wiper toward input a. Endpoint shorts use 1 milliohm.
    """
    t=(1-np.clip(pos,-1,1))/2; mid=w+'_ct'
    c.resistor(w+'ct',mid,'0',4700)
    if t<=.5:
        c.resistor(w+'a',a,w,max(1e-3,total*t))
        c.resistor(w+'b',w,mid,max(1e-3,total*(.5-t)))
        c.resistor(w+'c',mid,b,total*.5)
    else:
        c.resistor(w+'a',a,mid,total*.5)
        c.resistor(w+'b',mid,w,max(1e-3,total*(t-.5)))
        c.resistor(w+'c',w,b,max(1e-3,total*(1-t)))

def pink_lf(gain_position=0,frequency_resistance=10000,include_coupling=True):
    """T82292.71 revision 5A: IC6/7/14, LF gain and frequency network.

    Frequency pot gangs A/B use equal resistance (0..47k); taper is external.
    Stage is inverting; compare -out with a polarity-preserving DSP band.
    """
    c=Circuit(); c.voltage('in','in')
    c.resistor('29','in','minus',10000); c.resistor('30','out','minus',10000)
    c.opamp('6','plus','minus','out')
    c.resistor('33','plus','0',5110); c.resistor('32','plus','buf14',137000)
    if include_coupling:
        c.resistor('34','plus','coupling',5620); c.capacitor('9','coupling','buf7',220e-6)
    else: c.resistor('34','plus','buf7',5620)
    c.opamp('14','high','buf14','buf14')
    c.capacitor('10','buf7','high',470e-9)
    c.resistor('35potB','high','0',2200+frequency_resistance)
    c.opamp('7','low','buf7','buf7')
    c.capacitor('36','low','0',15e-9)
    c.resistor('36potA','w','low',2200+frequency_resistance)
    c.resistor('37','w','0',100000)
    c.resistor('38','in','a',1000); c.resistor('39','out','b',1000)
    c.capacitor('33','a','b',33e-9)
    gain_pot(c,'a','b','w',gain_position)
    return c

def pink_hf(gain_position=0,frequency_resistance=10000,compensation=True):
    """T82292.71 IC1/2, triple frequency pot (B/C in parallel).

    The gain-pot wiper drives C5/C27; these capacitors are NOT grounded.
    Positive gain_position follows the pot toward the stage input, as in gain_pot.
    """
    c=Circuit(); c.voltage('in','in')
    c.resistor('6','in','minus',10000);c.resistor('7','out','minus',10000)
    if compensation: c.capacitor('37','out','minus',22e-12)
    c.opamp('1','plus','minus','out')
    c.resistor('9','plus','0',5110);c.resistor('10','plus','buffer',6190)
    c.opamp('2','high','buffer','buffer')
    c.resistor('11potBC','middle','buffer',2400+frequency_resistance/2)
    c.resistor('14potA','high','0',5100+frequency_resistance)
    c.capacitor('5and27','w','middle',26.7e-9)
    c.capacitor('6and28','middle','high',26.7e-9)
    gain_pot(c,'in','out','w',gain_position)
    return c

def pink_mid(gain_position=0,frequency_resistance=10000,q_position=.5,high=True,multiplier=False,compensation=True,trim=250):
    """T82292.71 IC3/4/5 or IC8/9/10 mid stage.

    q_position here is electrical gang fraction (taper not yet mapped). Q gang A
    is a divider with 1k parallel loading and 1k5 grounding, B a rheostat.
    HMF relay opens the extra 3n3 pair for x3; LMF closes 47n pair for /3.
    """
    c=Circuit();c.voltage('in','in')
    c.resistor('mainin','in','minus',10000);c.resistor('mainfb','out','minus',10000)
    if compensation and not high: c.capacitor('42','out','minus',33e-12)
    c.opamp('main','plus','minus','out')
    c.resistor('plusground','plus','0',5110);c.resistor('plusfilter','plus','bandout',1100)
    c.opamp('gain','filterout','gainminus','bandout')
    qb=max(.001,10000*(1-q_position))
    c.resistor('qB','bandout','gainminus',qb);c.resistor('24or47','gainminus','0',2200)
    if compensation: c.capacitor('38or39','bandout','gainminus',100e-12)
    c.opamp('filter','qplus','n','filterout')
    c.resistor('qground','qplus','0',100000)
    c.resistor('qAleft','qa','qplus',max(.001,10000*q_position))
    c.resistor('qAright','qplus','qb',max(.001,10000*(1-q_position)))
    c.resistor('qparallel','qa','qb',1000);c.resistor('52or55','qa','0',1500)
    c.resistor('54or57trim','qb','filterout',1200+trim)
    capacitance=(1.5e-9+(0 if multiplier else 3.3e-9)) if high else (15e-9+(47e-9 if multiplier else 0))
    c.capacitor('frequency_in','f','n',capacitance+(220e-12 if high else 0))
    c.capacitor('frequency_fb','n','filterout',capacitance)
    if high: c.capacitor('30','n','filterout',220e-12)
    c.resistor('frequencyA','w','f',5100+frequency_resistance)
    c.resistor('frequencyB','n','filterout',5100+frequency_resistance)
    gain_pot(c,'in','out','w',gain_position)
    return c

if __name__=='__main__':
    import json
    f=np.geomspace(1,100000,1000)
    results=[]
    for p in (-1,-.5,0,.5,1):
        h=-pink_lf(p).solve(f,'out')
        results.append(dict(position=p,low_db=float(20*np.log10(abs(h[0]))),min_db=float(20*np.log10(abs(h)).min()),max_db=float(20*np.log10(abs(h)).max())))
    print(json.dumps(results,indent=2))
