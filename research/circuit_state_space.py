"""Trapezoidal capacitor companion model extracted from a linear MNA circuit.

The per-sample state contains capacitor companion currents. All matrix solving
happens at parameter updates. This is separate from the AC reference solver.
"""
from circuit_reference import np
from e_series_reference import e_pair
from scipy.signal import StateSpace,ss2tf
from scipy.linalg import qr

def discretize(circuit,sample_rate,out='out'):
    nodes=circuit.nodes;n=len(nodes);m=n+len(circuit.sources)
    caps=[p for p in circuit.parts if p[4]];k=len(caps)
    g=np.zeros((m,m));inc=np.zeros((m,k));source=np.zeros(m);conductances=[]
    for name,a,b,gr,cap in circuit.parts:
        value=gr if gr else 2*sample_rate*cap
        for u,v,sign in ((a,a,1),(b,b,1),(a,b,-1),(b,a,-1)):
            if u!='0' and v!='0':g[nodes[u],nodes[v]]+=value*sign
    for j,(_,a,b,_,cap) in enumerate(caps):
        if a!='0':inc[nodes[a],j]=1
        if b!='0':inc[nodes[b],j]=-1
        conductances.append(2*sample_rate*cap)
    for j,(_,plus,minus,output,value,opamp) in enumerate(circuit.sources,n):
        g[nodes[output],j]=1
        if plus!='0':g[j,nodes[plus]]=1
        if minus!='0':g[j,nodes[minus]]=-1
        source[j]=value
    solved=np.linalg.solve(g,np.column_stack((inc,source)))
    # Capacitor loops introduce redundant companion-current modes at z=-1.
    # A spanning voltage basis removes those modes before real-time processing.
    _,r,piv=qr(inc,pivoting=True,mode='economic')
    rank=int(np.linalg.matrix_rank(inc));basis=inc[:,piv[:rank]]
    transform=np.linalg.lstsq(basis,inc,rcond=None)[0]
    injection=np.asarray(conductances)[:,None]*transform.T
    v=basis.T@solved
    a=2*v[:,:k]@injection-np.eye(rank)
    b=2*v[:,-1]
    c=solved[nodes[out],:k]@injection;d=solved[nodes[out],-1]
    return a,b,c,d

def digital_response(state,f,sr):
    a,b,c,d=state
    z=np.exp(2j*np.pi*np.asarray(f)/sr)
    v=np.linalg.solve(z[:,None,None]*np.eye(len(b))[None,:,:]-a[None,:,:],np.broadcast_to(b,(len(f),len(b)))[...,None])
    return (v[:,:,0]@c)+d

if __name__=='__main__':
    from pathlib import Path
    import json
    rows=[]
    for sr in (44100,48000,96000,192000):
     for black in (False,True):
      for high in (False,True):
       for bell in (False,True):
        c=e_pair(black,high,.7,-.5,12000,6000,.8,bell)
        state=discretize(c,sr);f=np.geomspace(20,min(20000,sr*.45),600)
        warped=sr/np.pi*np.tan(np.pi*f/sr)
        h=c.solve(warped,'out');digital=digital_response(state,f,sr)
        error=float(np.max(abs(h-digital)))
        radius=float(np.max(abs(np.linalg.eigvals(state[0]))))
        assert error<1e-5,(sr,black,high,bell,error)
        assert radius<1,(sr,black,high,bell,radius)
        rows.append(dict(sample_rate=sr,black=black,high=high,bell=bell,states=len(state[1]),max_complex_error=error,pole_radius=radius))
    (Path(__file__).parent/'e-state-space-validation.json').write_text(json.dumps(rows,indent=2))
    print('PASS:',len(rows),'circuit state-space settings;',max(r['max_complex_error'] for r in rows),'maximum complex error')
