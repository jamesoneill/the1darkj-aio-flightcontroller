/*
 * Issue 18 offline compile probe. Local identity only, no manufacturer
 * registration or gyro orientation claim. Never load this on a board.
 */
#pragma once
#include "../../../pilot015/betaflight-resources.h"
/* Audit the reservation without exposing a video control pin to the target. */
#if defined(WHOOP_CUSTOM_VIDEO_ENABLE_PIN) || !defined(WHOOP_RESERVED_VIDEO_DISABLE_PIN)
#error "Unexpected pilot video control assignment"
#endif
#undef WHOOP_RESERVED_VIDEO_DISABLE_PIN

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
/* ST DS12385 Rev 8 p.1. Betaflight defaults to 800 kHz. */
#define I2C2_CLOCKSPEED 400

#ifdef WHOOP_B0_BENCH
#undef MOTOR1_PIN
#undef MOTOR2_PIN
#undef MOTOR3_PIN
#undef MOTOR4_PIN
#undef TIMER_PIN_MAPPING
#endif
