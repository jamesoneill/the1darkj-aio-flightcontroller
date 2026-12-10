#include "tvp5150_standby.h"
#include <assert.h>
#include <stdio.h>
#include <limits.h>
typedef struct {unsigned calls,writes,waits,pdns,fail_ready,fail_write;bool fail_wait,fail_pdn;} mock;
static bool ready(void *p){mock *m=p;return ++m->calls!=m->fail_ready;}
static bool write_reg(void *p,uint8_t reg,uint8_t val){
    static const uint8_t regs[]={33,34,35,36,33,34,35,36,15,3};
    static const uint8_t vals[]={81,80,255,4,200,200,23,6,10,37};
    mock *m=p;assert(m->writes<10);assert(reg==regs[m->writes]&&val==vals[m->writes]);
    return ++m->writes!=m->fail_write;
}
static bool wait_idle(void *p,uint32_t us){mock *m=p;assert(m->writes==10&&us>=250);m->waits++;return !m->fail_wait;}
static bool pdn(void *p){mock *m=p;assert(m->writes==10&&m->waits==1);m->pdns++;return !m->fail_pdn;}
static tvp5150_standby_result run(mock *m){tvp5150_standby_io io={m,ready,write_reg,wait_idle,pdn};return tvp5150_enter_standby(&io);}
int main(void){
    mock m={0};assert(run(&m)==TVP_STANDBY_COMMANDED);assert(m.writes==10&&m.waits==1&&m.pdns==1&&m.calls==13);
    for(unsigned i=1;i<=10;i++){m=(mock){.fail_write=i};assert(run(&m)==TVP_STANDBY_INCOMPLETE);assert(m.writes==i&&!m.waits&&!m.pdns);}
    for(unsigned i=1;i<=13;i++){m=(mock){.fail_ready=i};assert(run(&m)==(i==1?TVP_STANDBY_REJECTED:TVP_STANDBY_INCOMPLETE));assert(!m.pdns);}
    m=(mock){.fail_wait=true};assert(run(&m)==TVP_STANDBY_INCOMPLETE&&!m.pdns);
    m=(mock){.fail_pdn=true};assert(run(&m)==TVP_STANDBY_INCOMPLETE&&m.pdns==1);
    assert(tvp5150_enter_standby(NULL)==TVP_STANDBY_REJECTED);
    tvp5150_standby_io incomplete={0};assert(tvp5150_enter_standby(&incomplete)==TVP_STANDBY_REJECTED);
    puts("PASS: 28 decoder standby cases (including 10 write failures, 13 authorisation losses, wait/PDN failures, invalid adapters)");
}
