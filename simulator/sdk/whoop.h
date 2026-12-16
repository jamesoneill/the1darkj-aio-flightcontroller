#ifndef WHOOP_SIM_H
#define WHOOP_SIM_H
/* Virtual sensor API v1, ordered exactly as sdk/policy.js. All data is synthetic. */
#include <stdio.h>
typedef struct {
    int time_ms,range_mm,flow_vx,flow_vy,flow_valid,range_valid,odom_x,odom_z;
    int gnss_x,gnss_z,gnss_valid,yaw_mrad,pitch_mrad,roll_mrad,battery_mv;
    int rc,assist,camera_valid,camera_ms,pilot_video,accel_x,accel_y,accel_z;
    int gyro_x,gyro_y,gyro_z,range_ms,flow_ms,gnss_ms;
} sensor_t;
typedef struct { int forward_mm_s,right_mm_s,yaw_mrad_s,confidence; } advice_t;
advice_t suggest(sensor_t sample);
static int policy_main(void) {
    for (;;) {
        int v[29];
        for (int i=0;i<29;i++) if (scanf("%d",&v[i])!=1) return (i==0 && feof(stdin))?0:2;
        sensor_t s={v[0],v[1],v[2],v[3],v[4],v[5],v[6],v[7],v[8],v[9],
                    v[10],v[11],v[12],v[13],v[14],v[15],v[16],v[17],v[18],v[19],
                    v[20],v[21],v[22],v[23],v[24],v[25],v[26],v[27],v[28]};
        advice_t a=suggest(s);
        if (printf("%d %d %d %d\n",a.forward_mm_s,a.right_mm_s,a.yaw_mrad_s,a.confidence)<0 || fflush(stdout))return 3;
    }
}
#endif
