#pragma once
#include <math.h>
#include <stdint.h>
#include <string.h>

namespace tape {
struct Param { const char* name; double lo,hi,def,step; const char* choices; };
#include "profiles.inc"
constexpr double pi=3.141592653589793;
inline double clip(double x,double lo,double hi){return x<lo?lo:x>hi?hi:x;}
inline double db(double x){return exp(.11512925465*x);}
inline double sq(double x){return x*x;}
inline double amp(double x,double ceiling){return x/sqrt(sqrt(1+sq(sq(x/ceiling))));}
struct Section {
    double b0,b1,b2,a1,a2;
    void design(Profile::Band b,double sr){
        double w=2*pi*fmin(b.hz,sr*.46)/sr,c=cos(w),a=sin(w)/(2*b.q),u=exp(b.gain*.0575646273);
        double n=1/(1+a/(b.kind?1:u));
        a1=-2*c*n;
        if(!b.kind){b0=(1+a*u)*n; b1=a1; b2=(1-a*u)*n; a2=(1-a/u)*n;}
        else {b0=b2=(1-b.kind*c)*.5*n; b1=2*b.kind*b0; a2=(1-a)*n;}
    }
};
struct Filter {
    double z1,z2;
    double apply(double x,const Section& b){
        double y=x*b.b0+z1;z1=b.b1*x-b.a1*y+z2;z2=b.b2*x-b.a2*y;return y;
    }
};
struct RC {
    double x1,y1;
    double run(double x,double a,double b){
        double y=((1+a)*x+(1-a)*x1-(1-b)*y1)/(1+b);x1=x;y1=y;return y;
    }
};
struct Controls {
    double drive,out,mix,low,high,hiss,leak;
    void ramp(const Controls& t,double a){
        drive+=a*(t.drive-drive);out+=a*(t.out-out);mix+=a*(t.mix-mix);
        low+=a*(t.low-low); high+=a*(t.high-high);hiss+=a*(t.hiss-hiss);leak+=a*(t.leak-leak);
    }
};
struct Setup {
    Profile m;
    Section eq[8];
    int id,nr[2],pad,slot,group,bank;
    bool physical,portable,mic,limit,decode,stereo,shared,local;
    double sr,fast,slow,attack,release,shelf,bc,cc,lf,hf,ballistic,smooth;
    double bat,rail,micpole,micband,limatk,limrel,limref,lfa,lfb,hfa,hfb,recordClip,replayClip;
    double fringe,feed,norm,memory,knee[2],power[2],post[2],bottom,top,avg,hfhot,lfhot;
    double phase,area,startRad,wc,wp,fill,wow,flutter,wear,blend,ecoTarget;
    uint64_t key;
    Controls target;
    double pole(double hz) const {return 1-exp(-2*pi*hz/sr);}
    void configure(const double* p,double rate){
        id=int(p[1]);m=profiles[id];sr=rate;
        for(int j=0;j<8;j++)eq[j].design(m.bands[j],sr);
        fast=exp(-1/(.0015*sr)); slow=exp(-1/(.065*sr));attack=exp(-1/(.004*sr)); release=exp(-1/(.075*sr));
        shelf=pole(2200);bc=2*pi*1250/sr;cc=2*pi*370/sr;
        lf=pole(160);hf=pole(5500);ballistic=1-exp(-1/(.13*sr));smooth=1-exp(-1/(.008*sr));
        physical=p[12]>.5; portable=id>=18;pad=physical?int(.005*sr):0;
        ecoTarget=p[39] && id==0 && !physical;
        mic=p[30]==0?id>=20:p[30]==2;limit=p[31]==2;
        bool encode=p[32]==0?id>=20:p[32]==2;
        decode=p[33]==0?id==20:p[33]==2;
        bat=portable&&physical?pow(1-p[34]*.01,3):0;
        rail=db(17-4*bat);micpole=pole(12);micband=pole(34000);blend=p[35]*.01;
        limatk=1-exp(-1/(.0001*sr));limrel=exp(-1/(.33*sr));limref=db(2.75);
        hfa=2*sr*m.hfus*.000001;hfb=hfa/db(m.shelfdB);
        lfb=2*sr*m.lfus*.000001;lfa=lfb*.94;
        recordClip=db(m.recdB-4*bat); replayClip=db(m.repdB-3*bat);
        fringe=pole(m.fringe);feed=pole(6500);
        double w=2*pi*m.sepHz/sr;
        auto real=[w](double q){double a=1-q;return q*(1-a*cos(w))/(1+a*a-2*a*cos(w));};
        auto imag=[w](double q){double a=1-q;return -q*a*sin(w)/(1+a*a-2*a*cos(w));};
        norm=1/sqrt(sq(1+m.fringegain*real(fringe)+m.hfbleed*(1-real(feed)))+
                    sq(m.fringegain*imag(fringe)-m.hfbleed*imag(feed)));
        int code=p[13]?int(p[13]):int(m.native);
        if(id==9)code=2;
        if(code==1||(code==2&&!m.dbx_ok)||(code>=3&&!m.dolby_ok))code=0;
        bool deck388=id==6||id==13;
        int mask=deck388||id==10||id==14?int(p[28]):0;
        stereo=p[20];slot=int(p[19]);group=int(p[18]);bank=int(p[27]);local=p[40];
        shared=!local&&group&&p[26]&&p[11]&&slot+stereo<=m.slots;
        // Slot occupies the low byte. Groups and overflow banks never alias.
        key=(uint64_t(p[26])<<32)|(uint64_t(group)<<28)|(uint64_t(bank)<<16)|
            (uint64_t(id)<<9)|(uint64_t(physical)<<8);
        for(int c=0;c<2;c++){
            nr[c]=portable?(encode?3:0):mask?((mask&(1<<(slot-1+c*stereo)))?2:0):code;
            bool dbx388=deck388&&nr[c]==2;
            knee[c]=dbx388?.3508:id==8?(code==4?.301:.23):id==9?(code==2?.51:.406):m.k0;
            power[c]=dbx388?2.31953:id==8?(code==4?1.86933:2):m.p0;
            post[c]=dbx388?.074:0;
        }
        avg=1-exp(-1/(.035*sr));lfhot=1/tan(pi*(code==4?22:23)/sr);
        hfhot=id==5?.54/tan(pi*fmin(.44,16000/sr)):(code==4?.47/tan(pi*fmin(.45,22700/sr)):1.016/tan(pi*fmin(.45,16000/sr)));
        bottom=pole(deck388?22:65);top=pole(deck388?18500:9500);
        memory=physical*m.amount*p[23]*.01;
        target={db(18+p[2]+p[22]+.24*p[5]),db(-18+(p[17]?-p[2]:p[3])-p[22]-.24*p[5]),
                p[16]==0?0:p[4]*.01,db(p[6])-1,db(p[7]-.17*p[5]-(p[16]==1&&(id<=4||id==12)?1.7:0))-1,
                p[10]*db(-m.snr)*1.224745*db(2*bat),p[11]*db(-m.sep)};
        phase=group?group*1.37:p[24]*.373;area=sq(m.outer)-sq(m.core);fill=p[15]*.01;
        startRad=sqrt(sq(m.core)+fill*area);wc=m.tapevel/m.capstan;wp=m.tapevel/fmax(.1,m.roller);
        wow=p[8]*.01;flutter=p[9]*.01;wear=1+p[14];
    }
    double lag(double t) const {
        double rad=sqrt(sq(m.core)+fmin(1,fill+t*m.tapevel*m.thickness/(pi*area))*area);
        double d=wow*(.68*sin(2*m.tapevel*t/(rad+startRad)+phase)/(m.tapevel/rad)+.37*sin(4.7*t+phase*3)/4.7);
        d+=flutter*(sin(t*wc+phase)/wc+.22*sin(t*wc*3+phase)/(wc*3)+(m.roller>0?.47*sin(t*wp+phase*2)/wp:0));
        d+=bat*.00045*sin(t*2.1+phase);
        return pad+clip(d*sr*wear,2-pad,pad-2);
    }
};
struct Band {
    double env,low;
    double run(double x,bool dec,double corner,double threshold,const Setup& s){
        double r=env/threshold,a=exp(-fmin(2.64,corner*(1+r))),g=a*2.16227766/(1+r*r);
        double v=dec?(x+g*low)/(1+g):x,u=a*(v-low);low=v-u;
        double q=fabs(u)>env?s.fast:s.slow;env=q*env+(1-q)*fabs(u);
        return dec?v:v+g*u/a;
    }
};
struct Codec {
    double energy,bt,lp,pre;
    Band first,second;
    double run(double x,bool dec,int nr,const Setup& s){
        if(nr==2){
            if(!dec){pre+=s.shelf*(x-pre);x+=x-pre;}
            double v=clip(sqrt(2*energy),.034,8),y=dec?x*v:x/v,z=dec?x:y;
            bt+=s.bottom*(z-bt);lp+=s.top*(z-bt-lp);
            double q=lp*lp>energy?s.attack:s.release;energy=q*energy+(1-q)*lp*lp;
            if(dec){pre=(2*(1-s.shelf)*pre+s.shelf*y)/(2-s.shelf);y=(y+pre)*.5;}
            return y;
        }
        if(nr==3)return first.run(x,dec,s.bc,.042,s);
        if(nr==4)return dec?first.run(second.run(x,true,s.cc,.013,s),true,s.cc,.075,s)
                           :second.run(first.run(x,false,s.cc,.075,s),false,s.cc,.013,s);
        return x;
    }
};
struct Mic {
    double dc,hf;
    double run(double x,const Setup& s){
        dc+=s.micpole*(x-dc);hf+=s.micband*(x-dc-hf);
        double y=amp(hf,s.rail);return y+.002*y*y/(1+.1*y*y);
    }
};
struct Channel {
    RC recL,recH,repL,repH,hotH,hotL;
    Codec enc,dec;
    Mic mic;
    Filter filter[8];
    double peak,lo,hi,level,spread,feed,mag[4],in[7],odd[7],even[4];
    double head(double x,int c,const Setup& s,double eco){
        double k=s.knee[c],p=s.power[c];
        double soft=eco>0?x/sqrt(1+sq(x*k))-x:0;
        if(eco>=1)return soft;
        double y=amp(x,s.recordClip);
        y=p==2?y/sqrt(1+sq(y*k)):y/pow(1+pow(fabs(y*k),p),1/p);
        y+=s.m.even*k*y*y;
        if(s.memory>0){
            const double radius[]={.025,.075,.18,.35};
            double h=y*k;
            for(int j=0;j<4;j++){
                double r=radius[j]*s.m.width;
                mag[j]=clip(mag[j],h-r,h+r);
            }
            y+=s.memory*(.35*mag[0]+.32*mag[1]+.22*mag[2]+.11*mag[3]-h)/k;
        }
        y=amp(y,s.replayClip)-x;
        return y+eco*(soft-y);
    }
    double print(double x,int c,const Setup& s,double eco){
        double mid=.6013*(in[2]+in[3])-.12536*(in[1]+in[4])+.02541*(in[0]+in[5])-.00135*(x+in[6]);
        double o=head(mid,c,s,eco),e=head(in[2],c,s,eco);
        double y=in[6]+.5*even[3]+.30065*(odd[2]+odd[3])-.06268*(odd[1]+odd[4])+.012705*(odd[0]+odd[5])-.000675*(o+odd[6]);
        for(int j=6;j>0;j--){odd[j]=odd[j-1];in[j]=in[j-1];}
        for(int j=3;j>0;j--)even[j]=even[j-1];
        in[0]=x;odd[0]=o;even[0]=e;return y;
    }
    double record(double x,int c,double center,const Setup& s,const Controls& v,double eco){
        double a=x*v.drive;
        if(s.portable){
            if(s.mic)a=mic.run(a,s);
            a+=center;
            if(s.limit){
                peak=fabs(a)>peak?peak+s.limatk*(fabs(a)-peak):peak*s.limrel;
                a/=fmax(1,pow(peak/s.limref,.8));
            }
        }
        a=enc.run(a,false,s.nr[c],s);
        a=recL.run(a,s.lfa,s.lfb);a=recH.run(a,s.hfa,s.hfb);
        double y=print(a,c,s,eco);
        y=repH.run(y,s.hfb,s.hfa);y=repL.run(y,s.lfb,s.lfa);
        y=filter[0].apply(y,s.eq[0]);y=filter[1].apply(y,s.eq[1]);
        if(eco<1){double dry=y;y=filter[2].apply(y,s.eq[2]);y+=eco*(dry-y);}
        y=filter[3].apply(y,s.eq[3]);
        if(eco<1){double dry=y;for(int j=4;j<8;j++)y=filter[j].apply(y,s.eq[j]);y+=eco*(dry-y);}
        if(s.id==8||s.id==5){
            level+=s.avg*(2*sq(x*v.drive)-level);
            double wt=clip((sqrt(fmax(0,level))-.1)*(s.id==5?.4146:1.111111),0,1);
            double shaped=hotH.run(y,0,s.hfhot);
            if(s.id==8)shaped-=hotL.run(shaped,.0001,s.lfhot);
            y+=wt*(shaped-y);
        }
        lo+=s.lf*(y-lo);hi+=s.hf*(y-hi);
        return y+lo*v.low+(y-hi)*v.high;
    }
    double replay(double y,double adj,double noise,int c,const Setup& s,const Controls& v){
        spread+=s.fringe*(adj-spread);feed+=s.feed*(adj-feed);
        double bleed=v.leak*((adj+s.m.fringegain*spread+s.m.hfbleed*(adj-feed))*s.norm);
        double w=dec.run(y+bleed+noise,true,s.portable?(s.decode?3:0):s.nr[c],s);
        return (w+s.post[c]*bleed)*v.out;
    }
};
} // namespace tape
