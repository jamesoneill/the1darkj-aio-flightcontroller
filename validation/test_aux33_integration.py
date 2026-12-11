"""Static checks for the switched auxiliary supply. Not native EDA or timing verification."""
from placement_review006 import after_courtyard_repairs
from power_review003 import after_power003_pads, after_power003_sheet
import csv, json, math, subprocess, unittest
from test_ai_input_composition import O,I,R,graph,props,parse,children,one
from pin_connect_audit import audit as pin_audit
from sexpr_audit import audit as wire_audit
S=O/'sheets/22-ai-aux33-supply.kicad_sch'
class Aux33(unittest.TestCase):
 def test_switch_pins_and_default_off(self):
  g=graph(S)
  self.assertEqual(g,{'U2301':{'1':'3V3_AI_MAIN','2':'GND','3':'AI_AUX33_EN','4':'AI_AUX33_CT','5':'3V3_AI_AUX','6':'3V3_AI_AUX'},'C2301':{'1':'3V3_AI_MAIN','2':'GND'},'C2302':{'1':'AI_AUX33_CT','2':'GND'},'R2301':{'1':'AI_AUX33_EN','2':'GND'}})
  self.assertEqual(graph(O/'sheets/16-ai-main-supply.kicad_sch')['U1601']['6'],g['U2301']['1'])
  self.assertEqual({f.name for f in (O/'sheets').glob('*.kicad_sch') if 'AI_AUX33_EN' in [l[1] for l in children(parse(f.read_text()),'global_label')]},{S.name,'28-ai-discharge-veto.kicad_sch'})
 def test_loads_and_existing_sheets_unchanged(self):
  for name in ('05-camera-tap','06-vision-memory','13-ai-n657-bga','02-regulated-power','09-analogue-video','03-flight-imu'):
   p=O/'sheets'/(name+'.kicad_sch')
   # Original root/sheet UUIDs are stable. This feature must not alter these circuits.
   self.assertEqual(p.read_bytes(),after_power003_sheet(p.name,subprocess.check_output(['git','show','66a960a:'+str(p.relative_to(R))],cwd=R)))
  self.assertEqual(graph(O/'sheets/06-vision-memory.kicad_sch')['U321']['8'],'3V3_AI_AUX')
  self.assertEqual(graph(O/'sheets/05-camera-tap.kicad_sch')['U303']['10'],'3V3_AI_AUX')
  self.assertEqual(graph(O/'sheets/13-ai-n657-bga.kicad_sch')['U1301']['K12'],'3V3_AI_AUX')
 def test_board_and_bom(self):
  b=parse((O/'DRAFT-placement-study-NOT-FOR-FABRICATION.kicad_pcb').read_text()); parts={props(x).get('Reference'):x for x in children(b,'footprint')}
  with (R/'manufacturing/b0-component-inventory-DRAFT.csv').open() as f: rows={r['reference']:r for r in csv.DictReader(f)}
  g=graph(S)
  for ref,pins in g.items():
   self.assertEqual(pins,{p[1]:one(p,'net')[2] for p in children(parts[ref],'pad')});self.assertEqual(one(parts[ref],'layer')[1],'B.Cu');self.assertTrue(rows[ref]['candidate_mpn']);self.assertEqual(rows[ref]['production_approved'],'NO')
  self.assertEqual(sum(map(len,g.values())),12);self.assertFalse(children(b,'segment'));self.assertFalse(children(b,'via'))
 def test_footprint(self):
  p=I/'revb0/the1darkj-B0-Power010.pretty/TI_DBV0006A_AUX33_DRAFT.kicad_mod';pads=children(parse(p.read_text()),'pad')
  self.assertEqual({a[1]:tuple(map(float,one(a,'at')[1:3])) for a in pads},{'1':(-1.3,-.95),'2':(-1.3,0),'3':(-1.3,.95),'4':(1.3,.95),'5':(1.3,0),'6':(1.3,-.95)})
  for a in pads:self.assertEqual(tuple(map(float,one(a,'size')[1:])),(1.1,.6));self.assertEqual(float(one(a,'solder_mask_margin')[1]),.05)
  self.assertAlmostEqual(.95-.6-.1,.25)
 def test_geometry(self):
  self.assertEqual(pin_audit(S)['unconnected_pin_count'],0);self.assertEqual(wire_audit(S)['copper_short_conflicts'],{});self.assertEqual(wire_audit(S)['labels_not_on_wires'],0)
 def test_typical_timing_screens(self):
  # 1.5uF nominal existing bypass; 10uF illustrative future load. No bound during VIN collapse.
  self.assertAlmostEqual(35*1.5e-6*math.log(3.3/.6)*1e6,89.49927485,places=5)
  self.assertGreater(35*10e-6*math.log(3.3/.6),250e-6)
  self.assertAlmostEqual(.2*.08,.016);self.assertAlmostEqual(.2**2*.08,.0032)
  self.assertAlmostEqual(10e-6*.8*3.3/850e-6,.0310588235294)
 def test_preserved_placement(self):
  p='validation/b0-placement-study.json'; old=json.loads(subprocess.check_output(['git','show','66a960a:'+p],cwd=R));new=json.loads((R/p).read_text());a={x['reference']:x for x in old['placed']};b={x['reference']:x for x in new['placed']}
  self.assertEqual(after_courtyard_repairs(a),{r:b[r] for r in a});self.assertTrue({'U2301','C2301','C2302','R2301'} <= set(b)-set(a))
if __name__=='__main__':unittest.main(verbosity=2)
