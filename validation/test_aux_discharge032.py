"""Auxiliary discharge observation only; no native EDA or physical timing claim."""
from placement_review006 import after_courtyard_repairs
from power_review003 import after_power003_pads, after_power003_sheet
import csv, json, math, subprocess, unittest, hashlib, sys
from test_ai_input_composition import O,I,R,graph,props,parse,children,one
from pin_connect_audit import audit as pin_audit
from sexpr_audit import audit as wire_audit
from revb0.holdup018.hold_up_screen import duration_s,required_f
S=O/'sheets'; F='24-ai-aux-discharge-monitor.kicad_sch'; P=I/'revb0/auxdischarge032'
L='/24-ai-aux-discharge-monitor/'
E={'U2501':{'1':'AI_AUX18_ABOVE_RAW','2':'GND','3':L+'AUX18_SENSE_LOCAL','4':L+'AUX33_SENSE_LOCAL','5':'AI_CONTROL_VIN','6':'AI_AUX33_BELOW_RAW'},'R2501':{'1':'1V8_AI_AUX','2':L+'AUX18_SENSE_LOCAL'},'R2502':{'1':'3V3_AI_AUX','2':L+'AUX33_SENSE_LOCAL'},'R2503':{'1':'AI_CONTROL_VIN','2':'AI_AUX18_ABOVE_RAW'},'R2504':{'1':'AI_CONTROL_VIN','2':'AI_AUX33_BELOW_RAW'},'C2501':{'1':'AI_CONTROL_VIN','2':'GND'}}
BASE='228bf2f'
def old(p):return subprocess.check_output(['git','show',BASE+':'+str(p.relative_to(R))],cwd=R)
class AuxDischarge(unittest.TestCase):
 def test_graph(self):
  self.assertEqual(graph(S/F),E);self.assertEqual(graph(P/F),E)
  self.assertEqual(pin_audit(S/F)['unconnected_pin_count'],0);self.assertEqual(wire_audit(S/F)['copper_short_conflicts'],{});self.assertEqual(wire_audit(S/F)['labels_not_on_wires'],0)
 def test_real_rails(self):
  bga=graph(S/'13-ai-n657-bga.kicad_sch')['U1301'];self.assertEqual(bga['D4'],E['R2501']['1']);self.assertEqual(bga['K12'],E['R2502']['1']);self.assertNotIn(bga['F1'],{E['R2501']['1'],E['R2502']['1']})
  self.assertEqual(graph(S/'22-ai-aux33-supply.kicad_sch')['U2301']['5'],E['R2502']['1']);self.assertEqual(graph(S/'25-ai-control-reservoir.kicad_sch')['U2601']['6'],E['U2501']['5'])
 def test_no_output_receivers(self):
  for f in S.glob('*.kicad_sch'):
   labels={l[1] for l in children(parse(f.read_text()),'global_label')}
   raw={'AI_AUX18_ABOVE_RAW','AI_AUX33_BELOW_RAW'}
   self.assertEqual(raw&labels,raw if f.name==F else set())
   if f.name==F:self.assertEqual(labels,raw|{'GND','AI_CONTROL_VIN','1V8_AI_AUX','3V3_AI_AUX'})
 def test_bom_pads(self):
  p=O/'DRAFT-placement-study-NOT-FOR-FABRICATION.kicad_pcb';b=parse(p.read_text());parts={props(x)['Reference']:x for x in children(b,'footprint')}
  with (R/'manufacturing/b0-component-inventory-DRAFT.csv').open() as f:rows={r['reference']:r for r in csv.DictReader(f)}
  for r,pins in E.items():
   self.assertEqual(pins,{p[1]:one(p,'net')[2] for p in children(parts[r],'pad')});self.assertEqual(one(parts[r],'layer')[1],'B.Cu');self.assertTrue(rows[r]['candidate_mpn']);self.assertEqual(rows[r]['production_approved'],'NO')
  self.assertEqual(sum(map(len,E.values())),16);self.assertFalse(children(b,'segment'));self.assertFalse(children(b,'via'))
  self.assertEqual(rows['U2501']['candidate_mpn'],rows['U1801']['candidate_mpn']);self.assertEqual(rows['U2501']['footprint_path'],rows['U1801']['footprint_path'])
 def test_preservation(self):
  p=R/'validation/b0-placement-study.json';a={x['reference']:x for x in json.loads(old(p))['placed']};b={x['reference']:x for x in json.loads(p.read_text())['placed']};self.assertEqual(after_courtyard_repairs(a),{r:b[r] for r in a});self.assertEqual(set(b)-set(a),set(E)|{'U2601','R2601','R2602','C2601','C2602','C2603'}|{'U2701','R2701','C2701'}|{'Q2801','Q2802','R2801','R2802','R2803','R2804'}|{'U2901','U2902','U2903','C2901','C2902','C2903','R2901'}|{'C3001','C3002'})
  for f in S.glob('*.kicad_sch'):
   if f.name not in (F,'25-ai-control-reservoir.kicad_sch','26-ai-control-validity.kicad_sch','27-ai-switched-discharge.kicad_sch','28-ai-discharge-veto.kicad_sch','29-ai-main-retention.kicad_sch'):self.assertEqual(f.read_bytes(),after_power003_sheet(f.name,old(f)))
  def padmap(s):return {props(p)['Reference']:{x[1]:one(x,'net')[2] if one(x,'net') else None for x in children(p,'pad')} for p in children(parse(s),'footprint')}
  p=O/'DRAFT-placement-study-NOT-FOR-FABRICATION.kicad_pcb';a=after_power003_pads(padmap(old(p).decode()));b=padmap(p.read_text());self.assertEqual(a,{r:b[r] for r in a})
 def test_timing_sensitivity_not_qualification(self):
  # Illustrative constant-power reservoir and nominal auxiliary RC screen only.
  hi=3.07*1.015; t=duration_s(17.6e-6,3.28,hi,.5)
  self.assertAlmostEqual(t*1e6,18.455930196);self.assertLess(t,20e-6)
  self.assertAlmostEqual(required_f(.0005,3.28,hi,.5)*1e6,476.81151297,places=3)
  self.assertGreater(35*1.5e-6*math.log(3.3/.387),t)
  self.assertAlmostEqual(4.2**2*2/9900,.00356363636)
 def test_deterministic(self):
  files=sorted(P.glob('24-*'));before={f:hashlib.sha256(f.read_bytes()).hexdigest() for f in files};subprocess.run([sys.executable,str(P/'generate_aux_discharge.py')],check=True);self.assertEqual(before,{f:hashlib.sha256(f.read_bytes()).hexdigest() for f in files})
if __name__=='__main__':unittest.main(verbosity=2)
