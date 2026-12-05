"""Generate an experimental JSFX MNA/state-space implementation from our netlists.

This prototype uses physical resistor/pot settings; production control mapping
and transition smoothing are separate steps. No third-party plugin code.
"""
from pathlib import Path
from e_series_reference import e_pair,np
from scipy.linalg import qr
import json
import re
from decimal import Decimal

root=Path(__file__).parent
cal=json.loads((root/'e-calibration.json').read_text())
def trim(black,high,outer):return next(v['trim_ohms'] for v in cal if v['black']==black and v['high']==high and v['outer']==outer)

header='''desc:Ehrin Research - Original E Circuit Prototype
slider1:1<0,1,1{Brown,Black}>Model
slider2:0<-1,1,.001>LF Position
slider3:10000<0,50000,1>LF Resistance
slider4:0<0,1,1>LF Bell
slider5:0<-1,1,.001>LMF Position
slider6:10000<0,50000,1>LMF Resistance
slider7:.5<0,1,.001>LMF Q Electrical Position
slider8:0<-1,1,.001>HMF Position
slider9:10000<0,50000,1>HMF Resistance
slider10:.5<0,1,.001>HMF Q Electrical Position
slider11:0<-1,1,.001>HF Position
slider12:10000<0,50000,1>HF Resistance
slider13:0<0,1,1>HF Bell
in_pin:Left
in_pin:Right
out_pin:Left
out_pin:Right
@init
ext_nodenorm=1;
w_e=w_m=w_p=1;
// Scratch storage: augmented MNA matrix, capacitor incidence and source RHS.
mat=10000; inc=15000; rhs=18000; sol=21000;
function clear_net(nn,kk) ( n=nn;k=kk;memset(mat,0,4096);memset(inc,0,2048);memset(rhs,0,64); );
function stamp_r(a,b,r) local(g) (
 g=1/r;
 a>=0 ? mat[a*64+a]+=g; b>=0 ? mat[b*64+b]+=g;
 a>=0 && b>=0 ? (mat[a*64+b]-=g;mat[b*64+a]-=g;);
);
function stamp_c(a,b,c,j) ( stamp_r(a,b,1/(2*srate*c));
 a>=0 ? inc[a*16+j]=1; b>=0 ? inc[b*16+j]=-1;
 cg[j]=2*srate*c;
);
function stamp_op(p,m,o,j) (
 mat[o*64+j]=1;p>=0?mat[j*64+p]=1;m>=0?mat[j*64+m]=-1;
);
function solve_net() local(i,j,r,p,best,v,f,col) (
 // Append all capacitor RHS columns and the input source to one elimination.
 i=0;loop(n,j=0;loop(k,mat[i*64+n+j]=inc[i*16+j];j+=1;);mat[i*64+n+k]=rhs[i];i+=1;);
 col=0;loop(n,
  p=col;best=abs(mat[col*64+col]);r=col+1;
  loop(n-col-1,v=abs(mat[r*64+col]);v>best?(best=v;p=r;);r+=1;);
  p!=col ? (j=col;loop(n+k+1-col,v=mat[col*64+j];mat[col*64+j]=mat[p*64+j];mat[p*64+j]=v;j+=1;););
  f=mat[col*64+col];abs(f)<1e-20?f=1e-20;
  j=col;loop(n+k+1-col,mat[col*64+j]/=f;j+=1;);
  r=0;loop(n,r!=col?(f=mat[r*64+col];j=col;loop(n+k+1-col,mat[r*64+j]-=f*mat[col*64+j];j+=1;););r+=1;);
  col+=1;
 );
);
cg=24000;
'''

def emit_net(black,high,bell):
    circuit=e_pair(black,high,.4,.4,10000,10000,.5,bell,trim(black,high,True),trim(black,high,False))
    nodes=circuit.nodes;nn=len(nodes)+len(circuit.sources)
    caps=[p for p in circuit.parts if p[4]];kk=len(caps)
    incidence=np.zeros((nn,kk))
    for j,(_,a,b,_,_) in enumerate(caps):
        if a!='0':incidence[nodes[a],j]=1
        if b!='0':incidence[nodes[b],j]=-1
    _,_,piv=qr(incidence,pivoting=True,mode='economic')
    rank=np.linalg.matrix_rank(incidence);basis=incidence[:,piv[:rank]]
    transform=np.linalg.lstsq(basis,incidence,rcond=None)[0]
    ix=lambda node:-1 if node=='0' else nodes[node]
    name=f'net_{int(black)}_{int(high)}_{int(bell)}'
    lines=[f'function {name}(base,eg,er,mg,mr,q) local(a,b,v,j) (',f'clear_net({nn},{kk});']
    mapping={'mfreqA':f'mr+{3000 if black else 4300}', 'mfreqB':f'mr+{3600 if black else 5100}',
             'mqa':'max(.001,10000*q)','mqb':'max(.001,10000*(1-q))','mpostfb':'750+10000*(1-q)',
             'efreqA':'max(.001,er)','efreqB':f'er+{(3600 if high else 4700) if black else 5100}'}
    for prefix,gvar in [('e','eg'),('m','mg')]:
        mapping[prefix+'wa']=f'max(.001,12500*(1-abs({gvar})))'
        mapping[prefix+'wb']=f'max(.001,12500*abs({gvar}))'
    for namepart,a,b,g,c in circuit.parts:
        ia,ib=str(ix(a)),str(ix(b))
        if namepart in ('eendin','mendin','eendout','mendout'):
            gp='eg' if namepart[0]=='e' else 'mg'
            normal=ix(a);other=ix('out' if a=='in' else 'in')
            ia=f'({gp}>=0?{normal}:{other})'
        if g:lines.append(f'stamp_r({ia},{ib},{mapping.get(namepart,format(1/g,".16g"))});')
        else:
            warp='*w_e' if namepart.startswith('e') else '*w_m' if namepart.startswith('m') else ''
            lines.append(f'stamp_c({ia},{ib},{c:.16g}{warp},{caps.index((namepart,a,b,g,c))});')
    for j,(_,p,m,o,val,opamp) in enumerate(circuit.sources,len(nodes)):
        lines.append(f'stamp_op({ix(p)},{ix(m)},{ix(o)},{j});')
        if not opamp:lines.append(f'rhs[{j}]={val};')
    lines.append('solve_net();')
    # Coefficients: 8x8 A, 8 B, 8 C, D. Pad absent states to zero.
    lines.append('memset(base,0,81);')
    for i in range(rank):
      for j in range(rank):
        terms=[]
        for row in range(nn):
         if abs(basis[row,i])>.5:
          for col in range(kk):
           factor=2*basis[row,i]*transform[j,col]
           if abs(factor)>1e-9:terms.append(f'({factor:.1f})*mat[{row*64+nn+col}]*cg[{col}]')
        lines.append(f'base[{i*8+j}]='+('+'.join(terms) or '0')+('-1' if i==j else '')+';')
      terms=[f'({2*basis[row,i]:.1f})*mat[{row*64+nn+kk}]' for row in range(nn) if abs(basis[row,i])>.5]
      lines.append(f'base[{64+i}]='+('+'.join(terms) or '0')+';')
    for j in range(rank):
        terms=[f'({transform[j,col]:.1f})*mat[{ix("out")*64+nn+col}]*cg[{col}]' for col in range(kk) if abs(transform[j,col])>1e-9]
        lines.append(f'base[{72+j}]='+('+'.join(terms) or '0')+';')
    lines.append(f'base[80]=mat[{ix("out")*64+nn+kk}];base[81]={rank};\n);')
    return '\n'.join(lines)

text=header+'\n'.join(emit_net(b,h,s) for b in (False,True) for h in (False,True) for s in (False,True))
text+='\nfunction process_net(x,base,state) local(y,rank) (\nrank=base[81];\n'
text+='y=base[80]*x+mem_multiply_sum(base+72,state,rank);\n'
for i in range(8):
    statement=f'state[{8+i}]=base[{64+i}]*x+mem_multiply_sum(base+{i*8},state,rank);'
    text+=(statement if i<4 else f'rank>{i}?({statement});')+'\n'
text+='memcpy(state,state+8,rank);y;\n);\nfunction setup() (\n'
for high,base in [(True,0),(False,100)]:
    args=f'{base},'+('slider11,slider12,slider8,slider9,slider10' if high else 'slider2,slider3,slider5,slider6,slider7')
    bs='slider13' if high else 'slider4'
    text+=f'slider1 ? ({bs} ? net_1_{int(high)}_1({args}) : net_1_{int(high)}_0({args});) : ({bs} ? net_0_{int(high)}_1({args}) : net_0_{int(high)}_0({args}););\n'
text+='lastsr=srate;);\nsetup();\n@slider\nsetup();\n@block\nlastsr!=srate ? setup();\n@sample\nspl0=process_net(process_net(spl0,0,300),100,320);\nspl1=process_net(process_net(spl1,0,340),100,360);\n'
out=root/'prototypes';out.mkdir(exist_ok=True)
text=re.sub(r'\b\d+(?:\.\d*)?[eE][+-]?\d+',lambda m:format(Decimal(m.group()),'f'),text)
(out/'e_circuit_probe.jsfx').write_text(text)
print('Generated',len(text),'bytes')
