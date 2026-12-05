"""Fit the residual complex response of the whole API strip during a control edit.

The same eight-sample delay applies to the dry, 550A and 550B paths. The
shorter Economy filter uses the central seven positions in the delay line.
"""
from decimal import Decimal

from neve_b211 import np

POINTS=52
TAPS=17
DELAY=8


def eel_decimal(value, precision):
    # Fixed-point spelling preserves the rounded coefficient in EEL source.
    return format(Decimal(format(value, f".{precision}g")), "f")


def weights():
    w=np.linspace(0,.87*np.pi,POINTS)
    lines=[]
    for k,omega in enumerate(w):
        lines.append(f"mem_set_values({2600+4*k},{eel_decimal(omega,16)},{eel_decimal(np.cos(omega),16)},{eel_decimal(np.sin(omega),16)},{eel_decimal(omega/(2*np.pi),16)});")
    # Use one shared grid for both qualities. Only the regularized Gram
    # inverse is stored as literals. The two projections are associated at
    # control-update time, rather than compiling 2,496 constants per strip.
    lines.append("""j=0; loop(17, k=0; loop(52,
      theta=(8-j)*2600[4*k]; ptr=4096+104*j+k;
      ptr[0]=cos(theta); ptr[52]=sin(theta); k+=1;); j+=1;);""")
    for num,base in ((17,6900),(7,7190)):
        exponents=np.exp(1j*np.outer(w,num//2-np.arange(num)))
        design=np.concatenate((exponents.real,exponents.imag))
        inverse=np.linalg.inv(design.T@design+.000025*np.eye(num))
        for j,row in enumerate(inverse):
            vals=",".join(eel_decimal(v,16) for v in row)
            lines.append(f"mem_set_values({base+j*num},{vals});")
    return "\n".join(lines)


FUNCTIONS="""
function remember(kind,hz,db,q) local(p) (
  p=3000+nref*5; p[0]=kind; p[1]=hz; p[2]=10^(db/20); p[3]=q;
  p[4]=write_bank+1+(write_bank[0]-1)*9; nref+=1;
);
function multiply_ratio(nr,ni,dr,di) local(div,re,im,save) (
  div=dr*dr+di*di; re=(nr*dr+ni*di)/div; im=(ni*dr-nr*di)/div;
  save=rr; rr=rr*re-ii*im; ii=ii*re+save*im;
);
function correction() local(k,p,node,f,c,s,c2,s2,j,g,u,d,h,t,n,off,i,a,sum,total) (
  k=0;
  loop(52,
    node=2600+4*k; f=node[3]*srate; c=node[1]; s=node[2];
    c2=2*c*c-1; s2=2*s*c; rr=1; ii=0; j=0;
    loop(nref,
      p=3000+j*5; u=f/p[1]; g=p[2]; d=p[4];
      p[0]==0 ? (
        h=sqrt(g); multiply_ratio(1-u*u,u*h/p[3],1-u*u,u/(h*p[3]));
      ) : (
        p[0]==1 ? (a=g; h=1;) : (a=1; h=g;);
        u*=sqrt(a/h); multiply_ratio(a,h*u,1,u);
      );
      multiply_ratio(1+d[3]*c+d[4]*c2,-d[3]*s-d[4]*s2,
                     d[0]+d[1]*c+d[2]*c2,-d[1]*s-d[2]*s2);
      j+=1;
    );
    2350[k]=rr-1; 2402[k]=ii; k+=1;
  );
  n=economy ? 7 : 17; off=(17-n)*.5; i=0; total=0;
  loop(n,
    2300[i]=mem_multiply_sum(4096+104*(off+i),2350,104); i+=1;
  );
  t=economy ? 7190 : 6900; i=0;
  loop(n,
    sum=mem_multiply_sum(t+n*i,2300,n);
    write_bank[135+off+i]=sum; total+=sum; i+=1;
  );
  write_bank[143]+=1-total;
  write_bank[153]=off; write_bank[154]=n;
);
function fir_stereo(bank) local(pos,base,i,cf,a,b,offset) (
  pos=bank[156]; base=bank+177+pos;
  base[0]=result_l; base[17]=result_l; base[34]=result_r; base[51]=result_r;
  offset=bank[153]; cf=bank+135+offset; base+=offset;
  result_l=mem_multiply_sum(cf,base,bank[154]);
  result_r=mem_multiply_sum(cf,base+34,bank[154]);
  bank[156]=pos==0 ? 16 : pos-1;
);
"""
