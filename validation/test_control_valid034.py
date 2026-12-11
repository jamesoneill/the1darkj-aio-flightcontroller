"""Check connected candidate circuit and transparent sensitivity screens, not native EDA."""
from placement_review006 import after_courtyard_repairs
from power_review003 import after_power003_pads, after_power003_sheet
import csv,hashlib,json,subprocess,sys,unittest
from test_ai_input_composition import O,I,R,graph,props,parse,children,one
from pin_connect_audit import audit as pin_audit
from sexpr_audit import audit as wire_audit
from test_control033 import pads
S=O/'sheets';F='26-ai-control-validity.kicad_sch';A='24-ai-aux-discharge-monitor.kicad_sch';P=I/'revb0/controlvalid034';BASE='0c3473b'
E={'U2701':{'1':'AI_CONTROL_VALID_RAW','2':'GND','3':'AI_CONTROL_VIN','4':None,'5':'AI_CONTROL_VIN','6':'AI_CONTROL_VIN'},'R2701':{'1':'AI_CONTROL_VIN','2':'AI_CONTROL_VALID_RAW'},'C2701':{'1':'AI_CONTROL_VIN','2':'GND'}}
def old(p):return subprocess.check_output(['git','show',BASE+':'+str(p.relative_to(R))],cwd=R)
class Validity(unittest.TestCase):
 def test_connectivity(self):
  self.assertEqual(graph(S/F),E);self.assertEqual(graph(P/F),E);self.assertEqual(pin_audit(S/F)['unconnected_pin_count'],0);self.assertEqual(wire_audit(S/F)['copper_short_conflicts'],{});self.assertEqual(wire_audit(S/F)['labels_not_on_wires'],0)
 def test_no_authority(self):
  for f in S.glob('*.kicad_sch'):
   labels={x[1] for x in children(parse(f.read_text()),'global_label')};self.assertEqual('AI_CONTROL_VALID_RAW' in labels,f.name in (F,'28-ai-discharge-veto.kicad_sch'))
   if f.name==F:self.assertEqual(labels,{'AI_CONTROL_VALID_RAW','AI_CONTROL_VIN','GND'})
 def test_bom_and_pullups(self):
  with (R/'manufacturing/b0-component-inventory-DRAFT.csv').open() as f:rows={r['reference']:r for r in csv.DictReader(f)}
  self.assertEqual(rows['U2701']['candidate_mpn'],'TPS3808G25DBVR');self.assertEqual(rows['U2701']['footprint_path'],rows['U1901']['footprint_path'])
  for ref in ('R2503','R2504','R2701'):self.assertEqual(rows[ref]['candidate_mpn'],'RC0402FR-07100KL');self.assertEqual(rows[ref]['value'],'100k 1%')
  for ref in E:self.assertTrue(rows[ref]['footprint_path']);self.assertEqual(rows[ref]['production_approved'],'NO')
 def test_preserve_pads_and_placement(self):
  p=O/'DRAFT-placement-study-NOT-FOR-FABRICATION.kicad_pcb';a=after_power003_pads(pads(old(p).decode()));b=pads(p.read_text());self.assertEqual(set(b)-set(a),set(E)|{'Q2801','Q2802','R2801','R2802','R2803','R2804'}|{'U2901','U2902','U2903','C2901','C2902','C2903','R2901'}|{'C3001','C3002'});self.assertEqual(a,{r:b[r] for r in a});self.assertEqual(E,{r:b[r] for r in E});self.assertFalse(children(parse(p.read_text()),'segment'));self.assertFalse(children(parse(p.read_text()),'via'))
  p=R/'validation/b0-placement-study.json';a={x['reference']:x for x in json.loads(old(p))['placed']};b={x['reference']:x for x in json.loads(p.read_text())['placed']}
  for r in ('R2503','R2504'):a[r]['value']='100k 1%'
  self.assertEqual(after_courtyard_repairs(a),{r:b[r] for r in a});self.assertEqual(set(b)-set(a),set(E)|{'Q2801','Q2802','R2801','R2802','R2803','R2804'}|{'U2901','U2902','U2903','C2901','C2902','C2903','R2901'}|{'C3001','C3002'});self.assertTrue(all(b[r]['side']=='B' for r in E))
  for f in S.glob('*.kicad_sch'):
   if f.name not in (F,A,'27-ai-switched-discharge.kicad_sch','28-ai-discharge-veto.kicad_sch','29-ai-main-retention.kicad_sch'):self.assertEqual(f.read_bytes(),after_power003_sheet(f.name,old(f)))
 def test_static_threshold_screen(self):
  # TI SBVS050N: fixed <=3.3V threshold ±1.5%; max hysteresis 2.5%.
  lo,hi=2.33*.985,2.33*1.015;rise=hi*1.025
  self.assertAlmostEqual(lo,2.29505);self.assertAlmostEqual(hi,2.36495);self.assertAlmostEqual(rise,2.42407375);self.assertGreater(lo,1.8);self.assertGreater(.012,.000450)
  # assertion delay 20us TYP only, no maximum; do not assert timing guarantee.
 def test_load_sensitivity(self):
  # Resistor-only bound, both old outputs and all 3 new outputs sunk; no IC/receiver current claim.
  old_w=4.2**2*2/9900;new_w=4.2**2*3/99000
  self.assertAlmostEqual(old_w*1000,3.56363636);self.assertAlmostEqual(new_w*1000,.53454545);self.assertAlmostEqual(new_w/old_w,.15)
  # 300nA output leakage only (no receiver leakage) at 101k high corner.
  self.assertAlmostEqual(300e-9*101000,.0303)
  for load,expected_ms in ((.0009,10.0728711111111),(.00012,126.3858933333333)):
   v=3.28-load*444.4;self.assertGreater(v,2.33*1.015*1.025)
   self.assertAlmostEqual(17.6e-6*(v-2.33*1.015)/load*1000,expected_ms,places=5)
  # 50pF hypothetical total receiver/trace capacitance: 10-90% rise ~2.2RC, not qualified.
  self.assertAlmostEqual(2.2*101000*50e-12*1e6,11.11)
 def test_deterministic(self):
  files=sorted(P.glob('26-*'));before={f:hashlib.sha256(f.read_bytes()).hexdigest() for f in files};subprocess.run([sys.executable,str(P/'generate_control_valid.py')],check=True);self.assertEqual(before,{f:hashlib.sha256(f.read_bytes()).hexdigest() for f in files})
if __name__=='__main__':unittest.main(verbosity=2)
