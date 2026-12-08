"""Static checks for the distinct SMPS supply and local core bypass, not native ERC."""
import csv, unittest
from test_ai_input_composition import O,I,R,graph,parse,children,one,props
class SMPSIntegration(unittest.TestCase):
 def test_source_and_separate_rails(self):
  g=graph(O/'sheets/15-ai-smps-supply.kicad_sch'); b=graph(O/'sheets/13-ai-n657-bga.kicad_sch')
  self.assertEqual(g['U1501']['6'],'AI_PRIMARY_VIN'); self.assertEqual(g['C1501']['1'],'AI_PRIMARY_VIN')
  self.assertEqual(g['U1501']['3'],'AI_1V8_SMPS_INPUT'); self.assertEqual(g['R1501'],{'1':'AI_SMPS_EN','2':'GND'})
  for p in ('J1','J2','J3'): self.assertEqual(b['U1301'][p],g['U1501']['3'])
  for i in range(1322,1328): self.assertEqual(b[f'C{i}'],{'1':'AI_1V8_SMPS_INPUT','2':'GND'})
  self.assertEqual(b['U1301']['F1'],'AI_1V8_PMU_FILTERED'); self.assertEqual(b['FB1301'],{'1':'1V8_AI_AUX','2':'AI_1V8_PMU_FILTERED'})
  self.assertNotEqual(b['FB1301']['1'],g['U1501']['3']); self.assertNotEqual(b['FB1301']['2'],g['U1501']['3'])
 def test_core_bypass(self):
  b=graph(O/'sheets/13-ai-n657-bga.kicad_sch')
  for p in ('M5','M6','M7','M8','M9'): self.assertEqual(b['U1301'][p],'AI_CORE')
  for i in list(range(1301,1305))+list(range(1329,1334)): self.assertEqual(b[f'C{i}'],{'1':'AI_CORE','2':'GND'})
  self.assertEqual(b['L1301'],{'1':'AI_SMPS_SW','2':'AI_CORE'})
 def test_board_and_inventory(self):
  d=parse((O/'DRAFT-placement-study-NOT-FOR-FABRICATION.kicad_pcb').read_text()); parts={props(f).get('Reference'):f for f in children(d,'footprint')}
  g=graph(O/'sheets/15-ai-smps-supply.kicad_sch'); b=graph(O/'sheets/13-ai-n657-bga.kicad_sch')
  for ref in list(g)+[f'C{i}' for i in range(1322,1334)]+['U1301']:
   if ref=='L1501': self.assertNotIn(ref,parts); continue
   expected=(g if ref in g else b)[ref]; pads={p[1]:one(p,'net')[2] if one(p,'net') else None for p in children(parts[ref],'pad') if p[1]}; self.assertEqual(pads,expected,ref)
  with (R/'manufacturing/b0-component-inventory-DRAFT.csv').open() as f: rows={r['reference']:r for r in csv.DictReader(f)}
  self.assertEqual(rows['L1501']['footprint_check'],'MISSING_FOOTPRINT')
  for i in range(1329,1334): self.assertEqual(rows[f'C{i}']['candidate_mpn'],'CL05A105MQ5NNNC')
  self.assertFalse(children(d,'segment'));self.assertFalse(children(d,'via'))
 def test_enable_undriven(self):
  owners=[f.name for f in (O/'sheets').glob('*.kicad_sch') if 'AI_SMPS_EN' in [l[1] for l in children(parse(f.read_text()),'global_label')]]
  self.assertEqual(owners,['15-ai-smps-supply.kicad_sch'])
if __name__=='__main__': unittest.main(verbosity=2)
