"""Offline numeric test host for the closed EEL subset used by these studies.

Emit native C++ from the actual JSFX sections. This exercises the shipped
sample operations, but deliberately does not emulate REAPER GUI, scheduling,
serialization, approximate floating equality, or sample-accurate host events.
Unknown syntax fails compilation rather than silently passing a test.
"""
import re
import subprocess
from pathlib import Path
from build_eq import FX

TOKEN = re.compile(r'\s*(\d*\.\d+|\d+|\$?\w+(?:\.\w+)?|[!<>=+*/-]=|&&|\|\||.)',re.I)
PREC = {s:n for n,ss in enumerate([
    ["=","+=","-=","*=","/="], ["?"], ["||"], ["&&"], ["==","!="],
    ["<",">","<=",">="], ["+","-"], ["*","/","%","&"], ["^"]],1) for s in ss}


class Reader:
    def __init__(self, text):
        self.tokens=TOKEN.findall(re.sub(r'//[^\n]*','',text).strip())
        self.i=0
        self.globals=set()
        self.locals=set()
        self.prefixes=set()
        self.functions=[]

    def next(self):
        return self.tokens[self.i] if self.i<len(self.tokens) else ""

    def take(self, expected=None):
        actual=self.next()
        if expected is not None and expected!=actual:
            raise ValueError((expected,actual,self.tokens[max(0,self.i-8):self.i+8]))
        self.i+=1
        return actual

    def names(self):
        self.take("("); names=[]
        while self.next()!=")":
            names.append(self.take())
            if self.next()==",": self.take(",")
        self.take(")")
        return names

    def series(self, end):
        result=[]
        while self.next()!=end:
            if self.next()=="function":
                self.function()
            elif self.next()==";":
                self.take()
            else:
                result.append(self.expr())
                if self.next() not in (";",end):
                    raise ValueError(("statement end",self.tokens[self.i-4:self.i+5]))
        return result

    @staticmethod
    def compound(lines):
        if not lines: return "0.0"
        if len(lines)==1: return "("+lines[0]+")"
        return "([&]() -> double { "+"; ".join(lines[:-1])+"; return "+lines[-1]+"; }())"

    def function(self):
        self.take("function"); name=self.take(); args=self.names()
        instance=[]; local=[]
        while self.next() in ("local","instance"):
            which=self.take(); (local if which=="local" else instance).extend(self.names())
        self.locals=set(args+local+instance)
        self.take("("); body=self.series(")"); self.take(")")
        argdecl=["double "+a for a in args]
        if instance:
            argdecl.insert(0,"double *state")
        decl="".join(f"double &{a}=state[{i}];" for i,a in enumerate(instance))
        decl+="".join("double "+v+"=0;" for v in local)
        self.functions.append(f"double {name}({','.join(argdecl)}){{{decl}return {self.compound(body)};}}")
        self.locals=set()

    def expr(self, level=1):
        value=self.take()
        if value in ("-","+","!"):
            value="("+value+self.expr(10)+")"
        elif value=="(":
            value=self.compound(self.series(")")); self.take(")")
        elif self.next()=="(":
            name=value; self.take("(")
            args=[]
            while self.next()!=")":
                args.append(self.compound_arg())
                if self.next()==",": self.take(",")
            self.take(")")
            if name=="loop":
                value=f"([&](){{int count=(int)({args[0]}); for(int i_=0;i_<count;++i_){{{args[1]};}} return 0.;}}())"
            elif name=="slider_show": value="0."
            elif name=="mem_multiply_sum":
                value=f"dot(mem+(int)({args[0]}),mem+(int)({args[1]}),(int)({args[2]}))"
            elif name=="mem_set_values":
                value="("+",".join(f"mem[(int)({args[0]})+{i}]={a}" for i,a in enumerate(args[1:]))+",0.)"
            elif name=="memcpy": value=f"copy_words(mem+(int)({args[0]}),mem+(int)({args[1]}),(int)({args[2]}))"
            elif name=="memset": value=f"fill(mem+(int)({args[0]}),(int)({args[2]}),{args[1]})"
            else:
                if "." in name:
                    prefix,name=name.split("."); self.prefixes.add(prefix); args.insert(0,"inst_"+prefix)
                name={"max":"fmax","min":"fmin","abs":"fabs"}.get(name,name)
                value=name+"("+",".join(args)+")"
        elif value=="$pi": value="3.14159265358979323846"
        elif re.fullmatch(r'[A-Za-z_]\w*',value):
            if value not in self.locals: self.globals.add(value)
        elif not re.fullmatch(r'(?:\d*\.\d+|\d+)',value,re.I):
            raise ValueError(("atom",value,self.tokens[self.i-5:self.i+5]))
        elif re.fullmatch(r'\d+',value): value+=".0"
        if self.next()=="[":
            self.take("["); index=self.expr(); self.take("]")
            value=f"mem[(int)({value}+{index})]"
        while self.next() in PREC and PREC[self.next()]>=level:
            op=self.take(); rank=PREC[op]
            if op=="?":
                yes=self.expr(); no="0."
                if self.next()==":": self.take(":"); no=self.expr()
                value=f"({value}?({yes}):({no}))"
            else:
                rhs=self.expr(rank+(0 if rank in (1,9) else 1))
                if op=="^": value=f"pow({value},{rhs})"
                elif op=="&": value=f"((double)((int)({value}) & (int)({rhs})))"
                elif op=="%": value=f"fmod({value},{rhs})"
                else: value=f"({value}{op}{rhs})"
        return value

    def compound_arg(self):
        values=[self.expr()]
        while self.next()==";":
            self.take(";")
            if self.next() in (")",","): break
            values.append(self.expr())
        return self.compound(values) if len(values)>1 else values[0]


def compile_host(temp,zig,effects=FX,words=8192):
    temp=Path(temp)
    src=['extern "C" { double sin(double),cos(double),tan(double),sqrt(double),fabs(double),'
         'exp(double),ceil(double),floor(double),log(double),log10(double),pow(double,double),fmod(double,double),'
         'fmin(double,double),fmax(double,double); void *calloc(unsigned long long,unsigned long long);'
         'void free(void*); } static double fill(double*p,int n,double v){while(n-->0)*p++=v;return 0.;}']
    src.append("static double copy_words(double*d,double*s,int n){if(d<s){for(int i=0;i<n;i++)d[i]=s[i];}else{while(n>0){--n;d[n]=s[n];}}return 0.;}")
    src.append("static double dot(double*a,double*b,int n){double s=0;for(int i=0;i<n;i++)s+=a[i]*b[i];return s;}")
    init_cases=[]; run_cases=[]; side_cases=[]; set_cases=[]; del_cases=[]
    files=sorted(effects.glob("*.jsfx"))
    for i,path in enumerate(files):
        # The numeric host only runs DSP sections. Editor-only imports have no audio state.
        raw=path.read_text(encoding='utf-8-sig').split('@gfx',1)[0].split('// Console standalone editor (tools/fx_windows.py)',1)[0]
        blocks=re.split(r'^@(\w+)\s*\n',raw,flags=re.M)
        defaults=re.findall(r'^slider(\d+):([^<]+)<',blocks[0],re.M)
        fields={"srate","spl0","spl1","num_ch"}; prefixes=set(); methods=[]
        for label,block in zip(blocks[1::2],blocks[2::2]):
            reader=Reader(block); statements=reader.series("")
            fields.update(reader.globals); prefixes.update(reader.prefixes)
            methods.extend(reader.functions)
            methods.append(f"void {label}(){{"+";\n".join(statements)+";}")
        fields.update("slider"+n for n,_ in defaults)
        slider_set="switch(n){"+ "".join(f"case {n}: slider{n}=v;break;" for n,_ in defaults)+"}slider();"
        typ=f"Effect{i}"
        src.append("struct "+typ+"{double mem["+str(words)+"]={};")
        src.extend(f"double {v}=0;" for v in sorted(fields))
        src.extend(f"double inst_{v}[8]={{}};" for v in prefixes)
        src.append("double pins[128]={};double& spl(int n){return pins[n];}")
        src.extend(methods)
        src.append("void start(double sr){srate=sr;num_ch=2;"+ "".join(f"slider{n}={v};" for n,v in defaults)+"init();slider();}")
        src.append("void set(int n,double v){"+slider_set+"}")
        src.append("void render_side(double*l,double*r,double*a,double*b,int n){num_ch=4;"+("block();" if "block" in blocks[1::2] else "")+
                   "for(int j=0;j<n;j++){spl0=l[j];spl1=r[j];pins[2]=a[j];pins[3]=b[j];sample();l[j]=spl0;r[j]=spl1;a[j]=pins[2];b[j]=pins[3];}}")
        side_cases.append(f"case {i}:(({typ}*)p)->render_side(l,r,a,b,n);break;")
        src.append("void render(double* l,double* r,int n){"+("block();" if "block" in blocks[1::2] else "")+
                   "for(int j=0;j<n;j++){spl0=l[j];spl1=r[j];sample();l[j]=spl0;r[j]=spl1;}}};")
        init_cases.append(f"case {i}:{{auto*p=({typ}*)calloc(1,sizeof({typ}));p->start(sr);return p;}}")
        run_cases.append(f"case {i}:(({typ}*)p)->render(l,r,n);break;")
        set_cases.append(f"case {i}:(({typ}*)p)->set(n,v);break;")
        del_cases.append(f"case {i}:free(p);break;")
    src.extend('extern "C" __declspec(dllexport) '+sig+'{switch(id){'+''.join(cases)+'}'+end+'}' for sig,cases,end in [
        ("void* create(int id,double sr)",init_cases,"return nullptr;"),
        ("void side(int id,void*p,double*l,double*r,double*a,double*b,int n)",side_cases,""),
        ("void render(int id,void*p,double*l,double*r,int n)",run_cases,""),
        ("void param(int id,void*p,int n,double v)",set_cases,""),
        ("void destroy(int id,void*p)",del_cases,"")])
    file=temp/"numeric.cpp"; file.write_text("\n".join(src))
    ir=temp/"numeric.ll"
    subprocess.run([zig,"-cc1","-emit-llvm","-O2","-triple","x86_64-pc-windows-msvc",
                    "-std=c++17","-Wno-unused-value","-fdeclspec","-o",str(ir),str(file)],check=True)
    return ir,files
