#include "ai_link.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
static ai_link_frame_t advisory(uint32_t ts){
  ai_link_frame_t x={0};x.type=AI_LINK_ADVISORY_TYPE;x.seq=16;x.timestamp_us=ts;x.payload_size=7;
  x.payload[0]=0x64; x.payload[1]=0; /* 100 mm/s vx */
  x.payload[2]=0; x.payload[3]=0; x.payload[4]=0; x.payload[5]=0;x.payload[6]=95;return x;
}
int main(void){
  uint8_t b[AI_LINK_MAX_FRAME]={0}; size_t n=0;
  assert(ai_link_crc16_ccitt((const uint8_t*)"123456789",9)==0x29B1u);
  ai_link_frame_t f=advisory(150000),r;
  assert(ai_link_encode(&f,b,sizeof(b),&n)&&n==20);
  assert(ai_link_decode(b,n,&r)&&r.seq==16&&r.timestamp_us==150000);
  uint8_t bad[AI_LINK_MAX_FRAME]={0};memcpy(bad,b,n);bad[11]^=0x1u;
  assert(!ai_link_decode(bad,n,&r));assert(!ai_link_decode(b,n-1,&r));
  ai_link_safety_t s={.rc_link_present=true,.pilot_assist_mode=true,.armed_by_pilot=true,
    .down_range_valid=true,.optical_flow_valid=true,.battery_ok=true,.fc_failsafe_active=false};
  ai_link_advisory_t a={0};assert(ai_link_accept_advisory(&r,180000,&s,&a)&&a.desired_vx_mmps==100);
  assert(!ai_link_accept_advisory(&r,300001,&s,&a));
  s.rc_link_present=false;assert(!ai_link_accept_advisory(&r,180000,&s,&a));s.rc_link_present=true;
  s.fc_failsafe_active=true;assert(!ai_link_accept_advisory(&r,180000,&s,&a));s.fc_failsafe_active=false;
  r.payload[0]=0x58; r.payload[1]=0x02;/* 600 mm/s */
  assert(!ai_link_accept_advisory(&r,180000,&s,&a));
  r=advisory(UINT32_MAX-2000u);assert(ai_link_accept_advisory(&r,5000u,&s,&a));
  r=advisory(200000);assert(!ai_link_accept_advisory(&r,190000,&s,&a));
  ai_link_frame_t max={0};max.type=AI_LINK_TELEMETRY_TYPE;max.seq=65535;max.timestamp_us=1;max.payload_size=AI_LINK_MAX_PAYLOAD;
  for(unsigned i=0;i<AI_LINK_MAX_PAYLOAD;i++) max.payload[i]=(uint8_t)i;
  assert(ai_link_encode(&max,b,sizeof(b),&n));assert(n==AI_LINK_MAX_FRAME);
  assert(ai_link_decode(b,n,&r));assert(r.payload_size==AI_LINK_MAX_PAYLOAD);
  assert(memcmp(max.payload,r.payload,AI_LINK_MAX_PAYLOAD)==0);
  ai_link_sequence_tracker_t tracker={0};
  assert(ai_link_new_sequence(&tracker,65534));
  assert(ai_link_new_sequence(&tracker,65535));
  assert(!ai_link_new_sequence(&tracker,65535));
  assert(ai_link_new_sequence(&tracker,0));
  assert(!ai_link_new_sequence(&tracker,65530));
  assert(!ai_link_new_sequence(NULL,10));
  puts("ai_link: PASS CRC, frame roundtrip, corruption, truncated, stale, disarm, lost RC, failsafe, speed cap, rollover, future timestamp");
  return 0;
}
