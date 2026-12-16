#include "ai_link.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
static ai_link_frame_t advisory(uint32_t ts){
  ai_link_frame_t x={0};x.type=AI_LINK_ADVISORY_TYPE;x.seq=16;x.timestamp_us=ts;x.payload_size=7;
  x.payload[0]=0x64; x.payload[1]=0; /* 100 mm/s vx */
  x.payload[2]=0; x.payload[3]=0; x.payload[4]=0; x.payload[5]=0;x.payload[6]=95;return x;
}
static void assert_zero(const ai_link_advisory_t *a){
  assert(a->desired_vx_mmps==0 && a->desired_vy_mmps==0 &&
         a->desired_yaw_mradps==0 && a->confidence_pct==0);
}
static void poison(ai_link_advisory_t *a){
  a->desired_vx_mmps=300;a->desired_vy_mmps=-300;
  a->desired_yaw_mradps=250;a->confidence_pct=99;
}
static size_t wire_frame(ai_link_frame_t f,uint8_t *b){
  size_t n=0;assert(ai_link_encode(&f,b,AI_LINK_MAX_FRAME,&n));return n;
}
static void test_receiver(void){
  const ai_link_safety_t safe={true,true,true,true,true,true,false};
  ai_link_receiver_t receiver={0};
  ai_link_advisory_t a;
  uint8_t bytes[AI_LINK_MAX_FRAME];
  poison(&a);assert(!ai_link_current_advisory(&receiver,0,&safe,&a));assert_zero(&a);
  ai_link_frame_t f=advisory(150000);f.seq=65534;
  size_t n=wire_frame(f,bytes);
  assert(ai_link_receive_advisory(&receiver,bytes,n,180000,&safe,&a));
  assert(a.desired_vx_mmps==100 && receiver.sequence.last_sequence==65534);
  assert(ai_link_current_advisory(&receiver,250000,&safe,&a));
  poison(&a);assert(!ai_link_current_advisory(&receiver,250001,&safe,&a));assert_zero(&a);
  assert(!ai_link_current_advisory(&receiver,250000,&safe,&a)); /* cannot revive */
  poison(&a);assert(!ai_link_receive_advisory(&receiver,bytes,n,180000,&safe,&a));assert_zero(&a);
  assert(receiver.sequence.last_sequence==65534); /* timeout preserves replay history */
  f.seq=65535;f.timestamp_us=270000;n=wire_frame(f,bytes);
  assert(ai_link_receive_advisory(&receiver,bytes,n,280000,&safe,&a));
  bytes[11]^=1;poison(&a);
  assert(!ai_link_receive_advisory(&receiver,bytes,n,280001,&safe,&a));assert_zero(&a);
  assert(!ai_link_current_advisory(&receiver,280001,&safe,&a));
  assert(receiver.sequence.last_sequence==65535); /* corruption does not reset history */
  f.seq=0;f.timestamp_us=300000;n=wire_frame(f,bytes);
  assert(ai_link_receive_advisory(&receiver,bytes,n,300100,&safe,&a)); /* sequence wrap */
  f.seq=65535;n=wire_frame(f,bytes);poison(&a);
  assert(!ai_link_receive_advisory(&receiver,bytes,n,300100,&safe,&a));assert_zero(&a);
  f.seq=32768;n=wire_frame(f,bytes);
  assert(!ai_link_receive_advisory(&receiver,bytes,n,300100,&safe,&a)); /* ambiguous half range */
  f.seq=1;f.timestamp_us=400000;n=wire_frame(f,bytes);
  assert(!ai_link_receive_advisory(&receiver,bytes,n,399999,&safe,&a));
  assert(receiver.sequence.last_sequence==0); /* rejected timestamp does not consume seq */
  assert(ai_link_receive_advisory(&receiver,bytes,n,400000,&safe,&a));

  for(unsigned i=0;i<7;i++){
    ai_link_receiver_reset(&receiver);
    f=advisory(500000);f.seq=5;n=wire_frame(f,bytes);
    assert(ai_link_receive_advisory(&receiver,bytes,n,500000,&safe,&a));
    ai_link_safety_t unsafe=safe;
    switch(i){
      case 0:unsafe.rc_link_present=false;break;
      case 1:unsafe.pilot_assist_mode=false;break;
      case 2:unsafe.armed_by_pilot=false;break;
      case 3:unsafe.down_range_valid=false;break;
      case 4:unsafe.optical_flow_valid=false;break;
      case 5:unsafe.battery_ok=false;break;
      default:unsafe.fc_failsafe_active=true;break;
    }
    poison(&a);assert(!ai_link_current_advisory(&receiver,500001,&unsafe,&a));assert_zero(&a);
    assert(!ai_link_current_advisory(&receiver,500002,&safe,&a));
    assert(!ai_link_receive_advisory(&receiver,bytes,n,500002,&safe,&a)); /* replay after recovery */
    f.seq=6;n=wire_frame(f,bytes);
    assert(!ai_link_receive_advisory(&receiver,bytes,n,500003,&unsafe,&a));
    assert(receiver.sequence.last_sequence==5);
    assert(ai_link_receive_advisory(&receiver,bytes,n,500004,&safe,&a));
  }

  ai_link_receiver_reset(&receiver);
  f=advisory(UINT32_MAX-2000u);f.seq=10;n=wire_frame(f,bytes);
  assert(ai_link_receive_advisory(&receiver,bytes,n,UINT32_MAX-1000u,&safe,&a));
  assert(ai_link_current_advisory(&receiver,5000,&safe,&a)); /* both clocks wrap */
  poison(&a);assert(!ai_link_current_advisory(&receiver,100000,&safe,&a));assert_zero(&a);
  f=advisory(600000);f.seq=11;n=wire_frame(f,bytes);
  assert(ai_link_receive_advisory(&receiver,bytes,n,600000,&safe,&a));
  assert(!ai_link_current_advisory(&receiver,600001,NULL,&a));assert_zero(&a);
  assert(!ai_link_current_advisory(&receiver,600002,&safe,&a));
  f.seq=12;n=wire_frame(f,bytes);
  assert(ai_link_receive_advisory(&receiver,bytes,n,600003,&safe,&a));
  assert(!ai_link_receive_advisory(&receiver,bytes,n,600004,&safe,NULL));
  assert(!ai_link_current_advisory(&receiver,600004,&safe,&a));
  poison(&a);assert(!ai_link_receive_advisory(NULL,bytes,n,600004,&safe,&a));assert_zero(&a);
  poison(&a);assert(!ai_link_current_advisory(NULL,600004,&safe,&a));assert_zero(&a);
  poison(&a);assert(!ai_link_accept_advisory(NULL,600004,&safe,&a));assert_zero(&a);
  ai_link_receiver_reset(NULL);
  puts("ai_link_receiver: PASS atomic replay/CRC/safety acceptance, 7 safety transitions, silence expiry, no revival, sequence/timestamp wrap, null and zero-output rejection");
}
/* FC receiver state survives a companion restart. A change in the
 * companion's clock or sequence is not authority to reset that state. */
static void test_restart_and_radio_loss(void){
  ai_link_safety_t safety={true,true,true,true,true,true,false};
  ai_link_receiver_t state={0};
  ai_link_advisory_t advice;
  uint8_t bytes[AI_LINK_MAX_FRAME];
  ai_link_frame_t f=advisory(UINT32_MAX-7u);
  f.seq=42;
  size_t n=wire_frame(f,bytes);
  assert(ai_link_receive_advisory(&state,bytes,n,UINT32_MAX-5u,&safety,&advice));
  for(unsigned i=0;i<256;i++){
    poison(&advice);
    assert(!ai_link_receive_advisory(&state,bytes,n,i,&safety,&advice));
    assert_zero(&advice);
    assert(!ai_link_current_advisory(&state,i,&safety,&advice));
    assert_zero(&advice);
  }
  f=advisory(256);
  f.seq=0; /* companion reset, syntactically fresh timestamp */
  n=wire_frame(f,bytes);
  poison(&advice);
  assert(!ai_link_receive_advisory(&state,bytes,n,256,&safety,&advice));
  assert_zero(&advice);
  assert(state.sequence.last_sequence==42);
  f.seq=43;
  n=wire_frame(f,bytes);
  assert(ai_link_receive_advisory(&state,bytes,n,257,&safety,&advice));
  safety.rc_link_present=false;
  safety.fc_failsafe_active=true;
  assert(!ai_link_current_advisory(&state,258,&safety,&advice));
  assert_zero(&advice);
  safety.rc_link_present=true;
  safety.fc_failsafe_active=false;
  assert(!ai_link_current_advisory(&state,259,&safety,&advice));
  assert_zero(&advice);
  assert(!ai_link_receive_advisory(&state,bytes,n,260,&safety,&advice));
  assert_zero(&advice);
  puts("ai_link_receiver: PASS 256 repeats across clock wrap, sequence rollback, radio loss and failsafe recovery");
}
int main(void){
  test_restart_and_radio_loss();
  test_receiver();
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
