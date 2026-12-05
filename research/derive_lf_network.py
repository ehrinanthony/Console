from circuit_reference import np
import sympy as s
from pathlib import Path
r1,r2=s.symbols('r1 r2',positive=True)
# Nodes A, B, CT, W. W lies between A and CT; swap A/B for negative position.
g=s.zeros(4)
def resistor(a,b,r):
    v=1/r;g[a,a]+=v
    if b is not None:g[b,b]+=v;g[a,b]-=v;g[b,a]-=v
resistor(0,None,s.Integer(1000));resistor(1,None,s.Integer(1000))
resistor(2,None,s.Integer(4700));resistor(3,None,s.Integer(100000))
resistor(0,3,r1);resistor(3,2,r2);resistor(2,1,s.Integer(11000))
inv=g.inv();u=s.Matrix([1,-1,0,0]);a=inv[:,0]/1000;b=inv[:,1]/1000;v=inv*u
values=[a[3],b[3],inv[3,3],(u.T*v)[0],v[3],(u.T*a)[0],(u.T*b)[0]]
names=['a0','b0','z0','du','wu','ua','ub']
subs,reduced=s.cse([s.factor(v) for v in values],symbols=s.numbered_symbols('t'))
lines=[f'{name} = {s.ccode(value)};' for name,value in subs]+[f'{name} = {s.ccode(value)};' for name,value in zip(names,reduced)]
(Path(__file__).parent/'pink-lf-network-expressions.txt').write_text('\n'.join(lines))
print('\n'.join(lines))
