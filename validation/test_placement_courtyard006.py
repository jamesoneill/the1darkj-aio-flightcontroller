"""Native finding regression: circular testpoint courtyards and exact migration.

These static checks do not qualify routing, land patterns or fabrication.
"""
import csv
import hashlib
import json
import runpy
import subprocess
import unittest
from copy import deepcopy
from pathlib import Path

from placement_review006 import AON_RELOCATIONS, RELOCATIONS, after_courtyard_repairs

ROOT = Path(__file__).resolve().parents[1]
BASELINE = '532f879f7d58da1a831ba4c8ba548c7789764eaf'
BOARD = 'hardware/rev-b0/DRAFT-placement-study-NOT-FOR-FABRICATION.kicad_pcb'
REPORT = 'validation/b0-placement-study.json'


class CircularCourtyard(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.before_board = subprocess.check_output(['git', 'show', BASELINE + ':' + BOARD], cwd=ROOT).decode()
        cls.before_report = json.loads(subprocess.check_output(['git', 'show', BASELINE + ':' + REPORT], cwd=ROOT))
        cls.board_hash = hashlib.sha256((ROOT / BOARD).read_bytes()).hexdigest()
        cls.report_hash = hashlib.sha256((ROOT / REPORT).read_bytes()).hexdigest()
        cls.generator = runpy.run_path(str(ROOT / 'hardware/place_rev_b0_study.py'))
        cls.current = json.loads((ROOT / REPORT).read_text())

    def test_circular_courtyard_is_not_copper_pad(self):
        # Bundled testpoint: 1 mm copper diameter; 2 mm courtyard diameter.
        # Conservatively include the 0.05 mm courtyard stroke on both sides.
        bbox = self.generator['courtyard_bbox']
        for reference in RELOCATIONS:
            self.assertEqual(bbox(reference), (-1.025, -1.025, 1.025, 1.025))

    def test_only_reviewed_positions_change(self):
        old = {row['reference']: row for row in self.before_report['placed']}
        new = {row['reference']: row for row in self.current['placed']}
        self.assertEqual(after_courtyard_repairs(old), new)
        self.assertEqual({r for r in old if old[r] != new[r]}, set(RELOCATIONS) | set(AON_RELOCATIONS) | {'U101', 'U102', 'U1301'})
        difference = {k for k in old['U1301'] if old['U1301'][k] != new['U1301'][k]}
        self.assertEqual(difference, {'connected_named_pads'})
        # Compare every actual footprint pose independently of regenerated net IDs.
        # Other reviewed schematic workstreams may legitimately update pin nets;
        # their connectivity tests remain authoritative for those changes.
        parse = self.generator['parse']
        children = self.generator['children']
        one = self.generator['one']
        props = self.generator['props']
        def poses(text):
            return {props(part)['Reference']: (one(part, 'at'), one(part, 'layer'))
                    for part in children(parse(text), 'footprint')}
        before_poses = poses(self.before_board)
        after_poses = poses((ROOT / BOARD).read_text())
        for reference, (old_xy, new_xy, side) in (RELOCATIONS | AON_RELOCATIONS).items():
            self.assertEqual(tuple(map(float, before_poses[reference][0][1:3])), old_xy)
            before_poses[reference][0][1:3] = list(map(str, new_xy))
        self.assertEqual(before_poses, after_poses)

    def test_repaired_envelopes_are_clear(self):
        loc = self.generator['loc']
        rect = self.generator['courtyard_rect']
        disjoint = self.generator['disjoint']
        for reference in loc:
            envelope = rect(reference, *loc[reference])
            self.assertTrue(self.generator['inside'](envelope))
            for other, position in loc.items():
                if other != reference and position[2] == loc[reference][2]:
                    self.assertTrue(disjoint(envelope, rect(other, *position)), (reference, other))
            self.assertTrue(all(disjoint(envelope, hole) for hole in self.generator['mounts']))

    def test_exact_migration_rejects_stale_anchor(self):
        old = {row['reference']: row for row in self.before_report['placed']}
        mutated = deepcopy(old)
        mutated['TP1601']['x_mm'] += 0.25
        with self.assertRaises(AssertionError):
            after_courtyard_repairs(mutated)
        self.assertEqual(old['TP1601']['x_mm'], 128.75)

    def test_generator_is_deterministic(self):
        self.assertEqual(hashlib.sha256((ROOT / BOARD).read_bytes()).hexdigest(), self.board_hash)
        self.assertEqual(hashlib.sha256((ROOT / REPORT).read_bytes()).hexdigest(), self.report_hash)

    def test_release_status_remains_partial_unrouted(self):
        self.assertEqual(self.current['status'], 'PARTIAL / UNROUTED / NOT FOR FABRICATION')
        self.assertEqual(self.current['placed_electrical_footprints'], 158)
        with (ROOT / 'manufacturing/b0-component-inventory-DRAFT.csv').open() as source:
            inventory = list(csv.DictReader(source))
        self.assertEqual(self.current['all_on_board_symbols'], sum(row['on_board'] == '1' for row in inventory))
        self.assertEqual((self.current['tracks'], self.current['vias']), (0, 0))
        self.assertEqual(set(self.current['reviewed_relocations']), set(RELOCATIONS))


if __name__ == '__main__':
    unittest.main(verbosity=2)
