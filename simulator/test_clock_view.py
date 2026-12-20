"""Check the offline Board tab against isolated clock and HDI study inputs."""
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import build


class StudyInputs(unittest.TestCase):
    def setUp(self):
        self.repo = build.ROOT.parent
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        base = Path(directory.name)
        files = [
            'hardware/rev-b0/DRAFT-clock-route-NOT-FOR-FABRICATION.kicad_pcb',
            'hardware/rev-b0/DRAFT-placement-study-NOT-FOR-FABRICATION.kicad_pcb',
            'integrated/revb0/clock015/routing.json',
            'integrated/revb0/13-ai-n657-pinmap.csv',
            'validation/b0-clock-route.json',
        ]
        for name in files:
            path = base / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes((build.ROOT.parent / name).read_bytes().replace(b'\r\n', b'\n'))
        self.pcb,self.base,self.plan,self.pins,self.report = [base / n for n in files]
        root = patch.object(build, 'ROOT', base / 'simulator')
        root.start()
        self.addCleanup(root.stop)

    def change(self, path, a, b, digest=None):
        before = path.read_bytes()
        self.assertIn(a, before)
        path.write_bytes(before.replace(a, b, 1))
        if digest:
            data = json.loads(self.report.read_bytes())
            data[digest] = hashlib.sha256(path.read_bytes()).hexdigest()
            self.report.write_bytes(json.dumps(data).encode())


class ClockView(StudyInputs):
    def test_index(self):
        index = build.public_placement()
        self.assertEqual((len(index['tracks']),len(index['rows']),len(index['pads'])),(43,162,15))
        self.assertEqual(index['pads']['U304.2'],['DEC_SCLK',-1.685,1.73])
        self.assertEqual(index['pads']['R308.1'],['CAM_CLK_DISABLE',-1.6,-5.01])
        self.assertEqual(index['pads']['U1301.P13'],['CAM_PCLK',-4.25,1.0])

    def test_stale_base(self):
        self.base.write_bytes(self.base.read_bytes()+b' ')
        with self.assertRaisesRegex(ValueError,'Stale clock study base'):
            build.public_placement()

    def test_wrong_pin(self):
        self.change(self.pins,b'K3,PF5,',b'K3,PF6,')
        with self.assertRaisesRegex(ValueError,'pin assignment'):
            build.public_placement()

    def test_changed_track_even_with_updated_digest(self):
        self.change(self.pcb,b'(segment (start 112.95 ',b'(segment (start 112.96 ','board_sha256')
        with self.assertRaisesRegex(ValueError,'Track differs'):
            build.public_placement()

    def test_changed_pose_even_with_updated_digest(self):
        self.change(self.plan,b'"U304", 119.29',b'"U304", 119.31','plan_sha256')
        with self.assertRaisesRegex(ValueError,'pose changed'):
            build.public_placement()

    def test_pad_drift(self):
        self.change(self.pcb,b'(at -0.975 0.000)',b'(at -0.965 0.000)','board_sha256')
        with self.assertRaisesRegex(ValueError,'endpoint U304.2'):
            build.public_placement()

    def test_shared_no_connect(self):
        self.change(self.pcb,b'(net 164 "unconnected-(U1301-OTG2_ID-PadA2)"))',
                    b'(net 165 "unconnected-(U1301-OTG2_HSDM-PadA3)"))','board_sha256')
        with self.assertRaisesRegex(ValueError,'No-connect pad missing or shared'):
            build.public_placement()

    def test_no_connect_cannot_carry_copper(self):
        self.change(self.pcb,b'(net 95) (uuid',b'(net 164) (uuid','board_sha256')
        with self.assertRaisesRegex(ValueError,'Track on a no-connect pad'):
            build.public_placement()

    def test_aon_nc_missing_after_rehash(self):
        self.change(self.pcb,b'(net 255 "unconnected-(U1701-NC-Pad4)"))',b')','board_sha256')
        with self.assertRaisesRegex(ValueError,'No-connect pad missing or shared'):
            build.public_placement()

    def test_no_connect_count(self):
        self.change(self.report,b'"single_pin_no_connects": 97',b'"single_pin_no_connects": 96')
        with self.assertRaisesRegex(ValueError,'Net list changed'):
            build.public_placement()

    def test_release_claim(self):
        self.change(self.report,b'"release": false',b'"release": true')
        with self.assertRaisesRegex(ValueError,'release state'):
            build.public_placement()


class HDIView(StudyInputs):
    def setUp(self):
        super().setUp()
        self.parent = build.public_placement()
        stem = 'hardware/rev-b0/DRAFT-hdi-escape-NOT-FOR-FABRICATION.kicad_'
        files = [stem + ext for ext in ('pcb','pro','dru')] + [
            'integrated/revb0/hdi016/escape.json', 'integrated/revb0/hdi016/process.json',
            'validation/b0-hdi-escape.json',
        ]
        paths = [build.ROOT.parent / name for name in files]
        for name,path in zip(files,paths):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes((self.repo / name).read_bytes().replace(b'\r\n', b'\n'))
        self.hdi,self.project,self.rules,self.escape,self.profile,self.report = paths

    def test_two_studies(self):
        hdi = build.hdi_view(self.parent)
        self.assertEqual(len(self.parent['tracks']),43)
        self.assertEqual((len(hdi['tracks']),len(hdi['vias'])),(53,4))
        self.assertEqual(hdi['vias'][0],['CAM_PCLK',-4.75,0.5,0.3,0.1])
        self.assertEqual(hdi['vias'][-1],['CAM_CLK_DISABLE',-2.285,-5.01,0.3,0.1])
        self.assertEqual(hdi['lengths']['CAM_CLK_DISABLE'],16.938347)
        self.assertEqual(hdi['lengths']['CAM_PCLK'],9.013473)
        self.assertNotEqual(hdi['sha'],self.parent['sha'])

    def test_stale_sources(self):
        for path,key in zip([self.pcb,self.hdi,self.escape,self.profile,self.project,self.rules],
                            ['base','board','plan','profile','project','rules']):
            with self.subTest(key=key):
                original = path.read_bytes()
                path.write_bytes(original+b' ')
                with self.assertRaisesRegex(ValueError,'Stale HDI study '+key):
                    build.hdi_view(self.parent)
                path.write_bytes(original)

    def test_stack_thickness_even_after_rehash(self):
        self.change(self.hdi,b'(thickness 0.0784)',b'(thickness 0.086)', 'board_sha256')
        with self.assertRaisesRegex(ValueError,'board setup'):
            build.hdi_view(self.parent)

    def test_inherited_setup_even_after_rehash(self):
        self.change(self.hdi,b'(pad_to_mask_clearance 0)',b'(pad_to_mask_clearance 0.1)', 'board_sha256')
        with self.assertRaisesRegex(ValueError,'board setup'):
            build.hdi_view(self.parent)

    def test_plan_mismatch_even_after_rehash(self):
        self.change(self.escape,b'0.12, "F.Cu"',b'0.13, "F.Cu"','plan_sha256')
        with self.assertRaisesRegex(ValueError,'segments differ'):
            build.hdi_view(self.parent)

    def test_via_span_even_after_rehash(self):
        self.change(self.hdi,b'(layers "F.Cu" "In1.Cu")',b'(layers "F.Cu" "In2.Cu")','board_sha256')
        with self.assertRaisesRegex(ValueError,'via or landing'):
            build.hdi_view(self.parent)

    def test_disconnected_pin_even_if_plan_agrees(self):
        self.change(self.hdi,b'(segment (start 115.75 121.0)',b'(segment (start 115.76 121.0)','board_sha256')
        self.change(self.escape,b'115.75, 121.0',b'115.76, 121.0','plan_sha256')
        with self.assertRaisesRegex(ValueError,'Missing HDI path to U1301.P13'):
            build.hdi_view(self.parent)

    def test_study_status(self):
        self.change(self.report,b'"reference_plane_verified": false',b'"reference_plane_verified": true')
        with self.assertRaisesRegex(ValueError,'study status'):
            build.hdi_view(self.parent)


if __name__ == '__main__':
    unittest.main()
