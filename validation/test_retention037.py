"""Static candidate bulk reservoir checks. No native EDA or physical qualification."""
from placement_review006 import after_courtyard_repairs
from power_review003 import after_power003_pads, after_power003_sheet
import csv,json,subprocess,sys,unittest,hashlib
from test_ai_input_composition import O,I,R,graph,parse,children,one
from test_control033 import pads
from pin_connect_audit import audit as pin_audit
from sexpr_audit import audit as wire_audit
P=I/'revb0/retention037';S=O/'sheets';F='29-ai-main-retention.kicad_sch';BASE='8667f0c'; E={r:{'1':'AI_PRIMARY_VIN','2':'GND'} for r in ('C3001','C3002')}
sys.path.insert(0,str(P));from retention_screen import screen,C_TOL,C_NOM,LEAK,MASS_G

def old(p):return subprocess.check_output(['git','show',BASE+':'+str(p.relative_to(R))],cwd=R)
class Retention(unittest.TestCase):
 def test_connectivity(self):
  self.assertEqual(graph(S/F),E);self.assertEqual(graph(P/F),E);self.assertEqual(pin_audit(S/F)['unconnected_pin_count'],0);self.assertEqual(wire_audit(S/F)['copper_short_conflicts'],{});self.assertEqual(wire_audit(S/F)['labels_not_on_wires'],0)
  self.assertEqual(graph(S/'20-ai-holdup-input.kicad_sch')['U2001']['6'],'AI_PRIMARY_VIN')
 def test_all_previous_sheets_unchanged(self):
  for f in S.glob('*.kicad_sch'):
   if f.name!=F:self.assertEqual(f.read_bytes(),after_power003_sheet(f.name,old(f)))
 def test_pads_and_placement(self):
  p=O/'DRAFT-placement-study-NOT-FOR-FABRICATION.kicad_pcb';a=after_power003_pads(pads(old(p).decode()));b=pads(p.read_text());self.assertEqual(a,{r:b[r] for r in a});self.assertEqual(set(b)-set(a),set(E));self.assertEqual(E,{r:b[r] for r in E});self.assertFalse(children(parse(p.read_text()),'segment'));self.assertFalse(children(parse(p.read_text()),'via'))
  p=R/'validation/b0-placement-study.json';a={x['reference']:x for x in json.loads(old(p))['placed']};b={x['reference']:x for x in json.loads(p.read_text())['placed']};self.assertEqual(after_courtyard_repairs(a),{r:b[r] for r in a});self.assertEqual(set(b)-set(a),set(E));self.assertTrue(all(b[r]['side']=='B' for r in E))
 def test_polarity_and_lands(self):
  with (R/'manufacturing/b0-component-inventory-DRAFT.csv').open() as f:rows={r['reference']:r for r in csv.DictReader(f)}
  for r in E:self.assertEqual(rows[r]['production_approved'],'NO');self.assertEqual(rows[r]['candidate_mpn'],'T520W477M006ATE035')
  p=parse((R/rows['C3001']['footprint_path']).read_text());self.assertEqual({x[1]:tuple(map(float,one(x,'at')[1:3]+one(x,'size')[1:3])) for x in children(p,'pad')},{'1':(-3.12,0,2.37,2.43),'2':(3.12,0,2.37,2.43)})
  self.assertAlmostEqual(2*3.12-2.37,3.87)
 def test_screen(self):
  self.assertAlmostEqual(C_TOL,752e-6);self.assertAlmostEqual(MASS_G,.4459);self.assertAlmostEqual(LEAK,592.2e-6)
  self.assertAlmostEqual(screen(3.28,2.8,.5,esr=0,leakage=0),C_TOL*(3.28**2-2.8**2))
  self.assertGreater(screen(3.28,2.8,.5),.002);self.assertLess(screen(3.28,3.11605,.5),.001)
  self.assertLess(screen(3.0,2.8,.5),.001);self.assertLess(screen(3.28,2.8,1),.0012)
  self.assertLess(screen(3.28,2.8,.5),screen(3.28,2.8,.5,esr=0,leakage=0))
  with self.assertRaises(ValueError):screen(2.8,3,.5)
  self.assertEqual(screen(3,2.99,1,esr=1),0)
 def test_deterministic(self):
  files=sorted(P.glob('29-*'))+sorted(P.glob('*.pretty/*'));before={f:hashlib.sha256(f.read_bytes()).hexdigest() for f in files};subprocess.run([sys.executable,str(P/'generate_retention.py')],check=True);self.assertEqual(before,{f:hashlib.sha256(f.read_bytes()).hexdigest() for f in files})
if __name__=='__main__':unittest.main(verbosity=2)
