#!/usr/bin/env python3
"""A8 efficiency check: runs A7 baseline, then added A8 models+host tests.
This does NOT produce manufacture-approved Gerbers or validate hardware power.
"""
from pathlib import Path
import csv, json, subprocess, sys, tempfile, shutil
root=Path(__file__).resolve().parent.parent
records=[]
def run(name, cmd, cwd=root):
    p=subprocess.run(cmd,cwd=cwd,text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=120)
    records.append({'name':name,'passed':p.returncode==0,'detail':(p.stdout+'\n'+p.stderr)[-500:]})
    if p.returncode:raise RuntimeError(name+': '+p.stderr[-1500:])
    return p.stdout
run('A7 full offline regression',[sys.executable,str(root/'validation/run_a7.py')])
run('A8 illustrated 40mm mechanical',[sys.executable,str(root/'mechanical/make_a8_envelope.py')])
run('A8 material/power sensitivity',[sys.executable,str(root/'optimization/estimate_a8.py')])
with tempfile.TemporaryDirectory() as tmp:
    exe=str(Path(tmp)/'a8_eco_test')
    run('A8 eco-power host compile', ['gcc','-std=c11','-O1','-Wall','-Wextra','-Werror','-pedantic','-fsanitize=undefined',
                                      'firmware/eco_power.c','firmware/test_eco_power.c','-o',exe])
    run('A8 eco-power 128-case truth-table', [exe])
with tempfile.TemporaryDirectory() as tmp:
    exe=str(Path(tmp)/'ai_supervisor_test')
    run('AI supervisor host compile', ['gcc','-std=c11','-O1','-Wall','-Wextra','-Werror','-pedantic','-fsanitize=undefined',
                                      'firmware/ai_supervisor.c','firmware/test_ai_supervisor.c','-o',exe])
    run('AI supervisor timeout and isolation regressions',[exe])
with (root/'manufacturing/a7-component-inventory.csv').open(newline='') as f:
    rows={r['reference']:r for r in csv.DictReader(f)}
assert int(rows['R905']['fitted_per_board'])==1 and int(rows['R906']['fitted_per_board'])==0
assert all(int(rows[x]['fitted_per_board'])==0 for x in ('FB903','C903','C904'))
assert 'CAM_PWR_SELECTED' in (root/'integrated/09-analogue-video.kicad_sch').read_text()
assert 'the1darkj' in (root/'mechanical/the1darkj-rev-a8-40mm-frame.kicad_pcb').read_text()
records.append({'name':'camera voltage mutually-exclusive assembly option','passed':True,
                'detail':'R905 fitted, R906/FB903/C903/C904 DNP for standard 5V build. Alternative requires rework instruction and 3V3 camera qualification.'})
base=json.loads((root/'validation/a7-verification-report.json').read_text())
model=json.loads((root/'optimization/a8-model-summary.json').read_text())
report={
 'revision':'A8','status':'ENGINEERING OPTIMIZATION / FABRICATION BLOCKED','fabrication_release':False,
 'source_regression_passed':True,'checks':records,
 'camera_supply_default':'5V, exact camera compatibility must be verified',
 'camera_supply_option':'3V3 only for rated cameras; mutually exclusive hardware stuff option; not tested under load',
 'eco_policy':'host truth table only; sequencer and capture firmware not yet implemented',
 'pcb_mass_model':{'40x40x0.8mm_g':model['board_target_material_model_g'],'36x36x0.8_if_routing_fits_g':model['board_36mm_if_fits_material_model_g'],'measured':False},
 'illustrative_power_model':model['12W_motor_example'],
 'release_blockers':[
  '7 unresolved electrical interface contracts from A7 (ELRS and N6 CPU/power/data)',
  'No unified full electrical PCB placement or routing',
  'No native KiCad integrated ERC/DRC or impedance/thermal validation',
  'No compiled target Betaflight/ELRS/Bluejay/N6 firmware or power sequencer firmware',
  'No measured board mass, power consumption, prop/motor thrust curves, camera quality or flight data',
  'No assembled P1-001 to P1-004 prototypes',
 ],
 'note':'Numbers are modeled from declared assumptions, not actual measurements; do not order this PCB.'
}
(root/'validation/a8-optimization-verification.json').write_text(json.dumps(report,indent=2)+'\n')
print('REV A8 OFFLINE CHECK PASS; A7 regression PASS; ECO policy 128/128 PASS; camera strap default SAFE; MANUFACTURING BLOCKED')
