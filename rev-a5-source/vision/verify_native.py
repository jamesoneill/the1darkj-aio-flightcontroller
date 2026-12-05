#!/usr/bin/env python3
"""Review actual KiCad-exported connectivity against independently transcribed source facts.
This is a subsection connectivity check, NOT an ERC waiver or production qualification.
"""
from pathlib import Path
import xml.etree.ElementTree as ET
import json,csv,re,hashlib
from collections import Counter
R=Path(__file__).resolve().parent
checks=[]
def check(name,ok,detail=''):
 checks.append({'check':name,'pass':bool(ok),'detail':detail})
 if not ok: raise AssertionError(name+': '+detail)
def readnet(base):
 root=ET.parse(R/'native'/(base+'.xml')).getroot()
 nets={n.attrib['name'].lstrip('/'): {(x.attrib['ref'],x.attrib['pin']) for x in n.findall('node')} for n in root.findall('./nets/net')}
 pins={p.attrib['part']:{x.attrib['num']:x.attrib['name'] for x in p.findall('./pins/pin')} for p in root.findall('./libparts/libpart')}
 return root,nets,pins
cap,cn,cp=readnet('vision-capture');pow,pn,pp=readnet('vision-power-memory')
# These facts are independently copied from manufacturer pin-function tables, not build_vision.py.
golden={
'TVP5150AM1PBS':{'1':'AIP1A','2':'AIP1B','3':'PLL_AGND','4':'PLL_AVDD','5':'XTAL1','6':'XTAL2','7':'AGND','8':'RESETB','9':'SCLK','10':'IO_DVDD','11':'YOUT7/I2CSEL','12':'YOUT6','13':'YOUT5','14':'YOUT4','15':'YOUT3','16':'YOUT2','17':'YOUT1','18':'YOUT0','19':'DGND','20':'DVDD','21':'SCL','22':'SDA','23':'FID','24':'VSYNC','25':'HSYNC','26':'AVID','27':'INTREQ','28':'PDN','29':'REFP','30':'REFM','31':'CH_AGND','32':'CH_AVDD'},
'THS7314D':{'1':'CH1_IN','2':'CH2_IN','3':'CH3_IN','4':'VS+','5':'GND','6':'CH3_OUT','7':'CH2_OUT','8':'CH1_OUT'},
'TMUX1072RUT':{'1':'SEL1','2':'NO1','3':'GND','4':'NO2','5':'SEL2','6':'OE_N','7':'COM2','8':'NC2','9':'VCC','10':'NC1','11':'COM1','12':'FAULT_N'},
'SN74LVC1G125DCK':{'1':'OE_N','2':'A','3':'GND','4':'Y','5':'VCC'},
'TPS62823DLC':{'1':'EN','2':'FB','3':'AGND','4':'NC','5':'PGND','6':'SW','7':'VIN','8':'PG'},
'W25Q256JV_WSON8':{'1':'CS_N','2':'IO1','3':'IO2','4':'GND','5':'IO0','6':'CLK','7':'IO3','8':'VCC'}}
allp=cp|pp
for part,pins in golden.items():check('Exported pin-function map: '+part,allp.get(part)==pins,'Source register S4/S5/S6/S7/S8/S9; short aliases explicitly defined in schematic.')
# Endpoints establish actual connectivity, including branch separation and termination placement.
expected={
'CAM_CVBS':{('R301','1'),('C301','1'),('C302','1')},
'TAP_PILOT_IN':{('C301','2'),('U301','1')},
'TAP_AI_IN':{('C302','2'),('U301','2')},
'PILOT_BUFFER_OUT':{('U301','8'),('R302','1')},
'PILOT_TO_OSD':{('R302','2'),('R303','1')},
'AI_BUFFER_OUT':{('U301','7'),('R304','1')},
'AI_BUFFER_SOURCE':{('R304','2'),('U302','11')},
'AI_CVBS_CONNECTED':{('U302','10'),('R305','1')},
'AI_CVBS_DIV':{('R305','2'),('R306','1'),('C303','1')},
'DEC_AIP1A':{('C303','2'),('U303','1')},
'DEC_AIP1B':{('C304','1'),('U303','2')},
'CAM_PCLK':{('U304','4'),('R309','1')},
'DEC_SCLK':{('U303','9'),('U304','2')},
'CAM_CLK_DISABLE':{('U304','1'),('R308','1')},
'DEC_REFP':{('U303','29'),('C305','1'),('C307','1')},
'DEC_REFM':{('U303','30'),('C306','1'),('C307','2')},
'DEC_RESET_N':{('U303','8'),('R310','1')},
'DEC_PDN':{('U303','28'),('R311','1')}}
for n,ends in expected.items():check('Exported net: '+n,cn.get(n)==ends,str(sorted(cn.get(n,[]))))
for d,p in enumerate(['18','17','16','15','14','13','12','11']):
 ends={('U303',p)}
 if d==7:ends.add(('R314','1'))
 check('TVP camera bit order D'+str(d),cn.get('CAM_D'+str(d))==ends)
check('Video buffer remains on video rail',('U301','4') in cn.get('3V3_VIDEO',set()) and ('U301','4') not in cn.get('3V3_AI_AUX',set()))
check('AI switch exclusively powered by AI auxiliary rail',('U302','9') in cn.get('3V3_AI_AUX',set()))
check('Decoder 1V8 power pins segregated from 3V3 I/O',('U303','20') in cn.get('1V8_AI_AUX',set()) and ('U303','10') in cn.get('3V3_AI_AUX',set()))
check('Buck input comes from cell rail',('U320','7') in pn.get('VBAT_FILTERED',set()))
check('Buck output is after inductor',('U320','6') in pn.get('AI_1V8_SW',set()) and ('L320','1') in pn.get('AI_1V8_SW',set()) and ('L320','2') in pn.get('1V8_AI_AUX',set()))
for name,p in [('FLASH_nCS','1'),('FLASH_CLK','6'),('FLASH_IO0','5'),('FLASH_IO1','2'),('FLASH_IO2','3'),('FLASH_IO3','7')]:check('NOR pin connection: '+name,('U321',p) in pn.get(name,set()))
# Parse the original primary PDF text's seven-package pin table, taking ONLY the VFBGA142 column.
rx=re.compile(r'^\s*(-|[A-Z]\d{1,2})\s+(-|[A-Z]\d{1,2})\s+(-|[A-Z]\d{1,2})\s+(-|[A-Z]\d{1,2})\s+(-|[A-Z]\d{1,2})\s+(-|[A-Z]\d{1,2})\s+(-|[A-Z]\d{1,2})\s+(\S+)')
raw={}
source_text=R/'sources/stm32n657z0.txt'
if source_text.exists():
 for l in source_text.read_text().splitlines():
  m=rx.match(l)
  if m and m.group(1)!='-':raw[m.group(1)]=m.group(8).split('(')[0]
 check('Source table has 142 distinct bonded ball rows',len(raw)==142)
 check('Wrapped PB4/PB5 table rows identified',raw['L14']=='I/O' and raw['M15']=='I/O')
 raw['L14']='PB4';raw['M15']='PB5'
else:
 raw={r['ball']:r['pin_name'] for r in csv.DictReader((R/'n6-primary-ball-extract.csv').open())}
 check('Archived source extract has 142 ball rows',len(raw)==142)
 check('Archived wrapped PB4/PB5 rows preserved',raw['L14']=='PB4' and raw['M15']=='PB5')
alloc=list(csv.DictReader((R/'n6-pin-allocation.csv').open()))
check('Unique N6 signal balls',len({r['ball'] for r in alloc})==len(alloc))
for row in alloc:
 expected=row['function'] if row['gpio']=='dedicated' else row['gpio']
 check('N6 source ball: '+row['net'],raw.get(row['ball'])==expected,row['ball']+'='+str(raw.get(row['ball'])))
for row in csv.DictReader((R/'n6-power-ball-review.csv').open()):check('N6 source power/system ball '+row['ball'],raw.get(row['ball'])==row['pin_name'])
by={r['net']:r for r in alloc}
check('D5 assigned to required PN9 AF10',by['CAM_D5']['gpio']=='PN9' and by['CAM_D5']['alternate_function']=='AF10')
check('D5 memory-bank voltage is 3.3V',by['CAM_D5']['io_domain']=='VDDIO3' and by['CAM_D5']['proposed_voltage_V']=='3.3')
check('No octal IO4-7 or PSRAM assignment',not any(r['function'] in ['XSPIM_P2_IO4','XSPIM_P2_IO5','XSPIM_P2_IO6','XSPIM_P2_IO7'] for r in alloc))
summary={}
for f in (R/'native').glob('*erc.json'):
 j=json.loads(f.read_text());v=[v for s in j.get('sheets',[]) for v in s.get('violations',[])]
 summary[f.name]={'errors':sum(x['severity']=='error' for x in v),'warnings':sum(x['severity']=='warning' for x in v),'by_type':dict(Counter(x['type'] for x in v))}
report={'scope':'Engineering subsection only. No N6 full schematic, board DRC, fabrication or hardware qualification.', 'tool':'KiCad 10.0.8 exported XML independently reviewed', 'date':'2026-12-04','checks_passed':len(checks),'checks':checks,'erc':summary,'release_approved':False,'open_items':'See release-status.csv and README.md','reviewed_export_sha256':{f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in (R/'native').glob('*.xml')}}
(R/'verification.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'checks_passed':len(checks),'erc':summary,'release_approved':False},indent=2))
