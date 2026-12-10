/* Deterministic host-side adversarial regression, NOT embedded-flight validation. */
#include "ai_link.h"
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
static uint32_t seed = 0x4A616D31u;
static uint32_t rand32(void) { seed ^= seed << 13; seed ^= seed >> 17; seed ^= seed << 5; return seed; }
int main(void) {
  ai_link_frame_t source={0}, decoded={0};
  source.type=AI_LINK_ADVISORY_TYPE; source.seq=65534;
  source.timestamp_us=0xFFFFFF00u; source.payload_size=7;
  source.payload[0]=10;source.payload[2]=2;source.payload[4]=2;source.payload[6]=70;
  uint8_t valid[AI_LINK_MAX_FRAME]={0}, altered[AI_LINK_MAX_FRAME]={0}, encoded[AI_LINK_MAX_FRAME]={0};
  size_t validlen=0;
  assert(ai_link_encode(&source,valid,sizeof valid,&validlen));
  assert(ai_link_decode(valid,validlen,&decoded));
  /* Random corruptions should never cause memory errors; any accepted frame must round-trip. */
  for(unsigned i=0;i<100000;++i) {
    memcpy(altered,valid,validlen);
    size_t n=rand32()%(AI_LINK_MAX_FRAME+1u);
    if ((i&3u)==0u) n=validlen;
    for (unsigned j=0;j<(i%5u)+1u;++j) altered[rand32()%AI_LINK_MAX_FRAME]^=(uint8_t)(1u<<(rand32()%8u));
    if (ai_link_decode(altered,n,&decoded)) {
      size_t z=0;
      assert(ai_link_encode(&decoded,encoded,sizeof encoded,&z));
      assert(z==n && memcmp(encoded,altered,n)==0);
    }
  }
  ai_link_safety_t ok={.rc_link_present=true,.pilot_assist_mode=true,.armed_by_pilot=true,.down_range_valid=true,
    .optical_flow_valid=true,.battery_ok=true,.fc_failsafe_active=false};
  ai_link_advisory_t advice={0};
  assert(ai_link_accept_advisory(&source,0xFFFFFF80u,&ok,&advice));
  ai_link_safety_t x=ok;x.rc_link_present=false;assert(!ai_link_accept_advisory(&source,0xFFFFFF80u,&x,&advice));
  x=ok;x.pilot_assist_mode=false;assert(!ai_link_accept_advisory(&source,0xFFFFFF80u,&x,&advice));
  x=ok;x.armed_by_pilot=false;assert(!ai_link_accept_advisory(&source,0xFFFFFF80u,&x,&advice));
  x=ok;x.down_range_valid=false;assert(!ai_link_accept_advisory(&source,0xFFFFFF80u,&x,&advice));
  x=ok;x.optical_flow_valid=false;assert(!ai_link_accept_advisory(&source,0xFFFFFF80u,&x,&advice));
  x=ok;x.battery_ok=false;assert(!ai_link_accept_advisory(&source,0xFFFFFF80u,&x,&advice));
  x=ok;x.fc_failsafe_active=true;assert(!ai_link_accept_advisory(&source,0xFFFFFF80u,&x,&advice));
  puts("ai_link_fuzz: PASS 100000 frame mutations, roundtrip invariant and 7 safety flag rejections");
}
