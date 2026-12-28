"""Guard the recovered B0 sites, independent of the test-grid DRC."""
import csv
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'integrated'))
from revb0.lands016 import assign
from sexpr_audit import parse, children, one


class Lands(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with (ROOT / 'manufacturing/b0-component-inventory-DRAFT.csv').open(newline='') as f:
            cls.bom = {r['reference']: r for r in csv.DictReader(f)}
        cls.plan = assign.sites()

    def pads(self, ref):
        p = ROOT / self.bom[ref]['footprint_path']
        fp = parse(p.read_text())
        return {i[1]: tuple(float(x) for k in ('at', 'size') for x in one(i, k)[1:3])
                for i in children(fp, 'pad') if i[1]}

    def test_all_missing_files_are_visible(self):
        missing = set()
        for ref, r in self.bom.items():
            if r['on_board'] == '0':
                continue
            path = ROOT / r['footprint_path']
            if not path.is_file():
                missing.add(ref)
                self.assertTrue(r['footprint_check'].startswith('MISSING_'), ref)
            else:
                self.assertFalse(r['footprint_check'].startswith('MISSING_'), ref)
        self.assertEqual(missing, {'FB1301', 'FB1302', 'J1201', 'J1202', 'J902', 'L1301', 'Y301'})
        for file in (None, ROOT / 'absent.kicad_mod'):
            self.assertEqual(assign.inventory_status(True, 'DRAFT:absent', file),
                             'MISSING_BUNDLED_GEOMETRY')

    def test_assignment_scope_and_dnp(self):
        table = parse((ROOT / 'hardware/rev-b0/fp-lib-table').read_text())
        aliases = {one(r, 'name')[1]: one(r, 'uri')[1].replace('${KIPRJMOD}', str(ROOT / 'hardware/rev-b0'))
                   for r in children(table, 'lib')}
        assign.verify(aliases, self.plan)
        self.assertEqual(len(self.plan), 37)
        self.assertEqual({k for k in self.plan if self.bom[k]['dnp'] == '1'}, {'FB903', 'Q620'})
        for ref, r in self.plan.items():
            self.assertEqual(self.bom[ref]['footprint'], r['candidate'])
            self.assertEqual(self.bom[ref]['production_approved'], 'NO')

    def test_changed_site_rejected(self):
        name = '10-elrs-rf.kicad_sch'
        original = (ROOT / 'integrated/revb0' / name).read_text()
        assign.apply(original, name, self.plan)
        for term in ('"U1004"', '"2450FM07D0034T"', '"Anyleaf_Shared:2450FM07D0034"'):
            with self.subTest(term=term), self.assertRaises(ValueError):
                assign.apply(original.replace(term, '"unreviewed"'), name, self.plan)

    def test_esc_and_radio(self):
        for ref in ['U701', 'U702', 'U703', 'U704']:
            pads = self.pads(ref)
            self.assertEqual(len(pads), 21)
            self.assertEqual(pads['21'], (0, 0, 1.8, 1.8))
            for pin, (x, y) in zip(('1','6','11','16'), [(-1,-1), (-1,1), (1,1), (1,-1)]):
                self.assertEqual(pads[pin], (x*1.25, y*1.25, .30, .30))
        radio = self.pads('U1004')
        self.assertEqual(radio, {'1': (-.6,0,.55,.55), '3': (.6,0,.55,.55),
                                 '2': (0,.35,.3,.5), '4': (0,-.35,.3,.5)})
        self.assertEqual(self.pads('U1006')['25'], (0, 0, 2.7, 1.7))
        self.assertEqual(set(self.pads('J1101')), {'1', '2', '3'})
        gps = self.pads('U1101')
        self.assertEqual(len(gps), 53)
        for key, xy in gps.items():
            self.assertEqual(xy, ((int(key[1])-5)/2, ('ABCDEFGHJ'.index(key[0])-4)/2, .27, .27))

    def test_ti_and_coilcraft(self):
        self.assertEqual(self.pads('U610'), self.pads('U1601'))
        self.assertEqual(self.pads('U670'), self.pads('U1601'))
        for ref in ('L610', 'L620'):
            self.assertEqual(self.pads(ref), {'1': (-1.185,0,.98,3.4), '2': (1.185,0,.98,3.4)})
        for ref, n, dx, length in [('U620', 3, .74, .67), ('U1401', 4, 1.55, .85)]:
            pads = self.pads(ref)
            self.assertEqual(len(pads), 2*n)
            for i in range(n):
                y = (i-(n-1)/2)/2
                self.assertEqual(pads[str(i+1)], (-dx,y,length,.30))
                self.assertEqual(pads[str(2*n-i)], (dx,y,length,.30))
