"""Synthetic input regressions. No measurements."""
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from airframe import BOARD, TEMPLATE, audit, budget, cone_margin, extract
from frame import optical_extent, parse


class Airframe(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.board = extract(BOARD)

    def setUp(self):
        self.data = json.loads(TEMPLATE.read_bytes())

    def test_default_discloses_h1_mismatch_and_unknowns(self):
        r = audit(self.board, self.data)
        self.assertFalse(r['arrows_aligned_to_h1'])
        self.assertEqual(r['h1_to_front_deg'], 45)
        self.assertAlmostEqual(r['projected_margins_mm']['board_to_guard'], 8.70)
        self.assertEqual(r['candidate_four_motor_g_by_kv'], {'18000': 11.8, '22000': 11.16})
        self.assertIsNone(r['budget']['all_up_g'])
        self.assertIsNone(r['budget']['mission_Wh'])
        self.assertIsNone(r['pack_margins_mm'])
        self.assertEqual(r['cone_margin_mm'], {'U503': None, 'U504': None})
        self.assertFalse(r['release'] or r['fit_verified'])

    def test_mixed_curve_fails_closed(self):
        fp = parse('(footprint "fixture" (fp_rect (start -1 -1) (end 1 1) '
                   '(stroke (width .05)) (layer "B.CrtYd")) '
                   '(fp_curve (pts (xy 10 1)) (layer "B.CrtYd")))')
        with self.assertRaisesRegex(ValueError, 'unsupported'):
            optical_extent(fp)

    def test_duplicate_mount_rejected(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp)/'duplicate'
            path.write_text(BOARD.read_text().replace('"Reference" "H2"', '"Reference" "H1"', 1))
            with self.assertRaisesRegex(ValueError, 'duplicate mechanical reference'):
                extract(path)

    def test_projected_pack_and_cone(self):
        pack = dict(x=0, y=0, width=8, depth=10, height=9, reserve=.2, source='fixture')
        self.data['pack_mm'] = pack
        result = audit(self.board, self.data)
        self.assertIn('pack_downward_aperture', result['contacts_or_overlaps'])
        pack.update(x=35, y=35)
        self.data['cones_mm']['U503'] = dict(half_angle_deg=45, distance_to_exit=20,
                                            offset_and_tolerance=.2, source='fixture')
        result = audit(self.board, self.data)
        self.assertIn('pack_prop', result['contacts_or_overlaps'])
        self.assertIn('cone_U503', result['contacts_or_overlaps'])
        self.assertNotIn('pack_downward_aperture', result['contacts_or_overlaps'])
        self.assertAlmostEqual(cone_margin(10, self.data['cones_mm']['U503']), -10.2)

    def test_nonphysical_inputs(self):
        for value in (90, 0, -1, True, float('nan'), float('inf')):
            with self.assertRaises(ValueError):
                cone_margin(10, dict(half_angle_deg=value, distance_to_exit=2,
                                     offset_and_tolerance=0, source='fixture'))
        self.data['diagonal_mm'] = 80
        self.assertIn('board_to_guard', audit(self.board, self.data)['contacts_or_overlaps'])

    def test_mission_integration_and_mass_accounting(self):
        masses = self.data['mass_g']
        for key in masses:
            masses[key] = dict(g=2, source='fixture')
        phases = [dict(seconds=90, mean_battery_w=8, source='fixture'),
                  dict(seconds=30, mean_battery_w=12, source='fixture')]
        self.assertEqual(budget(masses, phases)['all_up_g'], 20)
        self.assertAlmostEqual(budget(masses, phases)['mission_Wh'], .3)
        masses['vtx'] = None
        self.assertIsNone(budget(masses, phases)['all_up_g'])
        self.assertEqual(budget(masses, phases)['entered_subtotal_g'], 18)
        for value in (-1, None, float('inf'), False):
            phases[0]['seconds'] = value
            with self.assertRaises(ValueError):
                budget(masses, phases)
        with self.assertRaises(ValueError):
            budget({**masses, 'duplicated_pack': None}, None)
        with self.assertRaises(ValueError):
            budget({**masses, 'vtx': dict(g=1)}, None)


if __name__ == '__main__':
    unittest.main()
