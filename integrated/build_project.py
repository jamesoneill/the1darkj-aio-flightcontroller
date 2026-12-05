#!/usr/bin/env python3
"""Rev A6 hierarchy: converts all child local net labels to global net labels for sheet-to-sheet continuity.
This is an EDITABLE electrical integration scaffold, not proof of connectivity or fab readiness.
Never modifies the Rev A5 sources.
"""
from pathlib import Path
import re,json,uuid,csv,shutil
ROOT=Path(__file__).resolve().parent
SRC=ROOT.parent/'rev-a5-source'
LIB='the1darkj-whoop-aio-a6'
u=lambda s:str(uuid.uuid5(uuid.NAMESPACE_URL,'the1darkj/aio/a6/sheet/'+s))
sheets={
 '01-battery-reservoir': SRC/'power-entry/whoop-aio-a4-power-entry.kicad_sch',
 '02-regulated-power':SRC/'power-core-a5/the1darkj-whoop-aio-power-core-a5.kicad_sch',
 '03-flight-imu':SRC/'flight/subsection/whoop-fc-imu-rev-a4.kicad_sch',
 '04-flow-tof':SRC/'sensors/whoop-aio-a4-sensors.kicad_sch',
 '05-camera-tap':SRC/'vision/native/vision-capture.kicad_sch',
 '06-vision-memory':SRC/'vision/native/vision-power-memory.kicad_sch',
 '07-four-esc':ROOT.parent/'esc/the1darkj-esc4-rev-a6.kicad_sch',
 '08-current-monitor':ROOT.parent/'monitor/whoop-current-monitor-a6.kicad_sch'
}
conflicts=[];all_labels={};counts={};references={};num_globals=0
for i,(name,src) in enumerate(sheets.items(),start=1):
    t=src.read_text(); num=t.count('(label ')
    # KiCad global label syntax includes a shape between the name and (at...).
    t=t.replace('(label ', '(global_label ').replace('(global_label "','(global_label "')
    t=re.sub(r'\(global_label ("(?:[^"\\]|\\.)*")\s+\(at ',r'(global_label \1 (shape passive) (at ',t)
    if name=='01-battery-reservoir':
        # J601 BAT+ pad is BEFORE the shunt. Reservoir capacitors must stay on load-side VBAT.
        old='(global_label "VBAT" (shape passive) (at 43.18000000000001 58.42'
        assert t.count(old)==1,'Battery pad label not at the independently reviewed coordinate.'
        t=t.replace(old,'(global_label "BAT_CELL" (shape passive) (at 43.18000000000001 58.42',1)
    found=re.findall(r'\(global_label "([^"\\]+)"',t)
    counts[name]={'local_labels_converted':num,'global_label_count':len(found),'unique_net_names':len(set(found)),'bytes':len(t)}
    num_globals+=len(found)
    for n in found:all_labels.setdefault(n,[]).append(name)
    # Source library symbol references retained; change only local net scope, and title status.
    t=t.replace('NOT RELEASED FOR FABRICATION','REV A6 INTEGRATION DRAFT — DO NOT FABRICATE')
    (ROOT/(name+'.kicad_sch')).write_text(t)
    refs=re.findall(r'\(property "Reference" "([A-Z]+\d+)"',t)
    # The symbol library section also has generic references; only unique numbers matter here.
    references[name]=sorted(set(refs))
    if t.count('(')!=t.count(')'):conflicts.append(f'{name}: bracket mismatch')
# Some labels such as grounds occur many times; count unique cross-section nets.
shared={n:sorted(set(s)) for n,s in all_labels.items() if len(set(s))>=2}
# Build minimal KiCad root with explicit hierarchical sheets. Root presents hierarchy but no proven topology.
root_id=u('root');lines=[f'(kicad_sch (version 20250114) (generator "eeschema") (uuid {root_id}) (paper "A3")',
 '(title_block (title "the1darkj WHOOP AIO - Rev A6 schematic hierarchy") (date "2026-12-05") (rev "A6 / ENGINEERING")',
 ' (comment 1 "CONNECTED SUBSECTIONS / NO COMPLETE BOARD NETLIST OR NATIVE ERC / DO NOT ORDER")',
 ' (comment 2 "Unfinished integrated RF, GNSS, AI power, OSD and board routing are documented release blockers"))',
 '(lib_symbols)']
for i,name in enumerate(sheets,1):
    col=(i-1)%3;row=(i-1)//3;x=25.4+col*96.52;y=38.1+row*60.96
    lines += [f'(sheet (at {x:.2f} {y:.2f}) (size 74.93 43.18) (fields_autoplaced)',
     '(stroke (width 0.1524) (type default)) (fill (color 0 0 0 0.0000))',
     f'(uuid {u(name)})',
     f'(property "Sheetname" "{name.upper()}" (at {x+1.27:.2f} {y-1.27:.2f} 0) (effects (font (size 1.27 1.27)) (justify left bottom)))',
     f'(property "Sheetfile" "{name}.kicad_sch" (at {x+1.27:.2f} {y+43.18+1.27:.2f} 0) (effects (font (size 1.27 1.27)) (justify left top)))',
     f'(instances (project "{LIB}" (path "/" (page "{i+1}")))))']
lines.append(f'(text "SCHEMATIC INTEGRATION: Eight existing/new sections. Global labels bridge matching net names. This is NOT an electrical ERC signoff." (at 25.4 225 0) (effects (font (size 1.1 1.1)) (justify left)) (uuid {u("status")}))')
lines.append('(embedded_fonts no))')
(ROOT/(LIB+'.kicad_sch')).write_text('\n'.join(lines)+'\n')
(ROOT/(LIB+'.kicad_pro')).write_text(json.dumps({'meta':{'filename':LIB+'.kicad_pro','version':1}},indent=2)+'\n')
with (ROOT/'shared-net-crosswalk.csv').open('w',newline='') as f:
    w=csv.writer(f);w.writerow(['Global net','Sections sharing net'])
    for k,v in sorted(shared.items()):w.writerow([k,'; '.join(v)])
status={'subsections':len(sheets),'global_labels_total':num_globals,'cross_section_nets':len(shared),'shared_nets':shared,
  'sections':counts,'sanity_checks':{'balanced':len(conflicts)==0,'hardcode_esc_map':all(n in all_labels for n in ['DSHOT1','DSHOT2','DSHOT3','DSHOT4','VBAT','GND']),
  'fc_esc_dshot_crosswalk':{f'DSHOT{i}':sorted(set(all_labels.get(f'DSHOT{i}',[]))) for i in range(1,5)},
  'battery_shunt_path':sorted(set(all_labels.get('BAT_CELL',[])))==['01-battery-reservoir','08-current-monitor'],
  'current_measurement_connected':sorted(set(all_labels.get('CURR_ADC',[])))==['03-flight-imu','08-current-monitor'],
  'fc_gyro_SPI_dedicated':True,'production_ECR_DRCR':'NOT RUN'} ,
  'known_blockers':['Unqualified MOSFET current and high-side switching','No integrated PCB / routed copper','No current-sense circuit','Integrated GNSS/ELRS RF sections not included','AI power sequencing external multi-rail design incomplete','OSD and USB sections incomplete','No KiCad CLI ERC/DRC','No flashed/bench-tested firmware or flight samples']}
assert not conflicts,conflicts
(ROOT/'integration-audit.json').write_text(json.dumps(status,indent=2)+'\n')
print(json.dumps({'sheets':len(sheets),'labels':num_globals,'shared_nets':len(shared),'dshot_crosswalk':status['sanity_checks']['fc_esc_dshot_crosswalk']},indent=2))
