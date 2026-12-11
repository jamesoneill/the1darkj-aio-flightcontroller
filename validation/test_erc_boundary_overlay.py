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

    def test_only_redundant_fc_flags_and_their_stubs_are_removed(self):
        source = (ROOT / 'integrated/03-flight-imu.kicad_sch').read_text()
        result = apply(source, '03-flight-imu.kicad_sch')
        before, after = refs(source), refs(result)
        self.assertEqual({'#FLG01', '#FLG04'}, before.keys() - after.keys())
        self.assertEqual(set(), after.keys() - before.keys())
        for ref in after:
            self.assertEqual(before[ref], after[ref], ref)
        self.assertIn('#FLG02', after); self.assertIn('#FLG03', after)
        self.assertEqual(2, len(children(parse(source), 'wire')) - len(children(parse(result), 'wire')))

    def test_boundary_rejects_a_fitted_host_driver(self):
        source = (ROOT / 'integrated/04-flow-tof.kicad_sch').read_text()
        source = source.replace('(on_board no)', '(on_board yes)')
        with self.assertRaises(AssertionError):
            apply(source, '04-flow-tof.kicad_sch')

    def test_no_other_sheet_is_rewritten(self):
        for name in ('01-battery-reservoir.kicad_sch', '05-camera-tap.kicad_sch'):
            source = (ROOT / 'integrated' / name).read_text()
            self.assertEqual(source, apply(source, name))


if __name__ == '__main__':
    unittest.main()
