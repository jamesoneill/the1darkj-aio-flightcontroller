#include "ai_sequence.h"
#include <assert.h>
#include <stdio.h>
int main(void) {
 ai_sequence s={0}; ai_sample i={.request=true,.battery_ok=true,.receiver_ok=true,.aux_core_discharged=true,.main_aon_discharged=true};
 ai_command o=ai_sequence_step(&s,i); assert(o.main_enable&&!o.aux_enable&&!o.interface_enable);
 i.main_good=i.aon_good=true;i.main_aon_discharged=false;
 o=ai_sequence_step(&s,i);assert(!o.aux_enable);
 i.pwr_on=true;i.aux_core_discharged=false;o=ai_sequence_step(&s,i);assert(o.aux_enable&&!o.interface_enable);
 i.aux_good=i.core_good=true;o=ai_sequence_step(&s,i);assert(!o.interface_enable);
 i.boot_ready=true;o=ai_sequence_step(&s,i);assert(o.interface_enable);
 i.receiver_ok=false;o=ai_sequence_step(&s,i);assert(o.main_enable&&!o.aux_enable&&!o.interface_enable);
 i.timeout=true;o=ai_sequence_step(&s,i);assert(o.main_enable&&s.fault);
 i.aux_core_discharged=true;
 o=ai_sequence_step(&s,i);assert(o.main_enable&&s.phase==AI_DRAIN); /* contradictory feedback */
 i.aux_good=i.core_good=false;o=ai_sequence_step(&s,i);assert(!o.main_enable&&s.phase==AI_LOCK);
 i.clear_fault=true;i.request=false;i.main_aon_discharged=true;i.main_good=i.aon_good=false;o=ai_sequence_step(&s,i);assert(s.phase==AI_OFF&&!s.fault);
 /* Exhaustively test output invariants over every input combination/state. */
 unsigned n=0;
 for(int p=AI_OFF;p<=AI_LOCK;p++) for(unsigned m=0;m<8192;m++) {
  ai_sequence t={.phase=p}; ai_sample x={m&1,m&2,m&4,m&8,m&16,m&32,m&64,m&128,m&256,m&512,m&1024,m&2048,m&4096};
  o=ai_sequence_step(&t,x);
  assert(!o.aux_enable || (o.main_enable&&x.main_good&&x.aon_good&&x.pwr_on&&x.request&&x.battery_ok&&x.receiver_ok));
  assert(!o.interface_enable || (o.aux_enable&&x.aux_good&&x.core_good&&x.boot_ready));
  if(p==AI_DRAIN&&(!x.aux_core_discharged||x.aux_good||x.core_good)) assert(o.main_enable&&!o.aux_enable);
  if(p==AI_OFF && (!x.request || !x.battery_ok || !x.receiver_ok || !x.aux_core_discharged || x.aux_good || x.core_good || !x.main_aon_discharged || x.main_good || x.aon_good)) assert(!o.main_enable);
  if(p==AI_LOCK) assert(!o.main_enable&&!o.aux_enable);
  n++;
 }
 printf("PASS: startup/shutdown/fault sequence; %u state/input combinations\n",n);
}
