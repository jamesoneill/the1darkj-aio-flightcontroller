#!/usr/bin/env python3
"""Provisional quantity plan, not complete costed BOM. Exact part numbers, variants and supply are gated."""
from pathlib import Path
import csv,json
P=Path(__file__).resolve().parent
rows=[
 ('Flight','AT32F435CGU7',1,'Schematic; pin table; no target compile','No','Flight MCU 3.3V'),
 ('Flight','ICM-42688-P gyro',1,'Schematic; calibration not tested','No','SPI IMU'),
 ('ESC','EFM8BB51F16G-C-QFN20',4,'Schematic only; flash not built','No','Four 8051 ESC controllers'),
 ('ESC','AO3401A P-MOSFET',12,'Source checked; thermal unqualified','No','Three high-side switches × four motors'),
 ('ESC','IRLML6244 N-MOSFET',12,'Source checked; thermal unqualified','No','Three low-side switches × four motors'),
 ('Battery','1mΩ high-side shunt',1,'Part number and 2W hot-rating TBD','No','Kelvin copper must be reviewed'),
 ('Battery','INA180A3IDBVR SOT23-5 A',1,'Pin-level draft; not validated','No','Gain 100 ADC readout'),
 ('Battery','6SVPC220MV 220uF 6.3V',1,'Manufacturer updated candidate; spike margin unverified','No','Capacitor across VBAT and GND'),
 ('Flight power','TPS63802 buck-boost 3.3V',1,'Connected circuit; no rail measurement','No','FC, gyro sensor supply source'),
 ('Video power','TPS61023 boost 5V',1,'Connected circuit; real load not characterized','No','Camera and analogue VTX supply'),
 ('Radio','ESP8285 for ELRS',1,'Hardware not integrated','No','ExpressLRS control MCU candidate'),
 ('Radio','SX1280 RF transceiver',1,'Hardware not integrated','No','2.4GHz radio candidate'),
 ('Radio','RF PA/LNA/antenna matching network',1,'No PCB RF circuit; component set TBD','No','Depends on chosen receiver reference'),
 ('Radio','2.4GHz antenna and matching',1,'Not selected','No','External tiny antenna; SWR verification'),
 ('GNSS','u-blox MIA-M10Q',1,'Hardware not integrated','No','GNSS RF front-end candidate'),
 ('GNSS','GNSS patch + carrier + coax',1,'RF design not validated','No','Canopy mounted antenna with ground plane'),
 ('Video','THS7314 analogue buffer',1,'Partial native capture circuit','No','Tap existing FPV camera; pilot path preserved'),
 ('Video','TVP5150AM1 decoder',1,'Partial native capture circuit; crystal TBD','No','Digital video feed to AI'),
 ('Video','AT7456E OSD',1,'OSD circuit absent','No','Existing camera → OSD → analogue VTX'),
 ('AI','STM32N657Z0H3Q',1,'VFBGA142 pin study; MCU and power sequencing incomplete','No','NPU, vision inference'),
 ('AI','32MiB QSPI NOR flash',1,'Prototype W25Q256JVEIQ; production MPN TBD','No','FSBL, models and recovery data'),
 ('AI','1.8V auxiliary converter',1,'Partial circuit only; whole power sequencing absent','No','STM32N6 analogue domains'),
 ('AI','Internal SMPS inductor and core output capacitors',1,'Reference BOM not final','No','N6 0.81/0.89 V domain'),
 ('Down sensors','PMW3901 optical flow + lens',1,'Schematic; driver absent','No','Downward motion estimate'),
 ('Down sensors','VL53L1X downward ToF',1,'Schematic; driver bridge TBD','No','Range scale and altitude'),
 ('Front sensors','VL53L1X front ToF',0,'Optional DNP by default','No','No rear/side/up heads'),
 ('User harness','Analogue FPV camera',0,'EXTERNAL existing camera reused','No','0 new cameras per board unless needed'),
 ('User harness','Analogue VTX',0,'EXTERNAL existing VTX reused','No','Powered from onboard 5V boost'),
 ('Mechanical','AIO six-layer fabricated PCB',1,'Copper layer count is proposed only; no routed PCB','No','33mm original, 40mm study; HDI likely required'),
 ('Programming','SWD/C2/USART recovery pads',1,'Mixed prototype pads; system harness TBD','No','Four board traceability'),
]
with (P/'four-board-build-matrix.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['Group','Part/function','Per board fitted target','For 4 boards','Design status','Order approved','Notes'])
 for group,part,num,status,order,note in rows:w.writerow([group,part,num,num*4,status,order,note])
# Each board has independent traceability and qualification blanks; design serials only.
checks=['Visual, polarity and solder mask','Shunt continuity / no bypass','Power supply initial current-limited startup','3V3 logic rail 2.8..4.2V input','5V camera rail 2.8..4.2V input','AI 0.81/0.89V and 1.8V sequenced startup/shutdown','AI disconnected during FC boot','FC USB/SWD recovery','EFM8 C2 programmer all four ESCs','Bluejay correct pin layout, actual PWM deadtime','Gyro SPI and calibration','PMW3901 & VL53L1X measurement valid','ELRS radio bind and range/failsafe','GNSS fix with video + motors on','Analog pilot image stable AI on and off','VTX filter and OSD overlay','ESC propeller-free no-load throttle test','Motors hot/regen/battery transient scope','20A shunt and cell thermal budget','AI stale/fault override cutout','Controlled hover with props guarded','Log power and endurance per cell type','Recovery after firmware failure']
with (P/'unit-validation-records.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['Serial','Test','Status (PASS/FAIL/NOT_RUN)','Measured value','Fixture or evidence link','Operator','Date'])
 for serial in ['P1-001','P1-002','P1-003','P1-004']:
  for check in checks:w.writerow([serial,check,'NOT_RUN','','','',''])
(P/'purchasing-hold.json').write_text(json.dumps({'quantity':4,'plan':'ONE AIO PCB per airframe','spare_boards':0,'any_orders_placed':False,'fully_costed_bom':False,'purchase_approved':False,
 'note':'This list contains placeholder integration lines and DNP options; no exact assembly CPL/Gerber/PCB quote or four airframes can be ordered safely.'},indent=2)+'\n')
print('Build matrix',len(rows),'lines; validation',len(checks)*4,'blank test records')
