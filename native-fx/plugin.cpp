#include "runtime.hpp"
#include "../native-platform/float_mode.hpp"
const Model* catalog(unsigned&);
void initializeTables();
using Plugin=clap_plugin_t;
#include "editor.hpp"
#include "../native-platform/window.hpp"
struct Instance{
 Plugin api;
 Bridge gui;
 void flushUI(const clap_output_events_t*out){
  unsigned end=__atomic_load_n(&gui.head,__ATOMIC_ACQUIRE);
  unsigned i=gui.tail;
  while(i!=end){
   auto msg=gui.events[i];
   clap_event_header_t hdr={0,0,CLAP_CORE_EVENT_SPACE_ID,uint16_t(msg.type),CLAP_EVENT_IS_LIVE};
   if(msg.type==CLAP_EVENT_PARAM_VALUE){
    clap_event_param_value_t e{};
    e.header=hdr;e.header.size=sizeof(e);e.param_id=msg.id;e.value=msg.value;
    e.note_id=e.port_index=e.channel=e.key=-1;
    if(out&&!out->try_push(out,&e.header))break;
    values[msg.id].set(msg.value);mark();
   }else{
    clap_event_param_gesture_t e{hdr,msg.id};e.header.size=sizeof(e);
    if(out&&!out->try_push(out,&e.header))break;
   }
   i=(i+1)&255;
   __atomic_store_n(&gui.tail,i,__ATOMIC_RELEASE);
  }
 }
 const clap_host_t* host;
 const Model* m;
 Processor* x;
 Value values[115];
 bool analyzer,delay;
 bool active,dirty,restarting;
 unsigned latency;
 void mark(){__atomic_store_n(&dirty,true,__ATOMIC_RELEASE);}
 void params(){
  for(unsigned i=1;i<=m->count;i++)if(!m->spec[i].meter)x->p[i]=values[i].get();
 }
 void restart(){
  if(active&&!restarting&&latency!=x->pdc_delay){restarting=true;host->request_restart(host);}
 }
 void reset(){
  auto mem=x->mem;auto rate=x->srate;auto cap=x->capacity;
  memset(x,0,m->bytes);x->mem=mem;x->capacity=cap;x->srate=rate;x->num_ch=2;
  for(unsigned i=1;i<=m->count;i++)x->p[i]=values[i].get();
  m->init(x);m->slider(x);
 }
 void sync(){
  if(!__atomic_exchange_n(&dirty,false,__ATOMIC_ACQ_REL))return;
  params();m->slider(x);restart();
 }
 void event(const clap_event_header_t* h){
  if(h->space_id||h->type!=CLAP_EVENT_PARAM_VALUE||h->size<sizeof(clap_event_param_value_t))return;
  auto e=(const clap_event_param_value_t*)h;
  unsigned i=e->param_id;
  if(!i||i>m->count||m->spec[i].meter||!isfinite(e->value))return;
  auto& s=m->spec[i];double v=clip(e->value,s.lo,s.hi);
  if(s.step==1)v=round(v);
  if(values[i].get()!=v){values[i].set(v);mark();}
 }
 void report(const clap_output_events_t* out){
  if(analyzer&&x->p[35])for(unsigned j=0;j<73;++j)values[42+j].set(x->mem[40960+j]);
  for(unsigned i=1;i<=m->count;i++)if(m->spec[i].meter){
   auto& s=m->spec[i];double v=clip(x->p[i],s.lo,s.hi);
   if(values[i].get()==v)continue;
   values[i].set(v);
   if(!out)continue;
   clap_event_param_value_t e{};
   e.header={sizeof(e),0,CLAP_CORE_EVENT_SPACE_ID,CLAP_EVENT_PARAM_VALUE,CLAP_EVENT_DONT_RECORD};
   e.param_id=i;e.value=v;e.note_id=e.port_index=e.channel=e.key=-1;
   out->try_push(out,&e.header);
  }
 }
};
static Instance& instance(const Plugin*p){return *static_cast<Instance*>(p->plugin_data);}
Bridge& editorBridge(const Plugin*p){return instance(p).gui;}
static bool activate(const Plugin*p,double sr,uint32_t,uint32_t){
 if(sr<8000||sr>384000)return false;
 auto& a=instance(p);
 a.x=(Processor*)calloc(1,a.m->bytes);
 if(!a.x)return false;
 unsigned words=a.m->words;
 if(words==16777216)words=unsigned(800000+32*ceil(1.2*sr)+300000);
 if(words==33554432&&sr<=96000)words/=2;
 if(words==1250000)words=unsigned(30000+4*sr);
 a.x->mem=(double*)calloc(words,8);
 if(!a.x->mem){free(a.x);a.x=nullptr;return false;}
 a.gui.rate=sr;a.x->capacity=words;a.x->srate=sr;a.dirty=false;a.restarting=false;
 a.reset();

 if(a.x->fault){free(a.x->mem);free(a.x);a.x=nullptr;return false;}
 if(a.latency!=a.x->pdc_delay){
  a.latency=unsigned(a.x->pdc_delay);
  auto ext=(const clap_host_latency_t*)a.host->get_extension(a.host,CLAP_EXT_LATENCY);
  if(ext)ext->changed(a.host);
 }
 a.active=true;return true;
}
static void deactivate(const Plugin*p){
 auto& a=instance(p);
 if(a.x){free(a.x->mem);free(a.x);a.x=nullptr;}a.active=false;
}
static clap_process_status process(const Plugin*p,const clap_process_t*b){
 auto& a=instance(p);auto x=a.x;
 if(!x||!b->audio_inputs_count||!b->audio_outputs_count)return CLAP_PROCESS_ERROR;
 bool wide=b->audio_inputs[0].data64!=nullptr;
 for(unsigned i=0;i<b->audio_inputs_count+b->audio_outputs_count;i++){
  bool input=i<b->audio_inputs_count;
  auto& bus=input?b->audio_inputs[i]:b->audio_outputs[i-b->audio_inputs_count];
  if(bus.channel_count<2||(wide?!bus.data64:!bus.data32))return CLAP_PROCESS_ERROR;
  if(!input)b->audio_outputs[i-b->audio_inputs_count].constant_mask=0;
 }
 AudioFloatMode floatMode;
 auto tr=b->transport;x->samplesblock=b->frames_count;
 if(a.delay)syncTempo(x,tr&&(tr->flags&CLAP_TRANSPORT_HAS_TEMPO)?tr->tempo:0);
 x->play_state=tr&&(tr->flags&CLAP_TRANSPORT_IS_PLAYING);
 x->play_position=tr?double(tr->song_pos_seconds)/CLAP_SECTIME_FACTOR:0;
 auto ev=b->in_events;unsigned j=0,n=ev?ev->size(ev):0;
 while(j<n&&!ev->get(ev,j)->time)a.event(ev->get(ev,j++));
 a.flushUI(b->out_events);a.sync();a.m->block(x);
 if(a.analyzer)listenBand(x,__atomic_load_n(&a.gui.solo,__ATOMIC_RELAXED));a.restart();
 unsigned offset=0;
 while(j<n){
  auto h=ev->get(ev,j++);unsigned next=h->time;
  if(h->type!=CLAP_EVENT_PARAM_VALUE||next>b->frames_count||next<offset)continue;
  if(next>offset)a.m->run(x,b,offset,next);
  offset=next;a.event(h);
  while(j<n&&ev->get(ev,j)->time==next)a.event(ev->get(ev,j++));
  a.sync();
 }
 a.m->run(x,b,offset,b->frames_count);
 a.report(b->out_events);a.gui.publish(x);
 
 return x->fault?CLAP_PROCESS_ERROR:CLAP_PROCESS_CONTINUE;
}
static const clap_plugin_audio_ports_t ports={
 [](const Plugin*p,bool)->uint32_t{auto m=instance(p).m;return m->detector||m->monitor?2:1;},
 [](const Plugin*p,uint32_t i,bool input,clap_audio_port_info_t*info){
  if(i>=ports.count(p,input))return false;
  *info={};info->id=i;info->channel_count=2;info->port_type=CLAP_PORT_STEREO;
  strcpy(info->name,i?"Console Routing":"Stereo");info->in_place_pair=i;
  info->flags=CLAP_AUDIO_PORT_SUPPORTS_64BITS|CLAP_AUDIO_PORT_REQUIRES_COMMON_SAMPLE_SIZE|(i?0:CLAP_AUDIO_PORT_IS_MAIN);
  return true;
 }
};
static bool text(const Plugin*p,clap_id i,double v,char*b,uint32_t cap){
 auto m=instance(p).m;
 if(instance(p).analyzer&&i>=42&&i<=114&&cap){snprintf(b,cap,"%.3f",v);return true;}
 if(!i||i>m->count||!cap)return false;
 auto& s=m->spec[i];auto label=s.labels;
 if(*label){
  for(int j=int(round(v-s.lo));j>0;j--){label=strchr(label,',');if(!label)return false;label++;}
  snprintf(b,cap,"%.*s",int(strcspn(label,",")),label);
 }else snprintf(b,cap,"%.10g",v);
 return true;
}
static const clap_plugin_params_t params={
 [](const Plugin*p)->uint32_t{return instance(p).m->count+(instance(p).analyzer?73:0);},
 [](const Plugin*p,uint32_t idx,clap_param_info_t*info){
  auto m=instance(p).m;
  if(instance(p).analyzer&&idx>=41&&idx<114){
   *info={};info->id=idx+1;info->max_value=224;
   info->flags=CLAP_PARAM_IS_READONLY|CLAP_PARAM_IS_HIDDEN;
   snprintf(info->name,sizeof(info->name),"Spectrum %u",idx-40);return true;
  }
  if(idx>=m->count)return false;
  auto& s=m->spec[idx+1];*info={};info->id=idx+1;
  snprintf(info->name,sizeof(info->name),"%s",s.name);
  info->min_value=s.lo;info->max_value=s.hi;info->default_value=s.def;
  info->flags=s.meter?CLAP_PARAM_IS_READONLY:CLAP_PARAM_IS_AUTOMATABLE;
  if(s.step==1)info->flags|=CLAP_PARAM_IS_STEPPED;
  if(!strcmp(s.name,"Reserved")||strstr(s.name,"pair offset"))info->flags|=CLAP_PARAM_IS_HIDDEN;
  return true;
 },
 [](const Plugin*p,clap_id i,double*result){
  auto& a=instance(p);if(!i||i>a.m->count+(a.analyzer?73:0))return false;
  *result=a.values[i].get();return true;
 },text,
 [](const Plugin*p,clap_id i,const char*s,double*out){
  auto m=instance(p).m;if(!i||i>m->count)return false;
  auto& v=m->spec[i];
  if(*v.labels){
   char buf[128];
   for(int j=int(v.lo);j<=v.hi;++j)if(text(p,i,j,buf,sizeof buf)&&!strcmp(buf,s)){*out=j;return true;}
  }
  char*end=nullptr;double d=strtod(s,&end);
  if(s==end||*end||!isfinite(d)||d<v.lo||d>v.hi)return false;
  *out=d;return true;
 },
 [](const Plugin*p,const clap_input_events_t*ev,const clap_output_events_t*out){
  auto& a=instance(p);
  for(unsigned i=0;i<ev->size(ev);++i)a.event(ev->get(ev,i));
  a.flushUI(out);if(a.active)a.sync();
 }
};
static const clap_plugin_state_t state={
 [](const Plugin*p,const clap_ostream_t*stream){
  auto& a=instance(p);double data[65]={64802};
  for(unsigned i=1;i<=a.m->count;i++)data[i]=a.m->spec[i].meter?a.m->spec[i].def:a.values[i].get();
  size_t left=(a.m->count+1)*8;auto ptr=(char*)data;
  while(left){auto n=stream->write(stream,ptr,left);if(n<=0)return false;ptr+=n;left-=n;}return true;
 },
 [](const Plugin*p,const clap_istream_t*stream){
  auto& a=instance(p);double data[65];size_t left=(a.m->count+1)*8;auto ptr=(char*)data;
  while(left){auto n=stream->read(stream,ptr,left);if(n<=0)return false;ptr+=n;left-=n;}
  if(data[0]!=64802)return false;
  for(unsigned i=1;i<=a.m->count;i++)if(!isfinite(data[i]))return false;
  for(unsigned i=1;i<=a.m->count;i++){
   auto& s=a.m->spec[i];double v=clip(data[i],s.lo,s.hi);
   a.values[i].set(s.meter?s.def:s.step==1?round(v):v);
  }
  a.mark();
  auto e=(const clap_host_params_t*)a.host->get_extension(a.host,CLAP_EXT_PARAMS);
  if(e)e->rescan(a.host,CLAP_PARAM_RESCAN_VALUES);return true;
 }
};
static const clap_plugin_latency_t latency={[](const Plugin*p){return instance(p).latency;}};
static const clap_plugin_tail_t tail={[](const Plugin*p)->uint32_t{
 auto x=instance(p).x;return x&&x->ext_tail_size>0?uint32_t(x->ext_tail_size):INT32_MAX;
}};
static const void* ext(const Plugin*p,const char*id){
 if(!strcmp(id,CLAP_EXT_GUI)&&instance(p).gui.panel)return &editorAPI;
 if(!strcmp(id,CLAP_EXT_AUDIO_PORTS))return &ports;
 if(!strcmp(id,CLAP_EXT_PARAMS))return &params;
 if(!strcmp(id,CLAP_EXT_STATE))return &state;
 if(!strcmp(id,CLAP_EXT_LATENCY))return &latency;
 if(!strcmp(id,CLAP_EXT_TAIL))return &tail;
 return nullptr;
}
static const clap_plugin_factory_t factory={
 [](const clap_plugin_factory_t*)->uint32_t{unsigned n;catalog(n);return n;},
 [](const clap_plugin_factory_t*,uint32_t i)->const clap_plugin_descriptor_t*{
  unsigned n;auto list=catalog(n);return i<n?&list[i].desc:nullptr;
 },
 [](const clap_plugin_factory_t*,const clap_host_t*h,const char*id)->const Plugin*{
  unsigned n;auto list=catalog(n);
  for(unsigned i=0;i<n;i++)if(!strcmp(id,list[i].desc.id)&&clap_version_is_compatible(h->clap_version)){
   auto a=new(std::nothrow)Instance{};if(!a)return nullptr;
   a->delay=!strcmp(id,"com.ehrin.console.fx.return_duck_delay");a->host=h;a->m=list+i;a->analyzer=!strcmp(id,"com.ehrin.console.fx.custom_eq_901_II");
   for(unsigned j=1;j<=a->m->count;j++)a->values[j].set(a->m->spec[j].def);
   a->gui.host=h;a->gui.panel=panelFor(id);a->gui.model=a->m;a->gui.values=a->values;a->gui.rate=48000;
   a->api={&list[i].desc,a,[](const Plugin*){return true;},[](const Plugin*p){closeEditor(p);delete instance(p).gui.display;delete &instance(p);},
    activate,deactivate,[](const Plugin*){return true;},[](const Plugin*){},
    [](const Plugin*p){auto& a=instance(p);memset(a.x->mem,0,a.x->capacity*8);a.reset();},
    process,ext,editorTick};
   return &a->api;
  }
  return nullptr;
 }
};
extern "C" CLAP_EXPORT const clap_plugin_entry_t clap_entry={
 CLAP_VERSION,[](const char*){initializeTables();return true;},[](){},
 [](const char* id)->const void*{return !strcmp(id,CLAP_PLUGIN_FACTORY_ID)?&factory:nullptr;}
};

