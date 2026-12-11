"""Static electrical and placement checks for the reused U320 buck, not native EDA."""
import csv, math, unittest
from test_ai_input_composition import O,I,R,graph,props,parse,children,one
from revb0.aux_rail_overlay import PARTS,apply
from pin_connect_audit import audit as pin_audit
from sexpr_audit import audit as wire_audit

class AuxiliaryRail(unittest.TestCase):
 def setUp(self):
  self.sheet=O/'sheets/06-vision-memory.kicad_sch'
  self.g=graph(self.sheet)
 def test_existing_buck_reused_and_isolated(self):
  old=graph(I/'06-vision-memory.kicad_sch')
  self.assertEqual(set(old),set(self.g))
  old['U320']['7']='AI_PRIMARY_VIN';old['C320']['1']='AI_PRIMARY_VIN'
  self.assertEqual(old,self.g)
  self.assertEqual(self.g['U320'],{'7':'AI_PRIMARY_VIN','1':'AI_AUX_ENABLE_FROM_SEQUENCER','3':'GND','5':'GND','6':'AI_1V8_SW','2':'AI_1V8_FB','8':'AI_1V8_PG','4':None})
  self.assertEqual(self.g['C320'],{'1':'AI_PRIMARY_VIN','2':'GND'})
  self.assertEqual(graph(O/'sheets/20-ai-holdup-input.kicad_sch')['U2001']['6'],self.g['U320']['7'])
 def test_feedback_and_filter(self):
  self.assertEqual(self.g['L320'],{'1':'AI_1V8_SW','2':'1V8_AI_AUX'})
  self.assertEqual(self.g['R320'],{'1':'1V8_AI_AUX','2':'AI_1V8_FB'})
  self.assertEqual(self.g['R321'],{'1':'AI_1V8_FB','2':'GND'})
  self.assertEqual(self.g['C323'],self.g['R320'])
  for r in ('C321','C322'):self.assertEqual(self.g[r],{'1':'1V8_AI_AUX','2':'GND'})
  self.assertAlmostEqual(.6*(1+200e3/100e3),1.8)
 def test_existing_loads_and_default_off(self):
  b=graph(O/'sheets/13-ai-n657-bga.kicad_sch'); cam=graph(O/'sheets/05-camera-tap.kicad_sch')
  self.assertEqual(b['FB1301'],{'1':'1V8_AI_AUX','2':'AI_1V8_PMU_FILTERED'})
  self.assertEqual(b['U1301']['F1'],'AI_1V8_PMU_FILTERED')
  self.assertEqual(b['U1301']['D4'],'1V8_AI_AUX')
  self.assertEqual(cam['U303']['20'],'1V8_AI_AUX')
  self.assertEqual(self.g['R323'],{'1':'AI_AUX_ENABLE_FROM_SEQUENCER','2':'GND'})
  self.assertEqual(self.g['R322'],{'1':'AI_1V8_PG','2':'3V3_AI_MAIN'})
  owners=[f.name for f in (O/'sheets').glob('*.kicad_sch') if 'AI_AUX_ENABLE_FROM_SEQUENCER' in [l[1] for l in children(parse(f.read_text()),'global_label')]]
  self.assertEqual(set(owners),{self.sheet.name,'28-ai-discharge-veto.kicad_sch'})
 def test_bom_and_actual_board_pads(self):
  d=parse((O/'DRAFT-placement-study-NOT-FOR-FABRICATION.kicad_pcb').read_text())
  parts={props(f).get('Reference'):f for f in children(d,'footprint')}
  with (R/'manufacturing/b0-component-inventory-DRAFT.csv').open() as f: rows={r['reference']:r for r in csv.DictReader(f)}
  for ref,(mpn,fp) in PARTS.items():
   self.assertEqual(rows[ref]['candidate_mpn'],mpn);self.assertEqual(rows[ref]['footprint'],fp);self.assertEqual(rows[ref]['production_approved'],'NO')
   self.assertEqual(one(parts[ref],'layer')[1],'B.Cu')
   pins={p[1]:one(p,'net')[2] if one(p,'net') else None for p in children(parts[ref],'pad')}
   self.assertEqual(pins,self.g[ref])
  self.assertEqual(sum(len(self.g[r]) for r in PARTS),26)
  self.assertFalse(children(d,'segment'));self.assertFalse(children(d,'via'))
  def pos(ref,pin):
   f=parts[ref];p=next(p for p in children(f,'pad') if p[1]==pin)
   return tuple(float(a)+float(b) for a,b in zip(one(f,'at')[1:3],one(p,'at')[1:3]))
  self.assertAlmostEqual(math.dist(pos('U320','6'),pos('L320','1')),1.625)
 def test_inductor_manufacturer_dimensions(self):
  fp=I/'revb0/the1darkj-B0-Power010.pretty/TDK_TFM201610ALM_DRAFT.kicad_mod'
  p=children(parse(fp.read_text()),'pad');self.assertEqual([x[1] for x in p],['1','2'])
  self.assertEqual([tuple(map(float,one(x,'size')[1:])) for x in p],[(.6,1.6),(.6,1.6)])
  self.assertAlmostEqual(float(one(p[1],'at')[1])-float(one(p[0],'at')[1])-.6,1.2)
 def test_overlay_and_geometry(self):
  source=(I/'06-vision-memory.kicad_sch').read_text()
  self.assertEqual(apply(source),apply(source))
  self.assertEqual(pin_audit(self.sheet)['unconnected_pin_count'],0)
  self.assertEqual(wire_audit(self.sheet)['copper_short_conflicts'],{})
  self.assertEqual(wire_audit(self.sheet)['labels_not_on_wires'],0)
  self.assertEqual(source.count('(global_label "VBAT_FILTERED"'),2)
 def test_input_headroom_screen(self):
  # Illustrative DC screen only; 475mA and 365mohm are prior modelling assumptions.
  self.assertAlmostEqual(2.8-.475*.365,2.626625)
  self.assertAlmostEqual(2.4+.475*.365,2.573375)
  self.assertGreater(2.8-.475*.365,2.4)
  self.assertLess(2.5-.475*.365,2.4)

if __name__=='__main__':unittest.main(verbosity=2)
