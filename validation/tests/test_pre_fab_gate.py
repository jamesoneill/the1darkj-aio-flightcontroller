"""Non-hardware, fail-closed tests for the prototype fabrication release tool."""
from __future__ import annotations
import csv
import importlib.util
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('pre_fab_gate', ROOT / 'scripts/pre_fab_gate.py')
pre_fab = importlib.util.module_from_spec(spec)
assert spec.loader
spec.loader.exec_module(pre_fab)


class PreFabTests(unittest.TestCase):
    def test_actual_A8_mechanical_board_has_no_signal_circuit(self):
        result = pre_fab.inspect_board(pre_fab.MECHANICAL_BOARD)
        self.assertEqual(result['signal_footprints'], 0)
        self.assertEqual(result['tracks'], 0)
        self.assertEqual(result['nets'], 0)
        self.assertEqual(result['footprints'], 4)

    def test_actual_A8_is_blocked(self):
        result = pre_fab.audit(run_native=False)
        self.assertFalse(result['safe_to_export_fab_files'])
        self.assertTrue(any('routed' in blocker for blocker in result['blockers']))
        self.assertTrue(any('firmware' in blocker for blocker in result['blockers']))
        self.assertTrue(any('electrical PCB' in blocker for blocker in result['blockers']))
        self.assertGreater(result['checks']['bom_footprints']['missing_count'], 0)

    def test_missing_input_fails_closed(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            result = pre_fab.audit(root=root, run_native=False)
            self.assertFalse(result['safe_to_export_fab_files'])
            self.assertFalse(result['checks']['board']['exists'])
            self.assertTrue(result['blockers'])

    def test_export_refuses_before_writing_gerbers(self):
        with tempfile.TemporaryDirectory() as temp:
            report = Path(temp) / 'pre_fab.json'
            output = ROOT / 'manufacturing/handoff/prototype-gerbers'
            self.assertFalse(output.exists(), 'Expected no prior fabrication output')
            p = subprocess.run([sys.executable, str(ROOT / 'scripts/pre_fab_gate.py'),
                                '--export', '--report', str(report)],
                               cwd=ROOT, capture_output=True, text=True)
            self.assertEqual(p.returncode, 2)
            self.assertIn('REFUSED', p.stderr)
            self.assertFalse(output.exists())
            self.assertTrue(report.exists())

    def test_inventory_lists_fitted_and_missing_refs(self):
        inventory = pre_fab.read_inventory(pre_fab.INVENTORY)
        refs = [r['reference'] for r in inventory]
        self.assertEqual(len(refs), len(set(refs)))
        self.assertGreater(len(inventory), 300)
        self.assertTrue(any(not r['footprint'] for r in inventory))


if __name__ == '__main__':
    unittest.main()
