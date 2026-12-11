"""Static pin/pad and RC sensitivity tests; no switching or native EDA qualification."""
from placement_review006 import after_courtyard_repairs
from power_review003 import after_power003_pads, after_power003_sheet
import csv,hashlib,json,math,subprocess,sys,unittest
from test_ai_input_composition import O,I,R,graph,props,parse,children,one
from pin_connect_audit import audit as pin_audit
from sexpr_audit import audit as wire_audit
from test_control033 import pads
S=O/'sheets';F='27-ai-switched-discharge.kicad_sch';P=I/'revb0/discharge035';BASE='33aa0df'
E={}
for i,rail in enumerate(('18','33'),1):
 gate=f'AI_AUX{rail}_DISCHARGE_EN';drain=f'AI_AUX{rail}_DISCHARGE_DRAIN';E[f'Q280{i}']={'1':gate,'2':'GND','3':drain};E[f'R280{i}']={'1':('1V8' if i==1 else '3V3')+'_AI_AUX','2':drain};E[f'R280{i+2}']={'1':gate,'2':'GND'}
def old(p):return subprocess.check_output(['git','show',BASE+':'+str(p.relative_to(R))],cwd=R)
class Discharge(unittest.TestCase):
 def test_graph(self):
  self.assertEqual(graph(S/F),E);self.assertEqual(graph(P/F),E);self.assertEqual(pin_audit(S/F)['unconnected_pin_count'],0);self.assertEqual(wire_audit(S/F)['copper_short_conflicts'],{});self.assertEqual(wire_audit(S/F)['labels_not_on_wires'],0)
 def test_default_off_and_no_other_authority(self):
  for f in S.glob('*.kicad_sch'):
   labels={l[1] for l in children(parse(f.read_text()),'global_label')}
   for n in ('18','33'):
    for tail in ('EN','DRAIN'):self.assertEqual(f'AI_AUX{n}_DISCHARGE_{tail}' in labels,f.name==F or (tail=='EN' and f.name=='28-ai-discharge-veto.kicad_sch'))
   if f.name not in (F,'28-ai-discharge-veto.kicad_sch','29-ai-main-retention.kicad_sch'):self.assertEqual(f.read_bytes(),after_power003_sheet(f.name,old(f)))
  self.assertEqual({n for d in E.values() for n in d.values()},{'GND','1V8_AI_AUX','3V3_AI_AUX','AI_AUX18_DISCHARGE_EN','AI_AUX33_DISCHARGE_EN','AI_AUX18_DISCHARGE_DRAIN','AI_AUX33_DISCHARGE_DRAIN'})
 def test_pads_and_positions(self):
  p=O/'DRAFT-placement-study-NOT-FOR-FABRICATION.kicad_pcb';a=after_power003_pads(pads(old(p).decode()));b=pads(p.read_text());self.assertEqual(set(b)-set(a),set(E)|{'U2901','U2902','U2903','C2901','C2902','C2903','R2901'}|{'C3001','C3002'});self.assertEqual(a,{r:b[r] for r in a});self.assertEqual(E,{r:b[r] for r in E})
  self.assertFalse(children(parse(p.read_text()),'segment'));self.assertFalse(children(parse(p.read_text()),'via'))
  p=R/'validation/b0-placement-study.json';a={x['reference']:x for x in json.loads(old(p))['placed']};b={x['reference']:x for x in json.loads(p.read_text())['placed']};self.assertEqual(after_courtyard_repairs(a),{r:b[r] for r in a});self.assertEqual(set(b)-set(a),set(E)|{'U2901','U2902','U2903','C2901','C2902','C2903','R2901'}|{'C3001','C3002'});self.assertTrue(all(b[r]['side']=='B' for r in E))
 def test_bom_geometry(self):
  with (R/'manufacturing/b0-component-inventory-DRAFT.csv').open() as f:rows={r['reference']:r for r in csv.DictReader(f)}
  for r,mpn in {'Q2801':'DMN3200U-7','Q2802':'DMN3200U-7','R2801':'RC1206FR-0733RL','R2802':'RC1206FR-0768RL','R2803':'RC0402FR-0710KL','R2804':'RC0402FR-0710KL'}.items():
   self.assertEqual(rows[r]['candidate_mpn'],mpn);self.assertEqual(rows[r]['production_approved'],'NO');self.assertTrue(rows[r]['footprint_path'])
  for r,expected in [('Q2801',{'1':(-.95,1,.8,.9),'2':(.95,1,.8,.9),'3':(0,-1,.8,.9)}),('R2801',{'1':(-1.6,0,1,1.5),'2':(1.6,0,1,1.5)})]:
   p=parse((R/rows[r]['footprint_path']).read_text());actual={pad[1]:tuple(map(float,one(pad,'at')[1:3]+one(pad,'size')[1:3])) for pad in children(p,'pad')};self.assertEqual(actual,expected)
 def test_resistor_fault_and_rc_screen(self):
  # Illustrative voltage ceiling, tolerance, 25C on-resistance; NOT worst-case temperature or fault qualification.
  for v,r,c in [(1.98,33,40e-6),(3.6,68,10e-6)]:
   self.assertLess(v*v/(r*.99),.25);self.assertLess(v/(r*.99),.061)
   self.assertGreater((r*1.01+.2)*c*math.log(v/.6),.0005)
  self.assertAlmostEqual((33*1.01+.2)*40e-6*math.log(1.98/.6)*1e3,1.601284,places=5)
  self.assertAlmostEqual((68*1.01+.2)*10e-6*math.log(3.6/.6)*1e3,1.234164,places=5)
  # At 0.6 V a constant backfeed >= V/R would prevent reaching the target.
  self.assertLess(.6/(68*1.01+.2),.009)
 def test_deterministic(self):
  files=sorted(P.glob('27-*'))+sorted((P/'The1DarkJ_B0_Discharge035.pretty').glob('*'));before={f:hashlib.sha256(f.read_bytes()).hexdigest() for f in files};subprocess.run([sys.executable,str(P/'generate_discharge.py')],check=True);self.assertEqual(before,{f:hashlib.sha256(f.read_bytes()).hexdigest() for f in files})
if __name__=='__main__':unittest.main(verbosity=2)
