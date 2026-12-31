#include <clap/clap.h>
#include <stdio.h>
#include <stdlib.h>
#include <new>
#include "../native-platform/float_mode.hpp"
#include "engine.hpp"

using namespace tape;
using Plugin=clap_plugin_t;
static const char* const features[]={CLAP_PLUGIN_FEATURE_AUDIO_EFFECT,CLAP_PLUGIN_FEATURE_STEREO,CLAP_PLUGIN_FEATURE_DISTORTION,nullptr};
static const clap_plugin_descriptor_t descriptor={
    CLAP_VERSION,"com.ehrin.console.tape","Console Tape Native","Ehrin","","","","1.0.0",
    "Console Tape with shared adjacent-track bleed",features
};
static bool meter(unsigned id){return id==25||(id>=36&&id<=38);}
struct Value {
    double x;
    double read()const {double v;__atomic_load(&x,&v,__ATOMIC_RELAXED);return v;}
    void set(double v){__atomic_store(&x,&v,__ATOMIC_RELAXED);}
};
struct Instance {
    Plugin api;
    const clap_host_t* host;
    Value value[41];
    double p[41],rate,levels[4096],stamps[4096];
    unsigned maxBlock,head,count,latency;
    bool active,dirty,restarting;
    Lane *a,*b;
    Setup config;
    Engine engine;

    void sync(){
        if(!__atomic_exchange_n(&dirty,false,__ATOMIC_ACQ_REL))return;
        for(int id=1;id<=40;id++)p[id]=value[id].read();
        config.configure(p,rate);
        unsigned wanted=7+config.pad+(config.shared?maxBlock:0);
        if(active&&latency!=wanted&&!restarting){
            restarting=true;
            host->request_restart(host);
        }
    }
    void reset(){
        engine.disconnect();
        engine.start(config,maxBlock,int(p[24]),a,b);
        head=count=0;
    }
    void event(const clap_event_header_t* h){
        if(h->space_id!=CLAP_CORE_EVENT_SPACE_ID||h->type!=CLAP_EVENT_PARAM_VALUE||h->size<sizeof(clap_event_param_value_t))return;
        auto e=(const clap_event_param_value_t*)h;
        unsigned i=e->param_id;
        if(!i||i>40||meter(i)||!isfinite(e->value))return;
        double v=clip(e->value,params[i].lo,params[i].hi);
        if(params[i].step==1)v=round(v);
        if(v!=value[i].read()){value[i].set(v);__atomic_store_n(&dirty,true,__ATOMIC_RELEASE);}
    }
    void report(unsigned id,double x,const clap_output_events_t* out){
        value[id].set(x);
        if(!out)return;
        clap_event_param_value_t ev{};
        ev.header={sizeof(ev),0,CLAP_CORE_EVENT_SPACE_ID,CLAP_EVENT_PARAM_VALUE,CLAP_EVENT_DONT_RECORD};
        ev.param_id=id;ev.value=x;ev.note_id=ev.port_index=ev.channel=ev.key=-1;
        out->try_push(out,&ev.header);
    }
    template<class T> void audio(T** in,T** out,T* aux,const clap_process_t* block){
        auto tr=block->transport;
        int n=int(block->frames_count);
        bool timeline=tr && (tr->flags&CLAP_TRANSPORT_HAS_SECONDS_TIMELINE);
        bool playing=tr && (tr->flags&CLAP_TRANSPORT_IS_PLAYING);
        double t=timeline?double(tr->song_pos_seconds)/CLAP_SECTIME_FACTOR:double(block->steady_time)/rate;
        int64_t start=llround(t*rate);
        const auto events=block->in_events;
        unsigned j=0,total=events?events->size(events):0;
        while(j<total&&events->get(events,j)->time==0)event(events->get(events,j++));
        sync();
        engine.begin(config,start,n,playing&&(timeline||block->steady_time>=0));
        double level=clip(21.0103+10*log10(fmax(1e-12,engine.vu)),-90,36);
        if(!playing)count=0;
        head=(head+1)&4095;levels[head]=level;stamps[head]=t;
        unsigned lag=unsigned(clip(round(.2*rate/fmax(1,n)),0,count));
        unsigned old=(head-lag)&4095;
        if(playing&&count<4095)count++;
        report(25,level,block->out_events);report(36,t,block->out_events);
        report(37,stamps[old],block->out_events);report(38,levels[old],block->out_events);
        AudioFloatMode floatMode;
        for(int i=0;i<n;i++){
            if(j<total&&events->get(events,j)->time<=unsigned(i)){
                do{event(events->get(events,j++));}while(j<total&&events->get(events,j)->time<=unsigned(i));
                auto tag=config.key+config.slot;
                sync();
                if(config.key+config.slot!=tag||!config.shared)engine.disconnect();
            }
            double l=in[0][i],r=in[1][i];
            engine.sample(l,r,aux?aux[i]:0,config);
            out[0][i]=T(l);out[1][i]=T(r);
        }
        engine.end(config);
    }
};
static Instance& instance(const Plugin* p){return *static_cast<Instance*>(p->plugin_data);}
static bool activate(const Plugin* p,double sr,uint32_t,uint32_t maxFrames){
    if(sr<8000||sr>384000||!maxFrames)return false;
    auto& x=instance(p);
    x.rate=sr;x.maxBlock=maxFrames>8192?8192:maxFrames;
    __atomic_store_n(&x.dirty,true,__ATOMIC_RELEASE);x.sync();x.restarting=false;
    unsigned delay=7+x.config.pad+(x.config.shared?x.maxBlock:0);
    if(x.latency!=delay){
        x.latency=delay;
        auto ext=(const clap_host_latency_t*)x.host->get_extension(x.host,CLAP_EXT_LATENCY);
        if(ext)ext->changed(x.host);
    }
    x.a=claim(uint64_t(&x));x.b=claim(uint64_t(&x));
    x.reset();x.active=true;
    return true;
}
static void deactivate(const Plugin* p){
    auto& x=instance(p);
    x.engine.disconnect();
    if(x.a)x.a->release();
    if(x.b)x.b->release();
    x.a=x.b=nullptr;x.engine.send[0]=x.engine.send[1]=nullptr;x.active=false;
}
static clap_process_status process(const Plugin* p,const clap_process_t* b){
    if(!b->audio_inputs_count||!b->audio_outputs_count)return CLAP_PROCESS_ERROR;
    auto& x=instance(p);
    auto& in=b->audio_inputs[0];auto& out=b->audio_outputs[0];
    if(in.channel_count<2||out.channel_count<2)return CLAP_PROCESS_ERROR;
    auto aux=b->audio_inputs_count>1&&b->audio_inputs[1].channel_count?&b->audio_inputs[1]:nullptr;
    out.constant_mask=0;
    if(in.data64&&out.data64)x.audio(in.data64,out.data64,aux&&aux->data64?aux->data64[0]:nullptr,b);
    else if(in.data32&&out.data32)x.audio(in.data32,out.data32,aux&&aux->data32?aux->data32[0]:nullptr,b);
    else return CLAP_PROCESS_ERROR;
    return CLAP_PROCESS_CONTINUE;
}
static const clap_plugin_audio_ports_t ports={
    [](const Plugin*,bool input)->uint32_t{return input?2:1;},
    [](const Plugin*,uint32_t idx,bool input,clap_audio_port_info_t* info){
        if(idx>unsigned(input))return false;
        *info={};info->id=idx;
        strcpy(info->name,idx?"Blend Mic":"Stereo");
        info->channel_count=idx?1:2;
        info->flags=CLAP_AUDIO_PORT_SUPPORTS_64BITS|CLAP_AUDIO_PORT_REQUIRES_COMMON_SAMPLE_SIZE|(idx?0:CLAP_AUDIO_PORT_IS_MAIN);
        info->port_type=idx?CLAP_PORT_MONO:CLAP_PORT_STEREO;
        info->in_place_pair=idx?CLAP_INVALID_ID:0;
        return true;
    }
};
static bool text(const Plugin*,clap_id i,double v,char* buf,uint32_t cap){
    if(!i||i>40||!cap)return false;
    const char* label=params[i].choices;
    if(*label){
        for(int j=int(round(v));j>0;j--){label=strchr(label,',');if(!label)return false;label++;}
        snprintf(buf,cap,"%.*s",int(strcspn(label,",")),label);
    }else snprintf(buf,cap,"%.10g",v);
    return true;
}
static const clap_plugin_params_t parameters={
    [](const Plugin*)->uint32_t{return 40;},
    [](const Plugin*,uint32_t idx,clap_param_info_t* info){
        if(idx>=40)return false;
        unsigned i=idx+1;auto& spec=params[i];
        *info={};info->id=i;strcpy(info->name,spec.name);
        info->min_value=spec.lo;info->max_value=spec.hi;info->default_value=spec.def;
        info->flags=meter(i)?CLAP_PARAM_IS_READONLY:CLAP_PARAM_IS_AUTOMATABLE;
        if((i>=25&&i<=29)||(i>=36&&i<=38)||i==40)info->flags|=CLAP_PARAM_IS_HIDDEN;
        if(spec.step==1)info->flags|=CLAP_PARAM_IS_STEPPED;
        if(*spec.choices)info->flags|=CLAP_PARAM_IS_ENUM;
        return true;
    },
    [](const Plugin* p,clap_id i,double* result){
        if(!i||i>40)return false;
        *result=instance(p).value[i].read();return true;
    },
    text,
    [](const Plugin* p,clap_id i,const char* s,double* out){
        if(!i||i>40)return false;
        if(*params[i].choices){
            char label[96];
            for(int j=0;j<=params[i].hi;j++)if(text(p,i,j,label,sizeof label)&&!strcmp(s,label)){*out=j;return true;}
        }
        char* end=nullptr;double v=strtod(s,&end);
        if(s==end||*end||!isfinite(v)||v<params[i].lo||v>params[i].hi)return false;
        *out=v;return true;
    },
    [](const Plugin* p,const clap_input_events_t* ev,const clap_output_events_t*){
        auto& x=instance(p);
        for(uint32_t i=0;i<ev->size(ev);i++)x.event(ev->get(ev,i));
        if(x.active)x.sync();
    }
};
static const clap_plugin_state_t state={
    [](const Plugin* p,const clap_ostream_t* stream){
        double snapshot[41]={64801};
        for(int i=1;i<=40;i++)snapshot[i]=meter(i)?params[i].def:instance(p).value[i].read();
        size_t pos=0;
        while(pos<sizeof snapshot){
            auto n=stream->write(stream,((char*)snapshot)+pos,sizeof snapshot-pos);
            if(n<=0)return false;
            pos+=n;
        }
        return true;
    },
    [](const Plugin* p,const clap_istream_t* stream){
        double snapshot[41];size_t pos=0;
        while(pos<sizeof snapshot){
            auto n=stream->read(stream,((char*)snapshot)+pos,sizeof snapshot-pos);
            if(n<=0)return false;
            pos+=n;
        }
        if(snapshot[0]!=64801)return false;
        auto& x=instance(p);
        for(int i=1;i<=40;i++)if(!isfinite(snapshot[i])||snapshot[i]<params[i].lo||snapshot[i]>params[i].hi)return false;
        for(int i=1;i<=40;i++)x.value[i].set(params[i].step==1?round(snapshot[i]):snapshot[i]);
        __atomic_store_n(&x.dirty,true,__ATOMIC_RELEASE);
        auto ext=(const clap_host_params_t*)x.host->get_extension(x.host,CLAP_EXT_PARAMS);
        if(ext)ext->rescan(x.host,CLAP_PARAM_RESCAN_VALUES);
        return true;
    }
};
static const clap_plugin_latency_t latencyExt={[](const Plugin* p){return instance(p).latency;}};
static const void* extension(const Plugin*,const char* id){
    if(!strcmp(id,CLAP_EXT_AUDIO_PORTS))return &ports;
    if(!strcmp(id,CLAP_EXT_PARAMS))return &parameters;
    if(!strcmp(id,CLAP_EXT_STATE))return &state;
    if(!strcmp(id,CLAP_EXT_LATENCY))return &latencyExt;
    return nullptr;
}
static const clap_plugin_factory_t factory={
    [](const clap_plugin_factory_t*)->uint32_t{return 1;},
    [](const clap_plugin_factory_t*,uint32_t i)->const clap_plugin_descriptor_t*{return i?nullptr:&descriptor;},
    [](const clap_plugin_factory_t*,const clap_host_t* host,const char* id)->const Plugin*{
        if(strcmp(id,descriptor.id)||!clap_version_is_compatible(host->clap_version))return nullptr;
        auto x=new(std::nothrow) Instance{};
        if(!x)return nullptr;
        x->host=host;
        for(int i=1;i<=40;i++)x->value[i].set(params[i].def);
        x->api={&descriptor,x,[](const Plugin*){return true;},
            [](const Plugin* p){delete &instance(p);},activate,deactivate,
            [](const Plugin*){return true;},[](const Plugin* p){instance(p).engine.disconnect();},
            [](const Plugin* p){instance(p).reset();},process,extension,[](const Plugin*){}};
        return &x->api;
    }
};
extern "C" CLAP_EXPORT const clap_plugin_entry_t clap_entry={
    CLAP_VERSION,[](const char*){return true;},[](){},
    [](const char* id)->const void*{return !strcmp(id,CLAP_PLUGIN_FACTORY_ID)?&factory:nullptr;}
};
