"""Static connectivity, isolation and explicit illustrative energy screen; not hardware qualification."""
from placement_review006 import after_courtyard_repairs
from power_review003 import after_power003_pads, after_power003_sheet
import csv,hashlib,json,subprocess,sys,unittest
from test_ai_input_composition import O,I,R,graph,props,parse,children,one
from pin_connect_audit import audit as pin_audit
from sexpr_audit import audit as wire_audit
S=O/'sheets'; F='25-ai-control-reservoir.kicad_sch'; P=I/'revb0/control033'; L='/25-ai-control-reservoir/'
E={'R2601':{'1':'VBAT','2':L+'CTRL_LIMIT_MID'},'R2602':{'1':L+'CTRL_LIMIT_MID','2':L+'CTRL_DIODE_IN'},'U2601':{'1':L+'CTRL_DIODE_IN','2':'GND','3':'AI_CONTROL_VIN','4':'GND','5':'GND','6':'AI_CONTROL_VIN'},'C2601':{'1':L+'CTRL_DIODE_IN','2':'GND'},'C2602':{'1':'AI_CONTROL_VIN','2':'GND'},'C2603':{'1':'AI_CONTROL_VIN','2':'GND'}}
A='24-ai-aux-discharge-monitor.kicad_sch'
BASE='fe46b6c'
def previous(p):return subprocess.check_output(['git','show',BASE+':'+str(p.relative_to(R))],cwd=R)
def pads(t):return {props(p)['Reference']:{x[1]:one(x,'net')[2] if one(x,'net') else None for x in children(p,'pad')} for p in children(parse(t),'footprint')}
class Control(unittest.TestCase):
 def test_graph(self):
  self.assertEqual(graph(S/F),E);self.assertEqual(graph(P/F),E)
  self.assertEqual(pin_audit(S/F)['unconnected_pin_count'],0);self.assertEqual(wire_audit(S/F)['copper_short_conflicts'],{});self.assertEqual(wire_audit(S/F)['labels_not_on_wires'],0)
 def test_control_only_powers_aux_feedback(self):
  owners={f.name for f in S.glob('*.kicad_sch') if any(l[1]=='AI_CONTROL_VIN' for l in children(parse(f.read_text()),'global_label'))};self.assertEqual(owners,{F,A,'26-ai-control-validity.kicad_sch','28-ai-discharge-veto.kicad_sch'})
  g=graph(S/A);self.assertEqual(g['U2501']['5'],'AI_CONTROL_VIN');self.assertEqual(g['R2503']['1'],'AI_CONTROL_VIN');self.assertEqual(g['R2504']['1'],'AI_CONTROL_VIN');self.assertEqual(g['C2501']['1'],'AI_CONTROL_VIN')
  self.assertNotIn('AI_PRIMARY_VIN',{v for x in E.values() for v in x.values()});self.assertEqual(graph(S/'20-ai-holdup-input.kicad_sch')['U2001']['6'],'AI_PRIMARY_VIN')
 def test_pad_preservation(self):
  p=O/'DRAFT-placement-study-NOT-FOR-FABRICATION.kicad_pcb';a=after_power003_pads(pads(previous(p).decode()));b=pads(p.read_text());self.assertEqual(set(b)-set(a),set(E)|{'U2701','R2701','C2701'}|{'Q2801','Q2802','R2801','R2802','R2803','R2804'}|{'U2901','U2902','U2903','C2901','C2902','C2903','R2901'}|{'C3001','C3002'});self.assertEqual({r:b[r] for r in E},E)
  for ref in ['U2501','R2503','R2504','C2501']:a[ref]={k:'AI_CONTROL_VIN' if v=='AI_PRIMARY_VIN' else v for k,v in a[ref].items()}
  self.assertEqual(a,{r:b[r] for r in a});self.assertFalse(children(parse(p.read_text()),'segment'));self.assertFalse(children(parse(p.read_text()),'via'))
 def test_previous_coordinates_and_sheets(self):
  p=R/'validation/b0-placement-study.json';a={x['reference']:x for x in json.loads(previous(p))['placed']};b={x['reference']:x for x in json.loads(p.read_text())['placed']};
  for ref in ('R2503','R2504'):a[ref]['value']='100k 1%'
  self.assertEqual(after_courtyard_repairs(a),{r:b[r] for r in a});self.assertEqual(set(b)-set(a),set(E)|{'U2701','R2701','C2701'}|{'Q2801','Q2802','R2801','R2802','R2803','R2804'}|{'U2901','U2902','U2903','C2901','C2902','C2903','R2901'}|{'C3001','C3002'})
  for f in S.glob('*.kicad_sch'):
   if f.name not in (A,F,'26-ai-control-validity.kicad_sch','27-ai-switched-discharge.kicad_sch','28-ai-discharge-veto.kicad_sch','29-ai-main-retention.kicad_sch'):self.assertEqual(f.read_bytes(),after_power003_sheet(f.name,previous(f)))
 def test_bom(self):
  with (R/'manufacturing/b0-component-inventory-DRAFT.csv').open() as f:rows={r['reference']:r for r in csv.DictReader(f)}
  for r in E:self.assertTrue(rows[r]['candidate_mpn']);self.assertTrue(rows[r]['footprint_path']);self.assertEqual(rows[r]['production_approved'],'NO')
  self.assertEqual(rows['U2601']['footprint_path'],rows['U2001']['footprint_path']);self.assertEqual(rows['C2602']['candidate_mpn'],rows['C2002']['candidate_mpn'])
 def test_screen_not_guarantee(self):
  # Conservative illustrative resistor-only charge/short bounds; no capacitor bias/leakage/diode dynamics.
  self.assertAlmostEqual(4.2/(2*220*.99)*1000,9.641873278,places=6)
  self.assertLess(4.2**2/(4*220*.99),.063)
  # Assumed steady 0.9mA, 17.6uF effective, 3.28V battery, 2.3V cutoff, ideal diode.
  start=3.28-.0009*440*1.01;self.assertGreater(start,2.3)
  self.assertAlmostEqual(17.6e-6*(start-2.3)/.0009*1000,11.34300444,places=5)
 def test_deterministic(self):
  files=sorted(P.glob('25-*'));before={f:hashlib.sha256(f.read_bytes()).hexdigest() for f in files};subprocess.run([sys.executable,str(P/'generate_control.py')],check=True);self.assertEqual(before,{f:hashlib.sha256(f.read_bytes()).hexdigest() for f in files})
if __name__=='__main__':unittest.main(verbosity=2)
