"""Issue 15. Reject changed signal, layout or release scope at the source."""
import copy
import hashlib
import json
from pathlib import Path
import runpy
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'integrated'))
from revb0.clock015 import buffer
from sexpr_audit import parse, children, one
route = runpy.run_path(str(ROOT/'hardware/route_rev_b0_clock.py'))
FOLDER = ROOT / 'hardware/rev-b0'


def digest(path):
    return hashlib.sha256(path.read_bytes().replace(b'\r\n', b'\n')).hexdigest()


class ClockStudy(unittest.TestCase):
    def test_generator_rejects_unsafe_edits(self):
        plan = json.loads(route['PLAN'].read_text())
        validate = route['check_paths']
        validate(plan)
        for change in (
            lambda p: p['segments'].pop(),
            lambda p: p['segments'].append(p['segments'][0]),
            lambda p: p['segments'].__setitem__(0, p['segments'][1]),
            lambda p: p['segments'][1].__setitem__(1, 112.91),
            lambda p: p['segments'][0].__setitem__(0, 'AI_NRST'),
            lambda p: p['segments'][0].__setitem__(5, 0.19),
            lambda p: p['segments'][0].__setitem__(6, 'B.Cu'),
            lambda p: p['vias'].append(['GND',116.75,121.5,0.5,0.3]),
            lambda p: p.update(zones=[]),
        ):
            trial = copy.deepcopy(plan)
            change(trial)
            with self.assertRaises(ValueError):
                validate(trial)

    def test_draft_ancestry_and_copper(self):
        info = json.loads(route['REPORT'].read_text())
        self.assertFalse(info['release'])
        self.assertEqual((162,533,162,43,0), tuple(info[key] for key in (
            'placed_electrical_footprints','all_on_board_symbols','named_nets','tracks','vias')))
        self.assertEqual(info['base_sha256'],digest(FOLDER/'DRAFT-placement-study-NOT-FOR-FABRICATION.kicad_pcb'))
        self.assertEqual(info['plan_sha256'],digest(route['PLAN']))
        self.assertEqual(info['board_sha256'],digest(route['PCB']))
        board = parse(route['PCB'].read_text())
        self.assertEqual(len(children(board,'footprint')),166)
        self.assertEqual(len(children(board,'segment')),43)
        for tag in ['via','arc','zone']:
            self.assertFalse(children(board,tag))
        nets = {n[1]:n[2] for n in children(board,'net')}
        self.assertEqual(len(nets),260)
        tracks = [one(seg,'net')[1] for seg in children(board,'segment')]
        self.assertEqual({nets[i] for i in tracks},route['ALLOWED'])
        self.assertEqual(len({one(seg,'uuid')[1] for seg in children(board,'segment')}),43)
        self.assertEqual(sum(n.startswith('unconnected-') for n in nets.values()),97)

    def test_bound_part_and_fields(self):
        tree = parse(route['PCB'].read_text())
        def fields(n):
            return {p[1]:p[2] for p in children(n,'property')}
        fp, = [x for x in children(tree,'footprint') if fields(x).get('Reference')=='U304']
        self.assertEqual(fp[1],buffer.LAND)
        self.assertEqual(fields(fp)['MPN'],'74AUP1G125GW,125')
        self.assertEqual(fields(fp)['Manufacturer'],'Nexperia')
        self.assertEqual({p[1]:one(p,'net')[2] for p in children(fp,'pad')},route['PADS']['U304'])
        for ref in route['FAB_REFS']:
            item, = [x for x in children(tree,'footprint') if fields(x).get('Reference')==ref]
            label, = [v for v in children(item,'property') if v[1]=='Reference']
            self.assertEqual(one(label,'layer')[1],'F.Fab')
        raw = (FOLDER/'sheets'/buffer.SHEET).read_text()
        with self.assertRaises(ValueError):
            buffer.apply(raw, buffer.SHEET)
        self.assertEqual(raw,buffer.apply(raw,'other.kicad_sch'))


if __name__ == '__main__':
    unittest.main()
