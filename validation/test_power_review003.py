"""Keep historical regressions strict around the exact issue #3 and #15 migrations."""
from copy import deepcopy
from pathlib import Path
import subprocess
import unittest

from power_review003 import after_power003_pads, after_power003_sheet
from test_ai_input_composition import props, parse, children, one

ROOT = Path(__file__).resolve().parent.parent
BASE = '532f879f7d58da1a831ba4c8ba548c7789764eaf'


class PowerMigrationTests(unittest.TestCase):
    def test_patches_match_the_four_changed_sheets(self):
        for name in ('03-flight-imu.kicad_sch', '04-flow-tof.kicad_sch', '05-camera-tap.kicad_sch', '13-ai-n657-bga.kicad_sch'):
            path = 'hardware/rev-b0/sheets/' + name
            old = subprocess.check_output(['git', 'show', BASE + ':' + path], cwd=ROOT)
            # Git fixtures use LF; native Windows checkouts can use CRLF.
            self.assertEqual(after_power003_sheet(name, old), (ROOT/path).read_text().encode())

    def test_unreviewed_historical_change_is_rejected(self):
        path = 'hardware/rev-b0/sheets/13-ai-n657-bga.kicad_sch'
        old = subprocess.check_output(['git', 'show', BASE + ':' + path], cwd=ROOT)
        with self.assertRaises(AssertionError):
            after_power003_sheet(Path(path).name, old.replace(b'VLXSMPS', b'OTHER_NODE'))

    def test_exact_nine_pad_migration_preserves_all_other_nets(self):
        path = 'hardware/rev-b0/DRAFT-placement-study-NOT-FOR-FABRICATION.kicad_pcb'
        def padmap(raw):
            return {props(f)['Reference']: {p[1]:one(p,'net')[2] if one(p,'net') else None
                    for p in children(f,'pad')} for f in children(parse(raw),'footprint')}
        old = padmap(subprocess.check_output(['git','show',BASE+':'+path],cwd=ROOT,text=True))
        saved = deepcopy(old)
        new = padmap((ROOT/path).read_text())
        self.assertEqual(after_power003_pads(old), new)
        self.assertEqual(saved, old)

    def test_other_sheets_and_unknown_pad_migrations_are_not_accepted(self):
        self.assertEqual(b'unchanged', after_power003_sheet('other.kicad_sch', b'unchanged'))
        with self.assertRaises(AssertionError):
            after_power003_pads({'U1301': {'P8':'WRONG', 'R7':'AI_1V8_ANALOG'}})


if __name__ == '__main__':
    unittest.main()
