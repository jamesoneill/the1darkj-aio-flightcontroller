"""Protect whole-board ERC against fictitious subsection power/signal drivers."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'integrated'))
from revb0.erc_boundary_overlay import apply
from sexpr_audit import children, one, parse


def refs(raw):
    return {next(p[2] for p in children(s, 'property') if p[1] == 'Reference'): s
            for s in children(parse(raw), 'symbol')}


class BoundaryOverlayTests(unittest.TestCase):
    def test_nonphysical_boundary_cannot_supply_or_drive_any_net(self):
        source = (ROOT / 'integrated/04-flow-tof.kicad_sch').read_text()
        result = apply(source, '04-flow-tof.kicad_sch')
        boundary = refs(result)['IF1']
        self.assertEqual(['on_board', 'no'], one(boundary, 'on_board'))
        lib = next(s for s in children(one(parse(result), 'lib_symbols'), 'symbol')
                   if s[1] == one(boundary, 'lib_id')[1])
        pins = [p for s in children(lib, 'symbol') for p in children(s, 'pin')]
        self.assertEqual(12, len(pins))
        self.assertEqual({'passive'}, {p[1] for p in pins})
        # Physical topology is unchanged, including all global net names.
        for key in ('wire', 'global_label', 'no_connect'):
            self.assertEqual(children(parse(source), key), children(parse(result), key))

    def test_fc_external_flags_and_gyro_supply(self):
        source = (ROOT / 'integrated/03-flight-imu.kicad_sch').read_text()
        result = apply(source, '03-flight-imu.kicad_sch')
        before, after = refs(source), refs(result)
        self.assertEqual({'#FLG01', '#FLG03', '#FLG04'}, before.keys() - after.keys())
        self.assertEqual(set(), after.keys() - before.keys())
        for ref in after:
            self.assertEqual(before[ref], after[ref], ref)
        self.assertIn('#FLG02', after)  # VDDA is fed through physical R101.
        self.assertNotIn('"+3V3_IMU"', result)
        self.assertEqual(3, len(children(parse(source), 'wire')) - len(children(parse(result), 'wire')))

    def test_boundary_rejects_a_fitted_host_driver(self):
        source = (ROOT / 'integrated/04-flow-tof.kicad_sch').read_text()
        source = source.replace('(on_board no)', '(on_board yes)')
        with self.assertRaises(AssertionError):
            apply(source, '04-flow-tof.kicad_sch')

    def test_no_other_sheet_is_rewritten(self):
        for name in ('01-battery-reservoir.kicad_sch', '06-vision-memory.kicad_sch'):
            source = (ROOT / 'integrated' / name).read_text()
            self.assertEqual(source, apply(source, name))

    def test_camera_only_changes_reset_bias_and_its_note(self):
        name = '05-camera-tap.kicad_sch'
        source = (ROOT / 'integrated' / name).read_text()
        original, result = parse(source), parse(apply(source, name))
        old = [b for b in original if b not in result]
        new = [b for b in result if b not in original]
        self.assertEqual([b[0] for b in old], ['global_label', 'text'])
        self.assertEqual(old[0][1], 'GND')
        self.assertEqual(new[0][1], '3V3_AI_AUX')
        self.assertEqual(new[0][2:], old[0][2:])
        self.assertEqual(new[1][2:], old[1][2:])
        self.assertEqual([b[0] for b in new], ['global_label', 'text'])


if __name__ == '__main__':
    unittest.main()
