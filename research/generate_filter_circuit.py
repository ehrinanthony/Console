"""Generate small native state-space filter networks from audited netlists."""
from generate_circuit_jsfx import header
from filter_reference import highpass,lowpass,np
from scipy.linalg import qr
from pathlib import Path
from decimal import Decimal
import re
root=Path(__file__).parent
text=(root.parent/'Package/Effects/Ehrin/console_filters.jsfx').read_text().split('@init')[0].replace('desc:Ehrin Console Filters','desc:Ehrin Research - Circuit Filters')
text+=header[header.index('@init'):]
for model in range(3):
 for hp in (False,True):
  circuit=(highpass if hp else lowpass)(model,10000);nodes=circuit.nodes;nn=len(nodes)+len(circuit.sources)
  caps=[p for p in circuit.parts if p[4]];kk=len(caps);incidence=np.zeros((nn,kk))
  for j,(_,a,b,_,_) in enumerate(caps):
   if a!='0':incidence[nodes[a],j]=1
   if b!='0':incidence[nodes[b],j]=-1
  _,_,piv=qr(incidence,pivoting=True,mode='economic');rank=int(np.linalg.matrix_rank(incidence));basis=incidence[:,piv[:rank]];transform=np.linalg.lstsq(basis,incidence,rcond=None)[0]
  ix=lambda n:-1 if n=='0' else nodes[n]
  text+=f'\nfunction filter_{model}_{int(hp)}(base,res,warp) (\nclear_net({nn},{kk});\n'
  for name,a,b,g,cap in circuit.parts:
   if g:
    resistance=f'res+{1/g-10000:.16g}' if name.startswith('pot') else f'{1/g:.16g}'
    text+=f'stamp_r({ix(a)},{ix(b)},{resistance});\n'
   else:text+=f'stamp_c({ix(a)},{ix(b)},{cap:.16g}*warp,{caps.index((name,a,b,g,cap))});\n'
  for j,(_,p,m,o,val,op) in enumerate(circuit.sources,len(nodes)):
   text+=f'stamp_op({ix(p)},{ix(m)},{ix(o)},{j});\n'
   if not op:text+=f'rhs[{j}]={val};\n'
  text+='solve_net();memset(base,0,82);\n'
  for i in range(rank):
   for j in range(rank):
    terms=[]
    for row in range(nn):
     if abs(basis[row,i])>.5:
      for col in range(kk):
       factor=2*basis[row,i]*transform[j,col]
       if abs(factor)>1e-9:terms.append(f'({factor:.1f})*mat[{row*64+nn+col}]*cg[{col}]')
    text+=f'base[{i*8+j}]='+('+'.join(terms) or '0')+('-1' if i==j else '')+';\n'
   terms=[f'({2*basis[row,i]:.1f})*mat[{row*64+nn+kk}]' for row in range(nn) if abs(basis[row,i])>.5]
   text+=f'base[{64+i}]='+('+'.join(terms) or '0')+';\n'
  for j in range(rank):
   terms=[f'({transform[j,col]:.1f})*mat[{ix("out")*64+nn+col}]*cg[{col}]' for col in range(kk) if abs(transform[j,col])>1e-9]
   text+=f'base[{72+j}]='+('+'.join(terms) or '0')+';\n'
  text+=f'base[80]=mat[{ix("out")*64+nn+kk}];base[81]={rank};\n);\n'
text+='''
function process_filter(x,base,st) local(y,i,rank) (
 rank=base[81];y=base[80]*x+mem_multiply_sum(base+72,st,rank);
 i=0;loop(rank,st[8+i]=base[64+i]*x+mem_multiply_sum(base+8*i,st,rank);i+=1;);
 memcpy(st,st+8,rank);y;
);
function prewarp(f) local(w) (w=$pi*min(f,srate*.45)/srate;w/tan(w););
function setup(base) local(model,hpr,lpr,wh,wl,target) (
 model=floor(slider3+.5);
 target=1/((2*$pi*slider1)^2*.00000022*.00000033);
 hpr=model==0?max(0,min(50000,(-3300+sqrt(90000+4*target))/2)):max(0,min(47000,1/(2*$pi*slider1*.00000022)-1800));
 lpr=max(0,min(10000,1/(2*$pi*slider2*sqrt(.0000000068*.0000000033))-(model==1?680:470)));
 wh=prewarp(slider1);wl=prewarp(slider2);
 model==0?(filter_0_1(base,hpr,wh);filter_0_0(base+100,lpr,wl);)
 :model==1?(filter_1_1(base,hpr,wh);filter_1_0(base+100,lpr,wl);)
 :(filter_2_1(base,hpr,wh);filter_2_0(base+100,lpr,wl););
 base[390]=model;base[391]=slider1>20.001;base[392]=slider2<19999;
);
function process_bank(x,ch,base) local(st,h,l) (
 st=base+200+ch*40;h=process_filter(x,base,st);x=base[391]?h:x;
 l=process_filter(x,base+100,st+16);base[392]?l:x;
);
function initialize() (
 active=0;nextbank=500;setup(active);memset(200,0,80);memset(700,0,80);
 fade=1;dirty=0;lastsr=srate;fade_step=1/(srate*.02);
);
initialize();
@slider
dirty=1;
@block
lastsr!=srate?initialize();
dirty && fade>=1 ? (
 nextbank=500-active;setup(nextbank);
 active[390]==nextbank[390]?memcpy(nextbank+200,active+200,80):memset(nextbank+200,0,80);
 fade=0;dirty=0;
);
@sample
left=process_bank(spl0,0,active);right=process_bank(spl1,1,active);
fade<1?(
 newleft=process_bank(spl0,0,nextbank);newright=process_bank(spl1,1,nextbank);
 left+=fade*(newleft-left);right+=fade*(newright-right);
 fade=min(1,fade+fade_step);fade>=1?active=nextbank;
);
spl0=left;spl1=right;
'''
text=re.sub(r'\b\d+(?:\.\d*)?[eE][+-]?\d+',lambda m:format(Decimal(m.group()),'f'),text)
(root/'prototypes/filters_circuit.jsfx').write_text(text)
(root.parent/'tests/runtime/Effects/Ehrin/filters_circuit.jsfx').write_text(text)
print('Filters prototype',len(text),'bytes')
