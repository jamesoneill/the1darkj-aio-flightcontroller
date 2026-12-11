#!/usr/bin/env python3
"""Reproducible static offline integration checks; never claim hardware/KiCad native signoff."""
from pathlib import Path
import subprocess,sys,json,csv,shutil,hashlib,tempfile,os,datetime
R=Path(__file__).resolve().parent.parent
paths=[
 'esc/generate_esc4.py','monitor/generate_current_monitor.py','integrated/build_project.py',
 'integrated/prepare_libraries.py','mechanical/board_fit_study.py',
 'validation/esc_power_envelope.py','validation/interface_audit.py',
 'manufacturing/make_four_board_plan.py']
checks=[]
for name in paths:
 p=subprocess.run([sys.executable,str(R/name)],capture_output=True,text=True,timeout=120)
 checks.append({'name':name,'ok':p.returncode==0,'stdout':p.stdout[:1200],'stderr':p.stderr[-1200:]})
 if p.returncode:print('FAILED',name,p.stderr);break
if not all(x['ok'] for x in checks):sys.exit(1)
# Host C test exactly once, independent output in a temporary location.
cwd=R/'firmware'
with tempfile.TemporaryDirectory() as td:
 binary=Path(td)/'ai_link_test'
 cmd=['gcc','-std=c11','-O1','-Wall','-Wextra','-Werror','-pedantic',
      '-fsanitize=undefined','-fno-omit-frame-pointer','ai_link.c','test_ai_link.c','-o',str(binary)]
 if shutil.which('gcc'):
  c=subprocess.run(cmd,cwd=cwd,capture_output=True,text=True,timeout=60)
  if c.returncode:print(c.stderr);sys.exit(2)
  t=subprocess.run([str(binary)],capture_output=True,text=True,timeout=10)
  checks.append({'name':'gcc compiled + UBSAN host C test','ok':c.returncode==0 and t.returncode==0,'stdout':t.stdout.strip(),'stderr':t.stderr[-500:]})
 else:
  checks.append({'name':'gcc host C test','ok':False,'skip':True,'reason':'compiler unavailable'})
audit=json.loads((R/'integrated/integration-audit.json').read_text())
ifc=json.loads((R/'validation/interface-audit.json').read_text())
csense=json.loads((R/'monitor/current-monitor-checks.json').read_text())
esc=json.loads((R/'esc/static-esc-checks.json').read_text())
feet=list(csv.DictReader((R/'integrated/footprint-resolution.csv').open()))
lib_issues=[a for a in feet if a['Resolution status']!='BUNDLED_FILE_PRESENT']
alltest=list(csv.DictReader((R/'manufacturing/unit-validation-records.csv').open()))
assert len(alltest)==92
assert all(row['Status (PASS/FAIL/NOT_RUN)']=='NOT_RUN' for row in alltest)
assert audit['subsections']==8 and audit['sanity_checks']['battery_shunt_path'] and audit['sanity_checks']['current_measurement_connected']
assert all(audit['sanity_checks']['fc_esc_dshot_crosswalk'][f'DSHOT{i}']==['03-flight-imu','07-four-esc'] for i in range(1,5))
assert esc['mcu']==4 and esc['fets']==24 and esc['bridge_off_pullups_pulldowns']
assert csense['pinout_ina180_A']['3']=='BAT_CELL' and csense['pinout_ina180_A']['4']=='VBAT'
checks.append({'name':'integrated named-net + required interface contract','ok':True,
               'details':f"{audit['subsections']} sheets; {ifc['static_connected']} / {ifc['checks_total']} expected interfaces; {ifc['not_yet_connected']} missing"})
checks.append({'name':'manufacturing: serial traceability created','ok':True,'details':f"{len(alltest)} tests currently NOT_RUN"})
checks.append({'name':'footprint-resolution inventory','ok':True,'details':f'{len(lib_issues)} unresolved references, explicitly blocking release'})
cli=shutil.which('kicad-cli')
# The mechanical file remains intentionally not routed; even if CLI is installed, no complete PCB to DRC.
status={'version':'A6','date':'2026-12-05','hardware_count_built':0,'manufacturing_release':False,
 'checks':checks,'static_genchecks_pass':all(c['ok'] for c in checks),
 'schematic_sections':audit['subsections'],'shared_labels':audit['cross_section_nets'],
 'required_interface_groups':ifc['checks_total'],'static_connected_groups':ifc['static_connected'],
 'unconnected_groups':ifc['not_yet_connected'],'unresolved_footprint_refs':len(lib_issues),
 'native_kicad_cli_available':cli is not None,'native_whole_board_erc':'NOT RUN',
 'whole_board_route':'ABSENT','pcb_drc':'NOT RUN','Gerbers':'NOT GENERATED','CPL':'NOT GENERATED',
 'firmware':{'host_protocol_tests':'PASSED' if checks[-4]['ok'] else 'SEE CHECKS',
             'Betaflight_custom_target':'NOT BUILT','ELRS':'NOT BUILT','Bluejay_4ch':'NOT BUILT','STM32N6_AI':'NOT BUILT'},
 'units':{'planned':4,'built':0,'bench_tested':0,'flown':0},
 'fab_release_blocking':['Missing 15 interface groups','Native KiCad ERC unavailable','No fully routed PCB or DRC','No BGA/ESC thermal/antenna validation','No custom Betaflight/Bluejay/ELRS/AI binary','No hardware/propeller-free bring-up','Incomplete BOM/footprints, no four-unit quote']}
assert status['static_genchecks_pass'],[(x['name'],x.get('stderr')) for x in checks if not x['ok']]
(R/'validation/verification-report.json').write_text(json.dumps(status,indent=2)+'\n')
(R/'validation/check-output.log').write_text('\n'.join(f"[{ 'PASS' if x['ok'] else 'FAIL'}] {x['name']}: {x.get('details',x.get('stdout',''))}" for x in checks)+'\n')
print('Offline PASS, fabrication NOT RELEASED:',ifc['static_connected'],'/',ifc['checks_total'],'static interface groups;',len(lib_issues),'footprint gaps; 4 boards unbuilt')
