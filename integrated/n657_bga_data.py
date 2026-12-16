"""STM32N657Z0H3Q VFBGA142 ball names and audited interface choices.

Pin-map provenance: LibrePCB stm-db/data/STM32N657Z0HxQ.json,
commit 6f8736f325b1fef9f3e84a2f59325a990896a56a,
blob SHA 67835a88925135b03718fee2ac8422546aab67ab.
Copyright (c) 2020 LibrePCB contributors, MIT license (see LICENSE-STMDB.txt).
MUST validate against the CURRENT ST DS14791/AN5967 before manufacturing.
"""
from __future__ import annotations

PINOUT_TEXT = """
A1=PDR_ON A2=OTG2_ID A3=OTG2_HSDM A4=NC A5=OTG1_HSDM A6=OTG1_TXRTUNE A7=PH0-OSC_IN(PH0) A8=PC8 A9=PC10 A10=PC12 A11=PE13 A12=PE7 A13=PE9 A14=PE0 A15=VSS
B1=PC15-OSC32_OUT(OSC32_OUT) B2=BOOT0 B3=OTG2_HSDP B4=OTG1_ID B5=OTG1_HSDP B6=VDD33USB B7=PH1-OSC_OUT(PH1) B8=PC9 B9=PC11 B10=PH2 B11=PE12 B12=PD1 B13=PE10 B14=PE1 B15=PE2
C1=PC14-OSC32_IN(OSC32_IN) C2=NRST C3=NC C13=PD8 C14=PB0 C15=PE3
D1=VBAT D2=PWR_ON D4=VDDA18USB D5=OTG2_TXRTUNE D6=UCPD1_CC1 D7=UCPD1_CC2 D8=VDDIO4 D9=VSS D10=PE14 D11=PE15 D12=PE8 D14=PN1 D15=PB6
E1=V08CAP E2=PC13 E4=VDDA18AON E12=PB7 E14=PN4 E15=PN8
F1=VDDA18PMU F2=VSSAPMU F3=VFBSMPS F4=VSSAON F12=VDD F14=PN7 F15=PN5
G1=VSSSMPS G2=VSSSMPS G3=VSSSMPS G12=VDD G14=PN9 G15=PN6
H1=VLXSMPS H2=VLXSMPS H3=VLXSMPS H12=VDD H14=PN10 H15=PN2
J1=VDDSMPS J2=VDDSMPS J3=VDDSMPS J12=VSS J14=PN11 J15=PN0
K1=PF4 K2=PF10 K3=PF5 K4=VDDA18PLL K12=VDDIO3 K14=PN12 K15=PN3
L1=PF2 L2=PF14 L4=PF3 L12=VDDIO3 L14=PB4(NJTRST) L15=PA15(JTDI)
M1=PF15 M2=PF7 M4=VSS M5=VDDCORE M6=VDDCORE M7=VDDCORE M8=VDDCORE M9=VDDCORE M10=VSS M11=PA8 M12=VSS M14=PG2 M15=PB5(JTDO/TRACESWO)
N1=PF8 N2=PF11 N3=PF13 N13=PB12 N14=PB11 N15=PB10
P1=PF12 P2=VREF+ P3=VSSA P4=CSI_D1N P5=CSI_CKN P6=CSI_D0N P7=CSI_REXT P8=VDDCSI P9=PG14 P10=PA12 P11=PA9 P12=PA2 P13=PA6 P14=PA1 P15=PG10
R1=VSS R2=VREF- R3=VDDA18ADC R4=CSI_D1P R5=CSI_CKP R6=CSI_D0P R7=VDDA18CSI R8=PA14(JTCK/SWCLK) R9=PA13(JTMS/SWDIO) R10=PA11 R11=PA10 R12=PA5 R13=PG13 R14=PA0 R15=VSS
"""
BALLS = dict(token.split('=', 1) for token in PINOUT_TEXT.split())
assert len(BALLS) == 142, len(BALLS)

# Selection must match real peripheral ALT functions from stm-db, NOT invented
# names derived from package shape. Camera and NOR use different physical balls.
FUNC = {
    'P11': ('DCMIPP_D0', 'CAM_D0'),
    'R11': ('DCMIPP_D1', 'CAM_D1'),
    'A8': ('DCMIPP_D2', 'CAM_D2'),
    'B8': ('DCMIPP_D3', 'CAM_D3'),
    'C14': ('DCMIPP_D4', 'CAM_D4'),
    'G14': ('DCMIPP_D5', 'CAM_D5'),
    'D15': ('DCMIPP_D6', 'CAM_D6'),
    'E12': ('DCMIPP_D7', 'CAM_D7'),
    'K1': ('DCMIPP_HSYNC', 'CAM_HSYNC'),
    'L14': ('DCMIPP_VSYNC', 'CAM_VSYNC'),
    'P13': ('DCMIPP_PIXCLK', 'CAM_PCLK'),
    # DS14791 rev 11, tables 18/20. VDD bank, open drain only.
    # PC11 and PE1 from the A5 proposal are now in use by USART3.
    'N15': ('I2C2_SCL_AF4', 'DEC_SCL'),
    'N14': ('I2C2_SDA_AF4', 'DEC_SDA'),
    'N13': ('GPIO_OD', 'DEC_RESET_N'),
    'A14': ('GPIO_OD', 'DEC_PDN'),
    'L4': ('GPIO_OD', 'AI_TAP_DISABLE'),
    'K3': ('GPIO_OD', 'CAM_CLK_DISABLE'),
    'G15': ('XSPIM_P2_CLK', 'FLASH_CLK'),
    'D14': ('XSPIM_P2_NCS1', 'FLASH_nCS'),
    'H15': ('XSPIM_P2_IO0', 'FLASH_IO0'),
    'K15': ('XSPIM_P2_IO1', 'FLASH_IO1'),
    'E14': ('XSPIM_P2_IO2', 'FLASH_IO2'),
    'F15': ('XSPIM_P2_IO3', 'FLASH_IO3'),
    'B14': ('USART3_TX', 'N657_UART_TX'),
    'B9': ('USART3_RX', 'N657_UART_RX'),
    'R8': ('SWD_CLK', 'AI_SWCLK'),
    'R9': ('SWD_IO', 'AI_SWDIO'),
}

# All fixed-supply balls allocated. Unused GPIO = intentionally NC.
# MIPI-CSI PHY is unused: AN5967 Rev 7, section 3.4/Table 5 permits
# VDDCSI=VSS and requires unused VDDA18CSI=VSS; all CSI signals are NC.
# VDDA18AON and main rail sequencing must be validated together; not derived from a late rail.
FIXED = {
    'PDR_ON':'1V8_AI_AON', 'BOOT0':'AI_BOOT0', 'NRST':'AI_NRST',
    'PWR_ON':'AI_PWR_ON_OUT', 'VBAT':'3V3_AI_MAIN', 'V08CAP':'AI_V08CAP',
    'VDD33USB':'3V3_AI_MAIN', 'VDDIO4':'3V3_AI_MAIN',
    'VDDIO3':'3V3_AI_AUX',  # Quad NOR W25Q256JV shares 3.3V I/O bank
    'VDDA18USB':'1V8_AI_AUX','VDDA18AON':'1V8_AI_AON',
    'VDDA18PMU':'AI_1V8_PMU_FILTERED', 'VSSAPMU':'GND',
    'VFBSMPS':'AI_CORE', 'VSSAON':'GND',
    'VDDA18PLL':'AI_1V8_ANALOG', 'VDD':'3V3_AI_MAIN',
    'VSSSMPS':'GND', 'VLXSMPS':'AI_SMPS_SW',
    'VDDSMPS':'AI_1V8_SMPS_INPUT', 'VSS':'GND',
    'VDDCORE':'AI_CORE', 'VSSA':'GND',
    'VREF+':'AI_1V8_ANALOG','VREF-':'GND',
    'VDDA18ADC':'AI_1V8_ANALOG','VDDA18CSI':'GND',
    'VDDCSI':'GND',
}

NETS = {ball: (FUNC[ball][1] if ball in FUNC else FIXED.get(name)) for ball,name in BALLS.items()}
assert len(set(FUNC)) == len(FUNC)
assert all(BALLS[k] != 'NC' for k in FUNC)
assert len(set(v[1] for v in FUNC.values())) == len(FUNC)
assert sum(BALLS[k]=='NC' for k in BALLS)==2
# The physical camera bus and memory bus must be disjoint.
assert not ({v[1] for v in FUNC.values() if v[1].startswith('CAM_')} &
            {v[1] for v in FUNC.values() if v[1].startswith('FLASH_')})

DATASHEET = 'https://www.st.com/resource/en/datasheet/stm32n657i0.pdf'
UPSTREAM = 'https://github.com/LibrePCB/stm-db/blob/6f8736f325b1fef9f3e84a2f59325a990896a56a/data/STM32N657Z0HxQ.json'
