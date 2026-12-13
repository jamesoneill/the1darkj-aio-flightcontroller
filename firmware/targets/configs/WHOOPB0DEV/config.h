/*
 * Issue 18 offline compile probe. Local identity only, no manufacturer
 * registration or gyro orientation claim. Never load this on a board.
 */
#pragma once
#include "../../../../rev-a5-source/flight/betaflight-resources.h"
/* Keep the schematic connection in the audit, exclude PB8 from firmware. */
#undef WHOOP_CUSTOM_VIDEO_ENABLE_PIN

#if !defined(AT32F435CGU7) && defined(USE_CONFIG)
#error "Build through firmware/targets/build.py for the U7 package"
#endif
#if defined(AT32F435RGT7) || defined(AT32F435Rx)
#error "Wrong MCU package"
#endif
#define BOARD_NAME WHOOPB0DEV
#define MANUFACTURER_ID CUST
#define SERIALRX_UART SERIAL_PORT_USART1
#define SERIALRX_PROVIDER SERIALRX_CRSF
#define GPS_UART SERIAL_PORT_USART2
#define USB_DETECT_PIN NONE

#ifdef WHOOP_B0_BENCH
#undef MOTOR1_PIN
#undef MOTOR2_PIN
#undef MOTOR3_PIN
#undef MOTOR4_PIN
#undef TIMER_PIN_MAPPING
#endif
