"""Lock the three ESC sheets to the exact #17 circuit, permitting rigid grid shifts only."""
from decimal import Decimal
from pathlib import Path
import hashlib
import json
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'integrated'))
from sexpr_audit import parse, children, one

# Independent fingerprint of 89fda76 after moving only the four small bypass capacitors 13 mm down.
# Absolute origins are quantised to a 50 mil grid. All relative offsets, UUIDs,
# names, pin numbers, label classes and drawing primitives must remain identical.
# The B0 fingerprint additionally records the four reviewed #15 supply indicators
# and fitted jumper part codes, plus the 24 manufacturer-specific switch lands. The two historical sheets keep their original digests.
ORIGINS = {
    'esc/the1darkj-esc4-rev-a6.kicad_sch': '046d87fd32aaf2f7ee12ae4db6a9d5d664e2e5cf625aa4f84643647616a3be49',
    'integrated/07-four-esc.kicad_sch': 'f18b252dfdb0ce9877941d6cef237a5bbcb61ba32408128f19eab9190961e8e9',
    'hardware/rev-b0/sheets/07-four-esc.kicad_sch': '4b29a682f1b0cd6b940d45886580e7614131a77880ea90c460c4a193b1746b45',
}

def fingerprint(text, source_flags=0, enforce_grid=True):
    tree = parse(text)
    counts = (len(children(tree, 'symbol')), len(children(tree, 'wire')),
              len(children(tree, 'label')) + len(children(tree, 'global_label')),
              len(children(tree, 'no_connect')))
    if counts != (168 + source_flags, 392, 392, 16):
        raise ValueError('incomplete ESC drawing')
    for item in tree[1:]:
        tag = item[0]
        if tag == 'symbol':
            origin = tuple(Decimal(v) for v in one(item,'at')[1:3])
            markers = [one(item, 'at')] + [one(p, 'at') for p in children(item, 'property')]
            # Keep the expected symbol grid cell itself in the hash too.
            item.append(['grid-cell', *[round(v/Decimal('1.27')) for v in origin]])
        elif tag == 'wire':
            markers = children(one(item,'pts'), 'xy')
        elif tag in ('label','global_label','no_connect'):
            markers = [one(item,'at')]
        else:
            continue
        for m in markers:
            for j in [1,2]:
                v = Decimal(m[j])
                um = round(v*1000)
                if abs(um - v*1000) > Decimal('0.00001'):
                    raise ValueError('sub-micrometre drawing change')
                if enforce_grid and um % 1270:
                    raise ValueError('off-grid electrical point')
                m[j] = um - round(origin[j-1]*1000)
    return hashlib.sha256(json.dumps(tree, separators=(',', ':')).encode()).hexdigest()

class Grid017(unittest.TestCase):
    def test_rigid_relocation_only(self):
        for path, digest in ORIGINS.items():
            self.assertEqual(fingerprint((ROOT/path).read_text(), 4 if path.startswith('hardware/') else 0), digest, path)

    def test_reject_detached_stub(self):
        text = (ROOT/list(ORIGINS)[2]).read_text()
        self.assertIn('(xy 60.96 68.58)', text)
        with self.assertRaisesRegex(ValueError, 'off-grid'):
            fingerprint(text.replace('(xy 60.96 68.58)', '(xy 60.97 68.58)', 1), 4)
        self.assertNotEqual(fingerprint(text.replace('(xy 60.96 68.58)', '(xy 62.23 68.58)', 1), 4), list(ORIGINS.values())[2])

if __name__=='__main__':
    unittest.main(verbosity=2)
