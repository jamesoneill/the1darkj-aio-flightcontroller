#!/usr/bin/env python3
"""Stable relative KiCad library tables and unresolved footprint list. Does not fake missing footprints."""
from pathlib import Path
import re,csv
ROOT=Path(__file__).resolve().parent
parent=ROOT.parent
sym={'Whoop_PowerEntry':'../rev-a5-source/power-entry/Whoop_PowerEntry.kicad_sym',
 'The1DarkJ_A5_Power':'../rev-a5-source/power-core-a5/The1DarkJ_A5_Power.kicad_sym',
 'AIO_FC':'../rev-a5-source/flight/subsection/vendor/AIO_FC.kicad_sym',
 'Whoop_Sensors':'../rev-a5-source/sensors/Whoop_Sensors.kicad_sym',
 'WhoopVision':'../rev-a5-source/vision/native/WhoopVision.kicad_sym',
 'The1DarkJ_ESC4':'../esc/The1DarkJ_ESC4.kicad_sym',
 'The1DarkJ_Current':'../monitor/The1DarkJ_Current.kicad_sym',
 'Device':'../rev-a5-source/flight/subsection/vendor/Device.kicad_sym',
 'Connector':'../rev-a5-source/flight/subsection/vendor/Connector.kicad_sym',
 'power':'../rev-a5-source/flight/subsection/vendor/power.kicad_sym'}
for name,path in sym.items(): assert (ROOT/path).exists(),path
fpts={
 'Whoop_PowerEntry':'../rev-a5-source/power-entry/Whoop_PowerEntry.pretty',
 'Capacitor_SMD':'../rev-a5-source/sensors/vendor/Capacitor_SMD.pretty',
 'Resistor_SMD':'../rev-a5-source/flight/subsection/vendor/Resistor_SMD.pretty',
 'Package_LGA':'../rev-a5-source/flight/subsection/vendor/Package_LGA.pretty',
 'TestPoint':'../rev-a5-source/flight/subsection/vendor/TestPoint.pretty',
 'Crystal':'../rev-a5-source/flight/subsection/vendor/Crystal.pretty',
 'AIO_FC':'../rev-a5-source/flight/subsection/AIO_FC.pretty',
 'Whoop_Sensors':'../rev-a5-source/sensors/Whoop_Sensors.pretty',
 'Sensor_Distance':'../rev-a5-source/sensors/vendor/Sensor_Distance.pretty',
 'Package_TO_SOT_SMD':'../rev-a5-source/sensors/vendor/Package_TO_SOT_SMD.pretty',
 'Package_SO':'../rev-a5-source/vision/native/vendor/Package_SO.pretty',
 'Package_QFP':'../rev-a5-source/vision/native/vendor/Package_QFP.pretty',
 'Package_SON':'../rev-a5-source/vision/native/vendor/Package_SON.pretty',
 'WhoopAIO':'../esc/WhoopAIO.pretty'}
for name,path in fpts.items(): assert (ROOT/path).is_dir(),path
lib=lambda d,k: f'(lib (name "{k}") (type "KiCad") (uri "${{KIPRJMOD}}/{d[k]}") (options "") (descr "source snapshot / engineering draft"))'
(ROOT/'sym-lib-table').write_text('(sym_lib_table (version 7)\n'+'\n'.join(' '+lib(sym,s) for s in sym)+'\n)\n')
(ROOT/'fp-lib-table').write_text('(fp_lib_table (version 7)\n'+'\n'.join(' '+lib(fpts,s) for s in fpts)+'\n)\n')
refs=set()
for p in ROOT.glob('0*.kicad_sch'):
 refs.update(s for s in re.findall(r'\(property "Footprint" "([^"]+)"',p.read_text()) if ':' in s)
status=[]
for ref in sorted(refs):
 prefix,basename=ref.split(':',1)
 direct=(ROOT/fpts[prefix]/(basename+'.kicad_mod')) if prefix in fpts else None
 if direct and direct.exists():v='BUNDLED_FILE_PRESENT'
 elif prefix in fpts:v='REFERENCE_USES_SYSTEM_KICAD_LIB_OR_MISSING_FOOTPRINT'
 else:v='NO_LIBRARY_TABLE_ENTRY / CUSTOM FOOTPRINT MISSING'
 status.append((ref,v,str(direct.relative_to(ROOT)) if direct and direct.exists() else ''))
with (ROOT/'footprint-resolution.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['Footprint ref','Resolution status','Bundled path if any']);w.writerows(status)
print('Footprint references',len(status),'bundled',sum(s[1]=='BUNDLED_FILE_PRESENT' for s in status),'unresolved',sum(s[1]!='BUNDLED_FILE_PRESENT' for s in status))
for s in status:
 if s[1]!='BUNDLED_FILE_PRESENT':print('  HOLD',s[0],s[1])
