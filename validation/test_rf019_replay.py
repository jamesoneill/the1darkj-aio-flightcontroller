"""Receiver configuration tests. No radio, network or external source checkout."""
from copy import deepcopy
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'rf'))
from target019 import validate_export, verify_radio
from build019 import check_tail, offline_options, metadata
from verify_integrated import native_model


class Replay(unittest.TestCase):
    def setUp(self):
        self.options = {'wifi-on-interval': 60, 'lock-on-first-connection': True,
                        'domain': 0, 'flash-discriminator': 1}

    def test_disposable_fixture(self):
        a = offline_options(self.options)
        self.assertEqual(a, offline_options({**self.options, 'flash-discriminator': 0xffffffff}))
        self.assertEqual(self.options['flash-discriminator'], 1)
        self.assertTrue(1 <= a['flash-discriminator'] <= 0xffffffff)

    def test_defaults_and_types(self):
        for field, values in [('domain', [1, False, 0.0]), ('wifi-on-interval', [0, True, 60.0]),
                              ('lock-on-first-connection', [1, False]),
                              ('flash-discriminator', [True, '1', 0, -1, 1 << 32]),
                              ('extra', ['unknown'])]:
            for changed in values:
                with self.subTest(field=field, value=changed), self.assertRaises(ValueError):
                    offline_options({**self.options, field: changed})
        for key in self.options:
            with self.assertRaises(ValueError):
                offline_options({k: v for k, v in self.options.items() if k != key})

    def test_reject_invalid_application(self):
        for data in (b'', bytes(7000), bytes.fromhex('e902') + bytes(4094) + bytes.fromhex('e901') + bytes(8)):
            with self.assertRaises(ValueError):
                metadata(data)

    def test_trailer(self):
        fixture = {'prior_target_name': 'a' * 18}
        trailer = bytes.fromhex('beefcafe') + b'A' * 18 + bytes(1)
        image = bytes(2704) + trailer
        self.assertEqual(check_tail(image, 0, fixture), 23)
        for bad in (image[:-1], image + bytes(1), bytes(2727)):
            with self.assertRaises(ValueError):
                check_tail(bad, 0, fixture)

    @unittest.skipUnless(shutil.which('kicad-cli'), 'requires native KiCad XML')
    def test_native_rejections(self):
        with tempfile.TemporaryDirectory() as tmp:
            xml = Path(tmp) / 'native.xml'
            subprocess.run(['kicad-cli', 'sch', 'export', 'netlist', '--format', 'kicadxml',
                            '-o', xml, ROOT / 'hardware/rev-b0/the1darkj-whoop-aio.kicad_sch'], check=True)
            original = ET.parse(xml).getroot()
            validate_export(original)
            verify_radio(native_model(xml))
            for case in ['tool', 'dnp', 'duplicate', 'name', 'nc', 'extra', 'branch']:
                bad = deepcopy(original)
                receiver = bad.find("components/comp[@ref='U1003']")
                if case == 'tool':
                    bad.find('design/tool').text = 'other'
                if case == 'dnp':
                    ET.SubElement(receiver, 'property', name='dnp')
                if case == 'duplicate':
                    bad.find('components').append(deepcopy(receiver))
                if case == 'name':
                    bad.find('nets/net').attrib.pop('name')
                if case == 'nc':
                    bad.find("nets/net/node[@ref='U1006'][@pin='3']").set('pintype', 'passive')
                if case in ('extra', 'branch'):
                    antenna = bad.find("nets/net[@name='ELRS_ANT1']")
                    ET.SubElement(antenna, 'node', ref='U999' if case == 'extra' else 'U101',
                                  pin='999', pintype='passive')
                ET.ElementTree(bad).write(xml)
                with self.subTest(case=case), self.assertRaises(ValueError):
                    validate_export(bad)
                    verify_radio(native_model(xml))


if __name__ == '__main__':
    unittest.main()
