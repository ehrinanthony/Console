"""Generate Pink circuit prototype retaining coupling and compensation caps."""
from generate_circuit_jsfx import header
from circuit_reference import pink_lf,pink_hf,pink_mid,np
from scipy.linalg import qr
from pathlib import Path
from decimal import Decimal
import re,json

root=Path(__file__).parent
calfile=root/'pink-calibration.json'
cal=json.loads(calfile.read_text()) if calfile.exists() else {'HMF':250.,'LMF':250.}

def emit(kind,shift=False):
    c=pink_lf(.4,10000) if kind=='LF' else pink_hf(.4,10000) if kind=='HF' else pink_mid(.4,10000,.5,kind=='HMF',shift)
    if kind in ('HMF','LMF'):
        c.parts=[(n,a,b,1/(1200+cal[kind]) if n=='54or57trim' else g,cap) for n,a,b,g,cap in c.parts]
    nodes=c.nodes;nn=len(nodes)+len(c.sources)
    caps=[p for p in c.parts if p[4]];kk=len(caps)
    incidence=np.zeros((nn,kk))
    for j,(_,a,b,_,_) in enumerate(caps):
        if a!='0':incidence[nodes[a],j]=1
        if b!='0':incidence[nodes[b],j]=-1
    _,_,piv=qr(incidence,pivoting=True,mode='economic')
    rank=np.linalg.matrix_rank(incidence);assert rank<=4
    basis=incidence[:,piv[:rank]];transform=np.linalg.lstsq(basis,incidence,rcond=None)[0]
    ix=lambda n:-1 if n=='0' else nodes[n]
    name=f'pink_{kind}_{int(shift)}'
    lines=[f'function {name}(base,gain,res,q) local(a,b,v,j) (',f'clear_net({nn},{kk});']
    mapping={'wa':'max(.001,11000*(1-abs(gain)))','wb':'max(.001,11000*abs(gain))',
             '35potB':'2200+res','36potA':'2200+res','11potBC':'2400+res/2','14potA':'5100+res',
             'frequencyA':'5100+res','frequencyB':'5100+res','qAleft':'max(.001,10000*q)',
             'qAright':'max(.001,10000*(1-q))','qB':'max(.001,10000*(1-q))'}
    ends=('a','b') if kind=='LF' else ('in','out')
    for part in c.parts:
        n,a,b,g,cap=part
        def index(node):
            if n in ('wa','wc') and node in ends:
                return f'(gain>=0?{ix(node)}:{ix(ends[1] if node==ends[0] else ends[0])})'
            return str(ix(node))
        if g:lines.append(f'stamp_r({index(a)},{index(b)},{mapping.get(n,format(1/g,".16g"))});')
        else:lines.append(f'stamp_c({index(a)},{index(b)},{cap:.16g}*w_p,{caps.index(part)});')
    for j,(_,p,m,o,val,op) in enumerate(c.sources,len(nodes)):
        lines.append(f'stamp_op({ix(p)},{ix(m)},{ix(o)},{j});')
        if not op:lines.append(f'rhs[{j}]={val};')
    lines+=['solve_net();','memset(base,0,25);']
    for i in range(rank):
        for j in range(rank):
            terms=[]
            for row in range(nn):
                for col in range(kk):
                    v=2*basis[row,i]*transform[j,col]
                    if abs(v)>1e-9:terms.append(f'({v:.1f})*mat[{row*64+nn+col}]*cg[{col}]')
            lines.append(f'base[{i*4+j}]='+('+'.join(terms) or '0')+('-1' if i==j else '')+';')
        terms=[f'({2*basis[row,i]:.1f})*mat[{row*64+nn+kk}]' for row in range(nn) if abs(basis[row,i])>.5]
        lines.append(f'base[{16+i}]='+('+'.join(terms) or '0')+';')
    for j in range(rank):
        terms=[f'({-transform[j,col]:.1f})*mat[{ix("out")*64+nn+col}]*cg[{col}]' for col in range(kk) if abs(transform[j,col])>1e-9]
        lines.append(f'base[{20+j}]='+('+'.join(terms) or '0')+';')
    lines.append(f'base[24]=-mat[{ix("out")*64+nn+kk}];base[25]={rank};\n);')
    return '\n'.join(lines)

text='''desc:Ehrin Research - Original Pink Circuit Prototype
slider1:0<-1,1,.001>LF Position
slider2:10000<0,47000,1>LF Resistance
slider3:0<-1,1,.001>LMF Position
slider4:10000<0,47000,1>LMF Resistance
slider5:.5<0,1,.001>LMF Q Electrical Position
slider6:0<0,1,1>LMF Divide
slider7:0<-1,1,.001>HMF Position
slider8:10000<0,47000,1>HMF Resistance
slider9:.5<0,1,.001>HMF Q Electrical Position
slider10:0<0,1,1>HMF Multiply
slider11:0<-1,1,.001>HF Position
slider12:10000<0,47000,1>HF Resistance
in_pin:Left
in_pin:Right
out_pin:Left
out_pin:Right
'''+header[header.index('@init'):]
text+='\n'.join(emit(k,s) for k in ('LF','LMF','HMF','HF') for s in ((False,True) if k in ('LMF','HMF') else (False,)))
text+='''
function process_pink(x,base,state) local(y) (
 y=base[24]*x+mem_multiply_sum(base+20,state,4);
 state[4]=base[16]*x+mem_multiply_sum(base,state,4);
 state[5]=base[17]*x+mem_multiply_sum(base+4,state,4);
 state[6]=base[18]*x+mem_multiply_sum(base+8,state,4);
 state[7]=base[19]*x+mem_multiply_sum(base+12,state,4);
 memcpy(state,state+4,4);y;
);
function setup() (
 pink_LF_0(0,-slider1,slider2,0);
 slider6?pink_LMF_1(30,slider3,slider4,slider5):pink_LMF_0(30,slider3,slider4,slider5);
 slider10?pink_HMF_1(60,slider7,slider8,slider9):pink_HMF_0(60,slider7,slider8,slider9);
 pink_HF_0(90,-slider11,slider12,0);
 lastsr=srate;
);
setup();
@slider
setup();
@block
lastsr!=srate?setup();
@sample
spl0=process_pink(process_pink(process_pink(process_pink(spl0,0,200),30,210),60,220),90,230);
spl1=process_pink(process_pink(process_pink(process_pink(spl1,0,240),30,250),60,260),90,270);
'''
text=re.sub(r'\b\d+(?:\.\d*)?[eE][+-]?\d+',lambda m:format(Decimal(m.group()),'f'),text)
(root/'prototypes/pink_circuit_probe.jsfx').write_text(text)
print('Generated Pink',len(text),'bytes')
