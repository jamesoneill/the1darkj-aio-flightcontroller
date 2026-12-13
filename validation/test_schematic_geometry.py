#!/usr/bin/env python3
"""Regression for endpoint shorts, crossing semantics and NC conflicts. Not native ERC."""
from pathlib import Path
import sys,tempfile,unittest
R=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(R/'integrated'))
from sexpr_audit import audit

def wire(a,b):return f'(wire (pts (xy {a[0]} {a[1]}) (xy {b[0]} {b[1]})))'
def label(n,q):return f'(global_label "{n}" (at {q[0]} {q[1]} 0))'

class Geometry(unittest.TestCase):
    def check(self,*items):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'test.kicad_sch';p.write_text('(kicad_sch '+' '.join(items)+')')
            return audit(p)
    def test_overlapping_endpoints(self):
        a=self.check(wire((0,0),(10,0)),wire((5,0),(15,0)),label('VDD',(0,0)),label('GND',(15,0)))
        self.assertEqual(list(a['copper_short_conflicts'].values()),[['GND','VDD']])
    def test_t_endpoint(self):
        a=self.check(wire((0,0),(10,0)),wire((5,0),(5,5)),label('A',(0,0)),label('B',(5,5)))
        self.assertTrue(a['copper_short_conflicts'])
    def test_crossing_without_junction(self):
        a=self.check(wire((0,0),(10,0)),wire((5,-5),(5,5)),label('A',(0,0)),label('B',(5,5)))
        self.assertFalse(a['copper_short_conflicts'])
    def test_crossing_with_junction(self):
        a=self.check(wire((0,0),(10,0)),wire((5,-5),(5,5)),label('A',(0,0)),label('B',(5,5)),'(junction (at 5 0))')
        self.assertTrue(a['copper_short_conflicts'])
    def test_no_connect_on_wire(self):
        a=self.check(wire((0,0),(10,0)),'(no_connect (at 5 0))','(no_connect (at 5 1))')
        self.assertEqual(a['no_connect_conflicts'],[(50000,0)])
    def test_no_connect_on_label(self):
        a=self.check(label('A',(5,0)),'(no_connect (at 5 0))')
        self.assertEqual(a['no_connect_conflicts'],[(50000,0)])
    def test_historical_019_defect(self):
        # Exact wire/label coordinates from 89fda76:integrated/07-four-esc.kicad_sch,
        # reduced to the four ambiguous wire groups for shallow-checkout CI.
        a=audit(R/'validation/fixtures/esc-019-overlap.sexpr')
        self.assertEqual(len(a['copper_short_conflicts']),4)
        self.assertEqual({tuple(v) for v in a['copper_short_conflicts'].values()},{(f'E{i}_VDD','GND') for i in range(1,5)})
    def test_all_generated_sheets(self):
        files=sorted((R/'hardware/rev-b0/sheets').glob('*.kicad_sch'));self.assertEqual(len(files),30)
        reports=[audit(p) for p in files]
        for r in reports:
            self.assertFalse(r['copper_short_conflicts'],r['file']);self.assertFalse(r['no_connect_conflicts'],r['file'])
        print(f"Audited {len(files)} sheets, {sum(r['wires'] for r in reports)} wires, {sum(r['no_connect_markers'] for r in reports)} NC markers")
if __name__=='__main__':unittest.main(verbosity=2)
