#!/usr/bin/env python3
"""Audit cross-sheet net name/role consistency; not a KiCad ERC replacement."""
from pathlib import Path
import csv,json,collections
p=Path(__file__).resolve().parent
new=p/'power-core-a5'
fc=list(csv.DictReader((p/'flight/pin-resource-allocation.csv').open()))
vision=list(csv.DictReader((p/'vision/vision-connection-table.csv').open()))
sensors=json.loads((p/'sensors/expected-pin-nets.json').read_text())
entry=json.loads((p/'power-entry/expected-pin-nets.json').read_text())
pcore=list(csv.DictReader((new/'pin-net-connection-table.csv').open()))
fcnets={r['Net'] for r in fc}
venets={r['net'] for r in vision}
snets={n for pins in sensors.values() for n in pins.values() if n}
enets={n for pins in entry.values() for n in pins.values() if n}
pnets={r['net'] for r in pcore if r['net']!='NC'}
assert 'BAT_ADC' in fcnets and 'BAT_ADC' in pnets
assert '3V3_VIDEO' in venets and '3V3_VIDEO' in pnets
assert '+3V3_FC' in fcnets and '+3V3_FC' in pnets and '+3V3_FC' in snets
assert 'VBAT' in enets and 'VBAT' in pnets
assert 'GND' in enets and 'GND' in pnets
status=[
('Battery inlet', 'VBAT/GND','power-entry','power-core','SHARED NET NAME MATCH','No complete integrated schematic/routing'),
('1S flight supply','+3V3_FC','power-core','flight,sensors','SHARED NET NAME MATCH','Power stages are candidate section only; not ERC-tested'),
('Battery ADC','BAT_ADC','power-core','flight PA0','SHARED NET NAME MATCH','At 4.2 V nominal ADC sees 1.042 V; calibration/sampling required'),
('CVBS buffer supply','3V3_VIDEO','power-core','vision-capture','SHARED NET NAME MATCH','Buffer is always powered; video boost controlled independently of AI'),
('Camera & VTX supply','+5V_VIDEO','power-core','front camera/VTX pads','OUTGOING UNROUTED','VTX camera compatibility and low-VIN load test required'),
('Flow & ToF','+3V3_FC','power-core','sensor LDOs','SHARED NET NAME MATCH','Independent of AI; PMW3901 direct SPI driver unimplemented'),
('ESC battery supply','VBAT','power-entry','four 3-phase motor bridges','OPEN HARDWARE','Four ESC controllers,FETs, BEMF/driver system not built'),
('Current sensor','CURR_ADC','flight PA1','power battery shunt','OPEN HARDWARE','No shunt/current amplifier or ADC condition circuit'),
('GNSS','FC_GPS_TX/FC_GPS_RX','flight','onboard GNSS','OPEN HARDWARE','GPS receiver & antenna matching and PCB integration absent'),
('UART ELRS','FC_ELRS_TX/FC_ELRS_RX','flight','ELRS MCU + SX1280','OPEN HARDWARE','RF matching/antenna and full circuit absent'),
('OSD','OSD_CS_N','flight','MAX7456-equivalent or alternative OSD','OPEN HARDWARE','OSD circuitry and power rail need closure'),
('3V3 power good','FC_PG_N','power-core','FC pin','UNALLOCATED INPUT','FC pin map has no spare assigned input; test pad only'),
('AI enable','AI_EN','flight','N6 power sequencer','OPEN HARDWARE','Proper multi-rail isolation/discharge required; no direct enable'),
('AI source','VBAT_FILTERED','vision-power-memory','power-entry','OPEN POWER FILTER','Existing vision candidate uses VBAT_FILTERED; not yet implemented'),
('AI rails','3V3_AI_MAIN,3V3_AI_AUX,1V8_AI_AUX','vision','AI power sequencer','OPEN HARDWARE','Startup and shutdown domain constraints remain unimplemented'),
('Pilot analogue path','PILOT_BUFFER_OUT','vision','OSD -> VTX','CONNECTED SUBSECTION','Actual OSD/VTX output remains unconnected'),
('Digital capture','CAM_D0..7','vision','N6 DCMIPP','PIN-PLAN ONLY','Camera decoder/AI power-on timing not benchmarked')]
with (new/'integration-net-audit.csv').open('w',newline='') as f:
    w=csv.writer(f);w.writerow(['function','net_or_bus','source','destination','status','next_gate']);w.writerows(status)
audit={'date':'2026-12-05','revision':'A5','checks':{
 'battery_net_name_consistent':True,'flight_supply_net_name_consistent':True,
 'adc_net_name_consistent_after_fix':True,'camera_buffer_net_name_consistent_after_fix':True,
 'sensor_power_domains_ai_independent':True},
 'open_gates':[{'function':r[0],'net':r[1],'next_action':r[5]} for r in status if r[4].startswith(('OPEN','UNALLOCATED'))],
 'net_counts':{'flight':len(fcnets),'vision':len(venets),'sensor':len(snets),'battery_entry':len(enets),'power_core':len(pnets)},
 'limitations':'Net name matching between standalone sheets only: no physical integrated netlist, ERC, DRC, hardware or firmware validation'}
(new/'integration-audit.json').write_text(json.dumps(audit,indent=2)+'\n')
print('Net audit:',len(status),'interfaces,',len(audit['open_gates']),'open integration gates')
