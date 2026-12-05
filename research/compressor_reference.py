"""82E26/82E27 control-loop research reference, not production processing.

Ideal opamps, matched precision-rectifier/link diodes. The ratio-network diode
is tested with an explicit forward drop. No measured-hardware match implied.
"""
from circuit_reference import np
from scipy.optimize import brentq

ATTACK_R=np.array([820.,2700.,8200.,27000.,82000.,270000.])
RELEASE_R=np.array([180000.,270000.,560000.,1200000.])
VCA_DB_PER_V=20*650/(650+909+100)

def ratio_network(current,ratio=4,diode_drop=.6):
    # Unknowns X,A,B,D. T7's minus input N is held at zero by feedback.
    # D4 supplies current to X; the N KCL determines X, not the X KCL.
    selected={4:1,2:2,10:None}[ratio]
    for conducting in (False,True):
        size=5 if conducting else 4
        m=np.zeros((size,size));rhs=np.zeros(size)
        # N KCL: rectified input + X/R38 + selected-node currents = 0.
        m[0,0]=1/1e6;rhs[0]=-current
        if selected==1:m[0,0]+=1/510000;rhs[0]+=12/1600000
        elif selected==2:m[0,0]+=1/270000;rhs[0]+=12/3900000
        else:rhs[0]+=12/1200000
        for node,rx,rail,rr in [(1,510000,-12,1600000),(2,270000,-12,3900000),(3,68000,12,620000)]:
            if node==selected:m[node,node]=1
            else:
                m[node,node]=1/rx+1/rr;m[node,0]=-1/rx;rhs[node]=rail/rr
                if conducting and node in (2,3):m[node,4]=1 if node==2 else -1
        if conducting:
            # Diode current also enters N if its anode B is selected.
            if selected==2:m[0,4]=-1
            m[4,2]=1;m[4,3]=-1;rhs[4]=diode_drop
        v=np.linalg.solve(m,rhs)
        if conducting or v[2]-v[3]<=diode_drop:return v[0],conducting

def demand(amplitude,control,ratio=4,threshold_offset=0,diode_drop=.6):
    side=amplitude*(33000/47000)*10**(-(control*VCA_DB_PER_V+threshold_offset)/20)
    x,_=ratio_network(side/20000,ratio,diode_drop)
    return max(0,-x)

def static_control(amplitude,ratio=4,attack=4,release=1,threshold_offset=0):
    # Continuous DC-envelope equilibrium including timing capacitor leakage.
    rr=1/(1/RELEASE_R[release]+1/3300000)
    k=rr/(rr+ATTACK_R[attack])
    return brentq(lambda u:u-k*demand(amplitude,u,ratio,threshold_offset),0,100)

if __name__=='__main__':
    import json
    from pathlib import Path
    report=[]
    for ratio in (2,4,10):
        rows=[]
        for db in (-30,-20,-10,0,10,20):
            u=static_control(10**(db/20),ratio,0,3)
            rows.append(dict(input_dbv=db,control_v=u,reduction_db=u*VCA_DB_PER_V))
        report.append(dict(ratio=ratio,rows=rows))
    Path(__file__).with_name('compressor-static-reference.json').write_text(json.dumps(report,indent=2))
    print(json.dumps(report,indent=2))
