#!/usr/bin/env python3
"""Deterministic Rev A7 offline build + static audit; intentionally NEVER approves manufacture.

Usage: python3 validation/run_a7.py
Requires Python 3.10+, gcc, Pillow for preview. No network or hardware access.
Native KiCad electrical-rule checking is a separate REQUIRED gate.
"""
import sys,subprocess,json,shutil,hashlib,tempfile,os
from pathlib import Path
R=Path(__file__).resolve().parent.parent
I=R/'integrated'
sys.path.insert(0,str(I))
from sexpr_audit import audit as wire_audit
from pin_connect_audit import audit as pin_audit
checks=[]
def run(name,cmd,cwd=R,timeout=90):
    q=subprocess.run(cmd,cwd=cwd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,timeout=timeout)
    checks.append({'name':name,'passed':q.returncode==0,'output':(q.stdout+'\n'+q.stderr)[-1000:]})
    if q.returncode!=0:raise RuntimeError(name+' failed: '+str(q.stderr[-1500:]))
    return q
p=sys.executable
stages=[
 ('A5 regulated-power regen',[p,str(R/'rev-a5-source/create_a5_power.py')]),
 ('ESC4 regen',[p,str(R/'esc/generate_esc4.py')]),
 ('battery shunt regen',[p,str(R/'monitor/generate_current_monitor.py')]),
 ('base 8-sheet integration',[p,str(I/'build_project.py')]),
 ('A7 11-sheet integration',[p,str(I/'build_a7.py')]),
 ('footprint references',[p,str(I/'prepare_libraries.py')]),
 ('interface audit',[p,str(R/'validation/a7_interface_audit.py')]),
 ('component inventory',[p,str(R/'manufacturing/generate_a7_component_inventory.py')]),
 ('mechanical envelope',[p,str(R/'mechanical/make_a7_envelope.py')])]
for name,cmd in stages:run(name,cmd)
sheets=sorted(I.glob('[0-9][0-9]-*.kicad_sch'))
assert len(sheets)==11,len(sheets)
wire=[wire_audit(f) for f in sheets]
pins=[pin_audit(f) for f in sheets]
errors=[x for x in wire if x['copper_short_conflicts'] or x['labels_not_on_wires'] or x['no_connect_conflicts']]
pin_issues=[x for x in pins if x['unconnected_pin_count'] or x['unknown_symbols'] or x['mirrored_skipped']]
assert not errors,('geometry',errors)
assert not pin_issues,('pins',pin_issues)
assert sum(x['pin_total'] for x in pins)>=998
assert sum(x['wires'] for x in wire)>=930
out=R/'validation'
(out/'a7-wire-geometry.json').write_text(json.dumps(wire,indent=2)+'\n')
(out/'a7-pin-audit.json').write_text(json.dumps(pins,indent=2)+'\n')
checks.append({'name':'11-sheet pin/wire geometry','passed':True,'output':f"{sum(x['pin_total'] for x in pins)} pins, {sum(x['wires'] for x in wire)} wire segments; zero detected mismatches"})
with tempfile.TemporaryDirectory() as t:
    for name,srcs,flags in [
        ('AI-link UBSAN host tests',['ai_link.c','test_ai_link.c'],['-fsanitize=undefined']),
        ('AI-link ASAN+UBSAN 100k fuzz tests',['ai_link.c','test_ai_link_fuzz.c'],['-fsanitize=address,undefined']),
        ('optical-flow velocity UBSAN synthetic tests',['flow_velocity.c','test_flow_velocity.c'],['-fsanitize=undefined'])]:
        binary=str(Path(t)/(name.split()[0]+str(len(checks))))
        run(name+' compile',['gcc','-std=c11','-O1','-Wall','-Wextra','-Werror','-pedantic','-fno-omit-frame-pointer',*flags,*srcs,'-lm','-o',binary],R/'firmware')
        run(name+' execute',[binary],R/'firmware',timeout=20)
contracts=json.loads((out/'a7-interfaces.json').read_text());inv=json.loads((R/'manufacturing/a7-component-inventory-summary.json').read_text())
assert contracts['cross_sheet_present']==22 and contracts['missing']==7
assert inv['component_instances']>200
assert (R/'mechanical/the1darkj-rev-a7-40mm-frame.kicad_pcb').exists()
assert (R/'mechanical/the1darkj-rev-a7-40mm-frame-preview.png').exists()
# An EMPTY unrouted PCB must NEVER pass production or receive synthetic Gerbers.
cli=shutil.which('kicad-cli')
gates=[
 {'gate':'Integrated ELRS receiver and RF matching','pass':False,'reason':'no SX1280+ESP8285 schematic, antenna or measured link'},
 {'gate':'STM32N6 CPU + power/SMPS + boot memory interface','pass':False,'reason':'no pin-level CPU breakout or sequenced power / power-off isolation'},
 {'gate':'Native KiCad ERC','pass':False,'reason':('CLI present but not run; electrical design incomplete' if cli else 'KiCad CLI unavailable')},
 {'gate':'Validated RF/high-current component footprints','pass':False,'reason':'draft/missing/unchecked footprints in prototype inventory'},
 {'gate':'Component placement and copper routing','pass':False,'reason':'mechanical frame only; no routed net-bearing PCB'},
 {'gate':'Native KiCad PCB DRC + Gerbers/drills/BOM/CPL','pass':False,'reason':'no routed electrical PCB'},
 {'gate':'Target firmware builds: Betaflight/ELRS/Bluejay/STM32N6','pass':False,'reason':'host-tested utility code only'},
 {'gate':'Four physical boards, power/thermal/RF/flight testing','pass':False,'reason':'zero physical assemblies and zero flights'}]
report={'date':'2026-12-05','revision':'A7','status':'IN DEVELOPMENT - FABRICATION BLOCKED',
 'manufacturing_release':False,'schematic_sheets':len(sheets),
 'symbol_pins_inspected':sum(x['pin_total'] for x in pins),'wire_segments_inspected':sum(x['wires'] for x in wire),
 'static_wire_short_conflicts':0,'unexplained_unconnected_pins':0,
 'cross_sheet_static_contracts':contracts['contracts'],'cross_sheet_static_matched':contracts['cross_sheet_present'],
 'cross_sheet_static_missing':contracts['missing'],'component_inventory':inv,
 'host_tests':'PASSED','kicad_cli_installed':bool(cli),'native_ERC':'NOT RUN','native_DRC':'NOT RUN',
 'gerbers':'NOT GENERATED','actual_units':0,'flights':0,'gates':gates,'checks':checks,
 'important':'Custom Python checks do NOT constitute KiCad ERC/DRC or physical qualification.'}
(out/'a7-verification-report.json').write_text(json.dumps(report,indent=2)+'\n')
(out/'a7-verification-summary.txt').write_text('\n'.join([
 'the1darkj Rev A7 OFFLINE VERIFICATION','Date: 2026-12-05',
 f"Schematic sheets: {len(sheets)}; pins: {report['symbol_pins_inspected']}; wire segments: {report['wire_segments_inspected']}",
 f"Static interfaces: {contracts['cross_sheet_present']}/{contracts['contracts']} matched; {contracts['missing']} absent",
 'Static geometry conflicts: 0; unexplained pin opens: 0',
 'Host AI-link mutation tests: PASS; optical-flow synthetic tests: PASS',
 'Native ERC: NOT RUN; native DRC: NOT RUN; PCB NOT ROUTED; Gerbers NOT GENERATED',
 'RELEASE: BLOCKED. No hardware was assembled, commissioned or flown.',
 'All eight gates: FAIL / NOT COMPLETED'])+'\n')
print('REV A7 STATIC OFFLINE PASS;',len(sheets),'sheets;',report['symbol_pins_inspected'],'pins;',contracts['cross_sheet_present'],'/',contracts['contracts'],'contracts; MANUFACTURING BLOCKED')
