#!/usr/bin/env python3
"""Net-label cross-sheet regression audit for the Rev A7 prototype. Not native KiCad ERC."""
from pathlib import Path
import json, csv, re
D=Path(__file__).resolve().parent; S=D.parent/'integrated'
seen={}
for f in sorted(S.glob('[0-9][0-9]-*.kicad_sch')):
 for n in set(re.findall(r'\(global_label "([^"\\]+)"',f.read_text())):
  seen.setdefault(n,set()).add(f.stem)
req=[
('Battery cell into current shunt','01-battery-reservoir','08-current-monitor',['BAT_CELL']),
('Shunt after to power stage','08-current-monitor','02-regulated-power',['VBAT']),
('Shunt after to motor bridges','08-current-monitor','07-four-esc',['VBAT']),
('Flight always-on 3V3','02-regulated-power','03-flight-imu',['+3V3_FC']),
('Flight sensors supply','02-regulated-power','04-flow-tof',['+3V3_FC']),
('Battery voltage ADC','02-regulated-power','03-flight-imu',['BAT_ADC']),
('Current ADC','08-current-monitor','03-flight-imu',['CURR_ADC']),
('Video power to camera','02-regulated-power','09-analogue-video',['+5V_VIDEO']),
('Video camera to video tap','09-analogue-video','05-camera-tap',['CAM_CVBS']),
('Video pilot output to VTX','05-camera-tap','09-analogue-video',['PILOT_TO_OSD']),
('VTX control UART','03-flight-imu','09-analogue-video',['VTX_CTRL']),
('Gyro power','03-flight-imu','04-flow-tof',['+3V3_FC']),
('Down optical flow SPI','03-flight-imu','04-flow-tof',['PMW_CS_N','SPI2_SCK','SPI2_MOSI','SPI2_MISO']),
('Down rangefinder I2C','03-flight-imu','04-flow-tof',['I2C2_SCL','I2C2_SDA','TOF_DOWN_XSHUT']),
('Flight USB D+/-','03-flight-imu','12-usb-swd',['USB_DP','USB_DM']),
('Flight SWD','03-flight-imu','12-usb-swd',['SWCLK','SWDIO','FC_NRST']),
('GPS UART','03-flight-imu','11-gnss',['FC_GPS_TX','FC_GPS_RX']),
('GPS regulated rail','02-regulated-power','11-gnss',['+3V3_FC']),
('ELRS UART','03-flight-imu','10-elrs-rf',['FC_ELRS_RX','FC_ELRS_TX']),
('AI enable','03-flight-imu','13-ai-supply',['AI_EN']),
('AI reset and power-good','13-ai-supply','14-ai-n6-breakout',['AI_EN','3V3_AI_MAIN','1V8_AI_AON']),
('Flight->AI UART','03-flight-imu','14-ai-n6-breakout',['FC_AI_TX']),
('AI->Flight UART','03-flight-imu','14-ai-n6-breakout',['FC_AI_RX']),
('AI flash bus','06-vision-memory','14-ai-n6-breakout',['FLASH_CLK','FLASH_nCS','FLASH_IO0','FLASH_IO1','FLASH_IO2','FLASH_IO3']),
('AI camera parallel bus','05-camera-tap','14-ai-n6-breakout',['CAM_PCLK','CAM_D0','CAM_D1','CAM_D2','CAM_D3','CAM_D4','CAM_D5','CAM_D6','CAM_D7']),
]
for n in range(1,5):req.append((f'Motor {n} DShot','03-flight-imu','07-four-esc',[f'DSHOT{n}']))
results=[]
for name,a,b,nets in req:
 observed={n:sorted(seen.get(n,[])) for n in nets}
 missing={n:sorted(set([a,b])-seen.get(n,set())) for n in nets if not set([a,b]).issubset(seen.get(n,set()))}
 results.append({'contract':name,'pass_static':not missing,'nets':nets,'expected_sheets':[a,b], 'missing':missing,
                 'scope':'net-label crosswalk ONLY; pinout, RF, ERC, PCB unverified'})
summary={'revision':'A7','date':'2026-12-05','contracts':len(results),'cross_sheet_present':sum(x['pass_static'] for x in results),
 'missing':sum(not x['pass_static'] for x in results),'native_erc':'NOT RUN','pcb_drc':'NOT RUN','physical_built':0,'fabrication_release':False,
 'scoped_out_of_base_build':'MAX7456 OSD omitted to avoid obsolete component; analogue video direct to VTX',
 'evidence':'net labels only, never mechanical or electrical-signoff','results':results}
with (D/'a7-interfaces.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['Contract','Static continuity','Expected sheets','Nets','Missing'])
 for t in results:w.writerow([t['contract'],'YES' if t['pass_static'] else 'MISSING', ' / '.join(t['expected_sheets']),'; '.join(t['nets']),str(t['missing'])])
(D/'a7-interfaces.json').write_text(json.dumps(summary,indent=2)+'\n')
print('cross sheet',summary['cross_sheet_present'],'/',summary['contracts'],'missing',summary['missing'])
for x in results:
 if not x['pass_static']:print('BLOCKED',x['contract'])
