#include "whoop.h"
static int clip(int v,int lim){return v>lim?lim:v< -lim?-lim:v;}
advice_t suggest(sensor_t s){
    int goal=s.time_ms<10000?3000:0;
    int error=goal-s.odom_z;
    advice_t a={clip(error,400),clip(-s.odom_x,200),0,95};
    return a;
}
int main(void){return policy_main();}
