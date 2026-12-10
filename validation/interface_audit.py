#!/usr/bin/env python3
"""Static cross-sheet contract audit; not KiCad ERC, electrically modeled release blocker register."""
import csv,json,re
from pathlib import Path
D=Path(__file__).resolve().parent;ROOT=D.parent
S=ROOT/'integrated'
seen={}
for p in S.glob('0*.kicad_sch'):
 for n in set(re.findall(r'\(global_label "([^"\\]+)"',p.read_text())):seen.setdefault(n,[]).append(p.stem)
req={
 'Battery+ through current shunt':(['BAT_CELL'],['01-battery-reservoir','08-current-monitor']),'High-side shunt output to consumers':(['VBAT'],['02-regulated-power','07-four-esc','08-current-monitor']),
 'Flight rail 3.3V':(['+3V3_FC'],['02-regulated-power','03-flight-imu','04-flow-tof']),
 'Battery ADC':(['BAT_ADC'],['02-regulated-power','03-flight-imu']),
 'Current ADC':(['CURR_ADC'],['03-flight-imu','08-current-monitor']),
 'DSHOT motor 1':(['DSHOT1'],['03-flight-imu','07-four-esc']),
 'DSHOT motor 2':(['DSHOT2'],['03-flight-imu','07-four-esc']),
 'DSHOT motor 3':(['DSHOT3'],['03-flight-imu','07-four-esc']),
 'DSHOT motor 4':(['DSHOT4'],['03-flight-imu','07-four-esc']),
 'Down optical flow SPI':(['PMW_CS_N','SPI2_SCK','SPI2_MISO','SPI2_MOSI'],['03-flight-imu','04-flow-tof']),
 'Down range ToF bus':(['I2C2_SCL','I2C2_SDA','TOF_DOWN_XSHUT'],['03-flight-imu','04-flow-tof']),
 'Video enable':(['VIDEO_EN'],['02-regulated-power','03-flight-imu']),
 'Pilot CVBS to video OSD':(['PILOT_TO_OSD'],['05-camera-tap','09-analogue-osd']),
 'Analogue 5V to camera+VTX':(['+5V_VIDEO'],['02-regulated-power','09-analogue-osd']),
 'OSD SPI select':(['OSD_CS_N'],['03-flight-imu','09-analogue-osd']),
 'VTX SmartAudio control':(['VTX_CTRL'],['03-flight-imu','09-analogue-osd']),
 'ELRS CRSF flight UART TX':(['FC_ELRS_TX'],['03-flight-imu','10-elrs-rf']),
 'ELRS CRSF flight UART RX':(['FC_ELRS_RX'],['03-flight-imu','10-elrs-rf']),
 'GNSS flight UART TX':(['FC_GPS_TX'],['03-flight-imu','11-gnss']),
 'GNSS flight UART RX':(['FC_GPS_RX'],['03-flight-imu','11-gnss']),
 'USB data':(['USB_DM','USB_DP'],['03-flight-imu','12-usb-protection']),
 'AI power request':(['AI_EN'],['03-flight-imu','13-ai-power-sequencer']),
 'AI power and SWD isolation':(['AI_AUX_ENABLE_FROM_SEQUENCER'],['06-vision-memory','13-ai-power-sequencer']),
 'FC -> AI control UART':(['FC_AI_TX'],['03-flight-imu','14-ai-host-interface']),
 'AI -> FC control UART':(['FC_AI_RX'],['03-flight-imu','14-ai-host-interface']),
 'N6 flash data':(['FLASH_IO0','FLASH_IO1','FLASH_IO2','FLASH_IO3','FLASH_CLK','FLASH_nCS'],['06-vision-memory','14-ai-host-interface']),
 'N6 video sensor interface':(['CAM_D0','CAM_D1','CAM_D2','CAM_D3','CAM_D4','CAM_D5','CAM_D6','CAM_D7','CAM_PCLK'],['05-camera-tap','14-ai-host-interface']),
 }
results=[]
for title,(nets,need) in req.items():
    missing={n:sorted(set(need)-set(seen.get(n,[]))) for n in nets}
    passed=all(not v for v in missing.values())
    results.append({'title':title,'nets':nets,'expected':need,'observed':{n:sorted(seen.get(n,[])) for n in nets},'pass':passed,'missing_sections':missing,'scope':'STATIC CONNECTIVITY ONLY: no real electrical check or functionality'})
with (D/'interface-gates.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['Interface','Status','Required sections','Global nets','Missing sections'])
 for r in results:w.writerow([r['title'],'STATIC PASS' if r['pass'] else 'BLOCKED','; '.join(r['expected']),'; '.join(r['nets']),'; '.join(sorted(set(v for ss in r['missing_sections'].values() for v in ss)))])
missing=[r for r in results if not r['pass']]
report={'checks_total':len(results),'static_connected':len(results)-len(missing),'not_yet_connected':len(missing),'results':results,
 'native_erc':'NOT RUN','pcb_drc':'NOT RUN','hardware_bringup':'NOT RUN','fabrication_ready':False}
(D/'interface-audit.json').write_text(json.dumps(report,indent=2)+'\n')
assert [r for r in results if r['title']=='Battery+ through current shunt'][0]['pass']
assert [r for r in results if r['title']=='Current ADC'][0]['pass']
assert all([r for r in results if r['title']==f'DSHOT motor {i}'][0]['pass'] for i in range(1,5))
print('Static interface audit',len(results)-len(missing),'cross-sheet connections present;',len(missing),'unconnected design interfaces.')
for r in missing:print('  BLOCKED',r['title'])
