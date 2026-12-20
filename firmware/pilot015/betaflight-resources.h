/*
 * the1DarkJ Nuron AIO Whoop Rev B0. Diagnostic build resource fragment.
 * Reviewed against Betaflight tag 2026.12.1, commit
 * f788303e009a5d3b5f151345db622bd756b0b7e0.
 *
 * Offline targets include this fragment. PB8 is reserved and must never be
 * driven. The target excludes PB8 from the GPIO lookup table. Physical gyro
 * alignment, voltage and current calibration, timing and real sensor bindings
 * remain open. No hardware installation is authorised.
 *
 * This independently written allocation uses Betaflight's configuration API.
 */
#pragma once

#define FC_TARGET_MCU AT32F435G
#define SYSTEM_HSE_MHZ 8

#define USE_ACC
#define USE_GYRO
#define USE_ACC_SPI_ICM42688P
#define USE_GYRO_SPI_ICM42688P
#define GYRO_1_SPI_INSTANCE SPI1
#define GYRO_1_CS_PIN PA4
#define GYRO_1_EXTI_PIN PA15
/* GYRO_1_ALIGN and board orientation: derive from the final placed PCB. */

#define SPI1_SCK_PIN PA5
#define SPI1_SDI_PIN PA6
#define SPI1_SDO_PIN PA7
#define SPI2_SCK_PIN PB13
#define SPI2_SDI_PIN PB14
#define SPI2_SDO_PIN PB15

/* Reserve different DMAMUX channels for each simultaneous client. */
#define SPI1_RX_DMA_OPT 4   /* DMA1 channel5 */
#define SPI1_TX_DMA_OPT 5   /* DMA1 channel6 */
#define SPI2_RX_DMA_OPT 6   /* DMA1 channel7 */
#define SPI2_TX_DMA_OPT 7   /* DMA2 channel1 */

#define USE_MAX7456
#define MAX7456_SPI_INSTANCE SPI2
#define MAX7456_SPI_CS_PIN PB12
/* PB5 is reserved for optional SPI2 blackbox CS; do not enable flash while DNP. */

/* FC-side TX/RX names. Do not interchange PB10 and PB11. */
#define UART1_TX_PIN PA9    /* FC -> integrated ELRS RX */
#define UART1_RX_PIN PA10   /* integrated ELRS TX -> FC */
#define UART1_RX_DMA_OPT 8  /* DMA2 channel2 */
#define UART1_TX_DMA_OPT 9  /* DMA2 channel3 */
#define UART2_TX_PIN PA2    /* FC -> GPS RX */
#define UART2_RX_PIN PB0    /* GPS TX -> FC: MUX6, not PA3 */
#define UART2_TX_DMA_OPT -1 /* IRQ-driven; prove CPU budget */
#define UART2_RX_DMA_OPT -1
#define UART3_TX_PIN PB10   /* FC -> N6 RX */
#define UART3_RX_PIN PB11   /* N6 TX -> FC */
#define UART3_TX_DMA_OPT -1 /* bounded IRQ-driven protocol */
#define UART3_RX_DMA_OPT -1
#define UART7_TX_PIN PB4    /* optional half-duplex VTX control */
#define UART7_TX_DMA_OPT -1
#define UART7_RX_DMA_OPT -1

#define I2C2_SCL_PIN PH2
#define I2C2_SDA_PIN PH3
/* Do NOT define USE_I2C_PULLUP: external pull-ups go to 2.8V. */

#define MOTOR1_PIN PB6
#define MOTOR2_PIN PB7
#define MOTOR3_PIN PA3
#define MOTOR4_PIN PB1
/* index, pin, 1-based occurrence in fullTimerHardware[], DMA option */
#define TIMER_PIN_MAPPING \
    TIMER_PIN_MAP(0, PB6, 1, 0) \
    TIMER_PIN_MAP(1, PB7, 1, 1) \
    TIMER_PIN_MAP(2, PA3, 1, 2) \
    TIMER_PIN_MAP(3, PB1, 2, 3)
/* Tagged AT32F435G/target.h undefines USE_DSHOT_DMAR. Do not claim burst mode. */

#define ADC_VBAT_PIN PA0
#define ADC_CURR_PIN PA1
#define ADC_INSTANCE ADC1
#define ADC1_DMA_OPT 11    /* DMA2 channel5 */

#define LED0_PIN PC13
#define LED0_INVERTED

/* The following are design-contract names, NOT existing Betaflight drivers.
 * Code must explicitly acquire them, set safe startup modes and service them.
 * Do not assume putting these defines in a config adds sensor support.
 */
#define WHOOP_CUSTOM_PMW_SPI_INSTANCE SPI2
#define WHOOP_CUSTOM_PMW_CS_PIN PA8
#define WHOOP_CUSTOM_PMW_RESET_PIN PB9
#define WHOOP_CUSTOM_PMW_MOTION_PIN PB3
#define WHOOP_CUSTOM_TOF_I2C_INSTANCE I2CDEV_2
#define WHOOP_CUSTOM_TOF_DOWN_XSHUT_PIN PC14
#define WHOOP_CUSTOM_TOF_FRONT_XSHUT_PIN PC15
#define WHOOP_CUSTOM_AI_ENABLE_PIN PB2
/* Reserved only. No software video disable path fitted. */
#define WHOOP_RESERVED_VIDEO_DISABLE_PIN PB8
#define WHOOP_OPTIONAL_BLACKBOX_CS_PIN PB5

/* Complete-target gates:
 * - PMW3901 SPI driver, VL53L1X I2C driver, timestamps/quality/fusion integration.
 * - Bound OSD/flow/flash transactions and prove gyro/DShot/CRSF deadlines.
 * - Nonblocking N6 protocol, expiry/manual authority and safe power-off inputs.
 * - Determine USB power-detection policy; PA9 is USART1, not VBUS sensing here.
 * - Full SWD enabled, JTAG PA15/PB3/PB4 released.
 * - Confirm runtime DMA assignments (options10/12/13 intentionally unallocated).
 */
