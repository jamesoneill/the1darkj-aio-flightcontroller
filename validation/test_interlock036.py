"""Actual draft net/pad checks and steady-state data-sheet truth table; NOT timing validation."""
from placement_review006 import after_courtyard_repairs
from power_review003 import after_power003_pads, after_power003_sheet
import csv, hashlib, itertools, json, subprocess, sys, unittest
from test_ai_input_composition import O,I,R,graph,props,parse,children,one
from test_control033 import pads
from pin_connect_audit import audit as pin_audit
from sexpr_audit import audit as wire_audit
P=I/'revb0/interlock036';S=O/'sheets';F='28-ai-discharge-veto.kicad_sch';L='/28-ai-discharge-veto/AI_DISCHARGE_QUALIFIED_LOCAL'; BASE='38cb402'
E={
 'U2901':dict(zip('123456',['GND','GND','AI_DISCHARGE_REQUEST',L,'AI_CONTROL_VIN','AI_CONTROL_VALID_RAW'])),
 'U2902':dict(zip('123456',[L,'GND','GND','AI_AUX18_DISCHARGE_EN','AI_CONTROL_VIN','AI_AUX_ENABLE_FROM_SEQUENCER'])),
 'U2903':dict(zip('123456',[L,'GND','GND','AI_AUX33_DISCHARGE_EN','AI_CONTROL_VIN','AI_AUX33_EN'])),
 'R2901':{'1':'AI_DISCHARGE_REQUEST','2':'GND'},
 **{f'C290{i}':{'1':'AI_CONTROL_VIN','2':'GND'} for i in (1,2,3)}}
def old(p):return subprocess.check_output(['git','show',BASE+':'+str(p.relative_to(R))],cwd=R)
class Veto(unittest.TestCase):
 def test_graph(self):
  self.assertEqual(graph(S/F),E);self.assertEqual(graph(P/F),E);self.assertEqual(pin_audit(S/F)['unconnected_pin_count'],0);self.assertEqual(wire_audit(S/F)['copper_short_conflicts'],{});self.assertEqual(wire_audit(S/F)['labels_not_on_wires'],0)
 def test_actual_enable_and_gate_bindings(self):
  for sheet,ref,pin,target in [('06-vision-memory.kicad_sch','U320','1','U2902'),('22-ai-aux33-supply.kicad_sch','U2301','3','U2903')]:self.assertEqual(graph(S/sheet)[ref][pin],E[target]['6'])
  for ref,target in [('Q2801','U2902'),('Q2802','U2903')]:self.assertEqual(graph(S/'27-ai-switched-discharge.kicad_sch')[ref]['1'],E[target]['4'])
  self.assertEqual(graph(S/'26-ai-control-validity.kicad_sch')['U2701']['1'],E['U2901']['6'])
  self.assertEqual(graph(S/'25-ai-control-reservoir.kicad_sch')['U2601']['6'],E['U2901']['5'])
 def test_truth_table_from_pinmap(self):
  # Table 4 Nexperia rev 8.1, tuple C B A; pin values from the actual parsed schematic.
  table=dict(zip(itertools.product((0,1),repeat=3),(0,0,1,1,0,1,0,1)));g=graph(S/F)
  for req,valid,e18,e33 in itertools.product((0,1),repeat=4):
   n={'GND':0,'AI_DISCHARGE_REQUEST':req,'AI_CONTROL_VALID_RAW':valid,'AI_AUX_ENABLE_FROM_SEQUENCER':e18,'AI_AUX33_EN':e33}
   for r in ('U2901','U2902','U2903'):
    p=g[r];n[p['4']]=table[tuple(n[p[k]] for k in ('6','1','3'))]
   self.assertEqual(n['AI_AUX18_DISCHARGE_EN'],int(req and valid and not e18));self.assertEqual(n['AI_AUX33_DISCHARGE_EN'],int(req and valid and not e33))
 def test_prior_sheets_pads_positions(self):
  for f in S.glob('*.kicad_sch'):
   if f.name not in (F,'29-ai-main-retention.kicad_sch'):self.assertEqual(f.read_bytes(),after_power003_sheet(f.name,old(f)))
  p=O/'DRAFT-placement-study-NOT-FOR-FABRICATION.kicad_pcb';a=after_power003_pads(pads(old(p).decode()));b=pads(p.read_text());self.assertEqual(a,{r:b[r] for r in a});self.assertEqual(set(b)-set(a),set(E)|{'C3001','C3002'});self.assertEqual(E,{r:b[r] for r in E});self.assertFalse(children(parse(p.read_text()),'segment'));self.assertFalse(children(parse(p.read_text()),'via'))
  p=R/'validation/b0-placement-study.json';a={x['reference']:x for x in json.loads(old(p))['placed']};b={x['reference']:x for x in json.loads(p.read_text())['placed']};self.assertEqual(after_courtyard_repairs(a),{r:b[r] for r in a});self.assertEqual(set(b)-set(a),set(E)|{'C3001','C3002'});self.assertTrue(all(b[r]['side']=='B' for r in E))
 def test_bom_and_footprint(self):
  with (R/'manufacturing/b0-component-inventory-DRAFT.csv').open() as f:rows={r['reference']:r for r in csv.DictReader(f)}
  for r in E:self.assertEqual(rows[r]['production_approved'],'NO');self.assertTrue(rows[r]['footprint_path']);self.assertTrue(rows[r]['candidate_mpn'])
  for r in ('U2901','U2902','U2903'):self.assertEqual(rows[r]['candidate_mpn'],'74LVC1G97GW,125')
  p=parse((R/rows['U2901']['footprint_path']).read_text());actual={pad[1]:tuple(map(float,one(pad,'at')[1:3]+one(pad,'size')[1:3])) for pad in children(p,'pad')};self.assertEqual(actual,{str(n):(x,y,.75,.4) for n,x,y in [(1,-.975,-.65),(2,-.975,0),(3,-.975,.65),(4,.975,.65),(5,.975,0),(6,.975,-.65)]})
 def test_energy_cost_screen(self):
  # Existing two 10k gate pull-downs dominate the enabled output static load.
  self.assertAlmostEqual(4.2**2*2/9900*1000,3.56363636)
  # At hypothetical 0.9mA control load, source remains above validity threshold only in this ideal screen.
  self.assertGreater(3.28-.0009*444.4,2.33*1.015*1.025)
  # Additional current and timing on 100k supervisor output cannot be ignored.
  self.assertAlmostEqual((1e-6+300e-9)*101000,.1313)
 def test_deterministic(self):
  files=sorted(P.glob('28-*'))+sorted(P.glob('*.pretty/*'));before={f:hashlib.sha256(f.read_bytes()).hexdigest() for f in files};subprocess.run([sys.executable,str(P/'generate_interlock.py')],check=True);self.assertEqual(before,{f:hashlib.sha256(f.read_bytes()).hexdigest() for f in files})
if __name__=='__main__':unittest.main(verbosity=2)
