#include "ai_link.h"
#include <string.h>
static uint16_t rd16(const uint8_t *p){return (uint16_t)p[0] | ((uint16_t)p[1]<<8);}
static uint32_t rd32(const uint8_t *p){return (uint32_t)p[0] | ((uint32_t)p[1]<<8) | ((uint32_t)p[2]<<16)| ((uint32_t)p[3]<<24);}
static void wr16(uint8_t *p,uint16_t v){p[0]=(uint8_t)v;p[1]=(uint8_t)(v>>8);}
static void wr32(uint8_t *p,uint32_t v){p[0]=(uint8_t)v;p[1]=(uint8_t)(v>>8);p[2]=(uint8_t)(v>>16);p[3]=(uint8_t)(v>>24);}
bool ai_link_new_sequence(ai_link_sequence_tracker_t *state,uint16_t seq){
    if(!state)return false;
    if(!state->initialized){state->last_sequence=seq;state->initialized=true;return true;}
    const uint16_t delta=(uint16_t)(seq-state->last_sequence);
    if(delta==0u || delta>32767u)return false;
    state->last_sequence=seq;return true;
}
uint16_t ai_link_crc16_ccitt(const uint8_t *data, size_t n){
    uint16_t crc=0xFFFF;
    if(!data && n)return 0;
    for(size_t i=0;i<n;i++){
      crc^=(uint16_t)data[i]<<8;
      for(unsigned j=0;j<8;j++) crc=(crc&0x8000u)?(uint16_t)((crc<<1)^0x1021u):(uint16_t)(crc<<1);
    }
    return crc;
}
bool ai_link_encode(const ai_link_frame_t *in,uint8_t*out,size_t cap,size_t*written){
    if(written)*written=0;
    if(!in||!out||!written||in->payload_size>AI_LINK_MAX_PAYLOAD||in->type==0||cap<13u+in->payload_size)return false;
    out[0]=AI_LINK_MAGIC_0;out[1]=AI_LINK_MAGIC_1;out[2]=AI_LINK_VERSION;out[3]=in->type;
    wr16(&out[4],in->seq);wr32(&out[6],in->timestamp_us);out[10]=in->payload_size;
    memcpy(&out[11],in->payload,in->payload_size);
    uint16_t crc=ai_link_crc16_ccitt(out,11u+in->payload_size);
    wr16(&out[11u+in->payload_size],crc);
    *written=13u+in->payload_size;return true;
}
bool ai_link_decode(const uint8_t*b,size_t len,ai_link_frame_t*out){
    if(!b||!out||len<13u||b[0]!=AI_LINK_MAGIC_0||b[1]!=AI_LINK_MAGIC_1||b[2]!=AI_LINK_VERSION||b[3]==0||b[10]>AI_LINK_MAX_PAYLOAD||len!=13u+b[10])return false;
    if(ai_link_crc16_ccitt(b,len-2)!=rd16(&b[len-2]))return false;
    out->type=b[3];out->seq=rd16(&b[4]);out->timestamp_us=rd32(&b[6]);out->payload_size=b[10];
    memset(out->payload,0,sizeof(out->payload));memcpy(out->payload,&b[11],out->payload_size);
    return true;
}
static int16_t readi16(const uint8_t*p){return (int16_t)rd16(p);}
bool ai_link_accept_advisory(const ai_link_frame_t*f,uint32_t now,const ai_link_safety_t*s,ai_link_advisory_t*o){
    if(o)memset(o,0,sizeof(*o));
    if(!f||!s||!o||f->type!=AI_LINK_ADVISORY_TYPE||f->payload_size!=7)return false;
    if(!s->rc_link_present||!s->pilot_assist_mode||!s->armed_by_pilot||!s->down_range_valid||!s->optical_flow_valid||!s->battery_ok||s->fc_failsafe_active)return false;
    /* Unsigned subtraction handles 32-bit timestamp rollover. Future timestamps also reject. */
    if((uint32_t)(now-f->timestamp_us)>AI_LINK_MAX_AGE_US)return false;
    ai_link_advisory_t a={readi16(&f->payload[0]),readi16(&f->payload[2]),readi16(&f->payload[4]),f->payload[6]};
    if(a.desired_vx_mmps<-AI_LINK_LIMIT_MMPS||a.desired_vx_mmps>AI_LINK_LIMIT_MMPS||
       a.desired_vy_mmps<-AI_LINK_LIMIT_MMPS||a.desired_vy_mmps>AI_LINK_LIMIT_MMPS||
       a.desired_yaw_mradps<-AI_LINK_LIMIT_YAW_MRADPS||a.desired_yaw_mradps>AI_LINK_LIMIT_YAW_MRADPS||a.confidence_pct>100u||a.confidence_pct<60u)return false;
    *o=a;return true;
}

void ai_link_receiver_reset(ai_link_receiver_t *state){
    if(state)memset(state,0,sizeof(*state));
}

bool ai_link_receive_advisory(ai_link_receiver_t *state,
                              const uint8_t *bytes,size_t size,uint32_t now,
                              const ai_link_safety_t *safety,ai_link_advisory_t *advice){
    ai_link_frame_t frame;
    ai_link_advisory_t candidate;
    if(advice)memset(advice,0,sizeof(*advice));
    if(!state)return false;
    /* A rejected packet revokes cached advice but must not erase replay history. */
    state->active=false;
    if(!advice || !ai_link_decode(bytes,size,&frame) ||
       !ai_link_accept_advisory(&frame,now,safety,&candidate) ||
       !ai_link_new_sequence(&state->sequence,frame.seq))return false;
    state->accepted_frame=frame;
    state->received_at_us=now;
    state->active=true;
    *advice=candidate;
    return true;
}

bool ai_link_current_advisory(ai_link_receiver_t *state,uint32_t now,
                              const ai_link_safety_t *safety,ai_link_advisory_t *advice){
    if(advice)memset(advice,0,sizeof(*advice));
    if(!state)return false;
    /* Poll both clock age and safety again: UART silence must expire authority.
     * The local receipt limit also prevents a future integration from retaining
     * an advisory longer than one window if timestamp conversion is changed.
     */
    if(!advice || !state->active ||
       (uint32_t)(now-state->received_at_us)>AI_LINK_MAX_AGE_US ||
       !ai_link_accept_advisory(&state->accepted_frame,now,safety,advice)){
        state->active=false;
        return false;
    }
    return true;
}
