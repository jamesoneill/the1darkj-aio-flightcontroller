"""Rev B0 029: actual raw feedback connectivity, not a hardware sequencer."""
from placement_review006 import after_courtyard_repairs
from power_review003 import after_power003_pads, after_power003_sheet
import csv, json, subprocess, unittest, sys
from test_ai_input_composition import O,I,R,graph,props,parse,children,one
from pin_connect_audit import audit as pin_audit
from sexpr_audit import audit as wire_audit
from revb0.primary011.primary_margin import evaluate
S=O/'sheets'
NAMES=('18-ai-discharge-monitor','19-ai-primary-monitor')
STARTUP={'U2401','R2401','R2402','R2403','R2404','C2401','C2402','U2402','U2403','C2403','C2404'}
AUX032={'U2501','R2501','R2502','R2503','R2504','C2501'}
NEW={'U1801','R1801','R1802','R1803','R1804','C1801','U1901','R1901','C1901','U1902','R1902','C1902'}
class Feedback(unittest.TestCase):
 def test_graph(self):
  for name,sub in zip(NAMES,('discharge014','valid015')):
   f=S/(name+'.kicad_sch');self.assertEqual(graph(f),graph(I/'revb0'/sub/f.name));self.assertEqual(pin_audit(f)['unconnected_pin_count'],0);self.assertEqual(wire_audit(f)['copper_short_conflicts'],{});self.assertEqual(wire_audit(f)['labels_not_on_wires'],0)
 def test_real_rail_mapping(self):
  a,b=(graph(S/(n+'.kicad_sch')) for n in NAMES);g=graph(S/'13-ai-n657-bga.kicad_sch');primary=graph(S/'16-ai-main-supply.kicad_sch');reservoir=graph(S/'20-ai-holdup-input.kicad_sch')['U2001']['6']
  self.assertEqual(a['R1801']['1'],g['U1301']['M5']);self.assertEqual(a['R1802']['1'],g['U1301']['J1']);self.assertNotEqual(a['R1802']['1'],g['U1301']['F1']);self.assertEqual(g['U1301']['F1'],'AI_1V8_PMU_FILTERED')
  for ref,pin in [('U1801','5'),('R1803','1'),('R1804','1')]:self.assertEqual(a[ref][pin],reservoir)
  for pin in ('3','6'):self.assertEqual(b['U1901'][pin],reservoir)
  self.assertEqual(b['U1901']['5'],primary['U1601']['6'])
  for pin in ('3','5','6'):self.assertEqual(b['U1902'][pin],reservoir)
  self.assertEqual(a['C1801'],{'1':reservoir,'2':'GND'});self.assertEqual(b['C1901'],{'1':reservoir,'2':'GND'});self.assertEqual(b['C1902'],{'1':reservoir,'2':'GND'})
  self.assertIsNone(b['U1902']['4']);self.assertIsNone(b['U1901']['4']);self.assertEqual(b['R1901']['1'],reservoir);self.assertEqual(b['R1902']['1'],reservoir)
 def test_no_raw_output_or_enable_driver(self):
  owners={n:[] for n in ('AI_CORE_ABOVE_RAW','AI_SMPS_BELOW_RAW','AI_MAIN_VALID_RAW','AI_RESERVOIR_VALID_RAW')}
  for f in sorted(S.glob('*.kicad_sch')):
   labels={l[1] for l in children(parse(f.read_text()),'global_label')}
   for n in owners:
    if n in labels:owners[n].append(f.stem)
   if f.stem in NAMES:self.assertFalse(any(n.endswith('_EN') or 'ENABLE' in n for n in labels))
  self.assertEqual(owners,{'AI_CORE_ABOVE_RAW':[NAMES[0]],'AI_SMPS_BELOW_RAW':[NAMES[0]],'AI_MAIN_VALID_RAW':[NAMES[1]],'AI_RESERVOIR_VALID_RAW':[NAMES[1]]})
 def test_board_pad_and_bom(self):
  b=parse((O/'DRAFT-placement-study-NOT-FOR-FABRICATION.kicad_pcb').read_text());parts={props(p).get('Reference'):p for p in children(b,'footprint')}
  with (R/'manufacturing/b0-component-inventory-DRAFT.csv').open() as f:rows={r['reference']:r for r in csv.DictReader(f)}
  g={r:p for n in NAMES for r,p in graph(S/(n+'.kicad_sch')).items()};self.assertEqual(set(g),NEW);self.assertEqual(sum(map(len,g.values())),36)
  for r,pins in g.items():
   self.assertEqual(pins,{p[1]:one(p,'net')[2] if one(p,'net') else None for p in children(parts[r],'pad')});self.assertEqual(one(parts[r],'layer')[1],'B.Cu');self.assertTrue(rows[r]['candidate_mpn']);self.assertEqual(rows[r]['production_approved'],'NO')
  self.assertFalse(children(b,'segment'));self.assertFalse(children(b,'via'))
 def test_preserved_existing_placement(self):
  p='validation/b0-placement-study.json';old=json.loads(subprocess.check_output(['git','show','43bb5c4:'+p],cwd=R));new=json.loads((R/p).read_text());a={x['reference']:x for x in old['placed']};b={x['reference']:x for x in new['placed']};self.assertEqual(after_courtyard_repairs(a),{r:b[r] for r in a});self.assertEqual(set(b)-set(a),NEW|STARTUP|AUX032|{'U2601','R2601','R2602','C2601','C2602','C2603'}|{'U2701','R2701','C2701'}|{'Q2801','Q2802','R2801','R2802','R2803','R2804'}|{'U2901','U2902','U2903','C2901','C2902','C2903','R2901'}|{'C3001','C3002'})
 def test_primary_margin_and_timing_not_guaranteed(self):
  d=evaluate();self.assertAlmostEqual(d['margin_v'],.056182574979304345);self.assertGreater(.012,.000450);self.assertLess(d['old_margin_v'],0)
  # All four raw outputs sunk, 1% pullup low corner. This is resistor-only.
  self.assertAlmostEqual(4.2*(2/9900+2/99000),.0009333333333333334)
  self.assertAlmostEqual(4.2**2*(2/9900+2/99000),.00392)
 def test_reservoir_window_not_shutdown_guarantee(self):
  lo=3.07*.985;hi=3.07*1.015;rise=hi*1.025
  self.assertAlmostEqual(lo,3.02395);self.assertAlmostEqual(hi,3.11605);self.assertAlmostEqual(rise,3.19395125)
  self.assertGreater(lo,1.8) # comparator recommended minimum, not proof of output validity
  # Illustrative effective capacitance and load, not characterized components or MCU demand.
  self.assertAlmostEqual(17.6e-6*(3.28**2-hi**2)/(2*.5)*1e6,18.455930196)
 def test_only_scoped_circuit_changes(self):
  p='validation/b0-placement-study.json';old=json.loads(subprocess.check_output(['git','show','b4f298d:'+p],cwd=R));new=json.loads((R/p).read_text());a={x['reference']:x for x in old['placed']};b={x['reference']:x for x in new['placed']}
  self.assertEqual(after_courtyard_repairs(a),{r:b[r] for r in a});self.assertEqual(set(b)-set(a),{'U1902','R1902','C1902'}|STARTUP|AUX032|{'U2601','R2601','R2602','C2601','C2602','C2603'}|{'U2701','R2701','C2701'}|{'Q2801','Q2802','R2801','R2802','R2803','R2804'}|{'U2901','U2902','U2903','C2901','C2902','C2903','R2901'}|{'C3001','C3002'})
  for f in S.glob('*.kicad_sch'):
   if f.stem not in (*NAMES,'23-ai-startup-permission','20-ai-holdup-input','24-ai-aux-discharge-monitor','25-ai-control-reservoir','26-ai-control-validity','27-ai-switched-discharge','28-ai-discharge-veto','29-ai-main-retention'):self.assertEqual(f.read_bytes(),after_power003_sheet(f.name,subprocess.check_output(['git','show','b4f298d:'+str(f.relative_to(R))],cwd=R)))
  # Compare logical pad net names, not regenerated numeric net IDs.
  def boardmap(t):
   return {props(p)['Reference']:{x[1]:one(x,'net')[2] if one(x,'net') else None for x in children(p,'pad')} for p in children(parse(t),'footprint')}
  pcb=O/'DRAFT-placement-study-NOT-FOR-FABRICATION.kicad_pcb';old=after_power003_pads(boardmap(subprocess.check_output(['git','show','b4f298d:'+str(pcb.relative_to(R))],cwd=R,text=True)));new=boardmap(pcb.read_text())
  self.assertEqual({r:p for r,p in old.items() if r not in NEW},{r:new[r] for r in old if r not in NEW})
if __name__=='__main__':unittest.main(verbosity=2)
