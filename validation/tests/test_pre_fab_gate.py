"""Isolated fail-closed regression fixtures; independent of actual PCB readiness."""
import importlib.util
from pathlib import Path
import tempfile
import unittest
ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('pre_fab_gate', ROOT / 'scripts/pre_fab_gate.py')
pre_fab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pre_fab)

class PreFabTests(unittest.TestCase):
    def test_indented_board_and_nested_nets(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / 'board.kicad_pcb'
            p.write_text('''(kicad_pcb
              (net 0 "") (net 1 "VCC")
              (footprint "X" (property "Reference" "U1") (pad "1" (net 1 "VCC")))
              (footprint "H" (property "Reference" "H1"))
              (segment (net 1)) (via (net 1)) (zone (net 1)))''')
            result = pre_fab.inspect_board(p)
            self.assertEqual([result[x] for x in ('footprints','signal_footprints','tracks','vias','zones','nets')], [2,1,1,1,1,1])
    def test_missing_input_fails_closed(self):
        with tempfile.TemporaryDirectory() as td:
            result = pre_fab.audit(root=Path(td), run_native=False)
            self.assertFalse(result['safe_to_export_fab_files'])
            self.assertFalse(result['checks']['board']['exists'])
    def test_outline_is_not_routed(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            p = root / pre_fab.MECHANICAL_BOARD.relative_to(ROOT)
            p.parent.mkdir(parents=True)
            p.write_text('(kicad_pcb (footprint "H" (property "Reference" "H1")))')
            result = pre_fab.audit(root=root, run_native=False)
            self.assertFalse(result['safe_to_export_fab_files'])
            self.assertTrue(any('routed' in x for x in result['blockers']))
    def test_manifest_binds_child_and_bom(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            for name in ('integrated/root.kicad_sch','integrated/child.kicad_sch','manufacturing/handoff/approved-bom.csv'):
                p = root / name; p.parent.mkdir(parents=True, exist_ok=True); p.write_text('initial')
            initial = pre_fab.manifest_hash(pre_fab.manifest(root))
            (root/'integrated/child.kicad_sch').write_text('changed')
            child = pre_fab.manifest_hash(pre_fab.manifest(root))
            self.assertNotEqual(initial, child)
            (root/'manufacturing/handoff/approved-bom.csv').write_text('changed')
            self.assertNotEqual(child, pre_fab.manifest_hash(pre_fab.manifest(root)))
    def test_duplicate_references_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)/'bad.kicad_pcb'
            p.write_text('(kicad_pcb (footprint "A" (property "Reference" "U1")) (footprint "B" (property "Reference" "U1")))')
            with self.assertRaises(ValueError): pre_fab.inspect_board(p)
if __name__ == '__main__': unittest.main()
