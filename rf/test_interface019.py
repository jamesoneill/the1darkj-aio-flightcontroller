"""Negative controls against the actual B0 native netlist and flight allocation."""
import csv
import sys
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

from interface019 import PINMAP, check_boot, check_map, inspect
from verify_integrated import native_model


class Interface(unittest.TestCase):
    def setUp(self):
        self.model = native_model(XML)
        self.root = ET.parse(XML).getroot()
        with PINMAP.open(encoding='utf-8-sig', newline='') as stream:
            self.rows = list(csv.DictReader(stream))

    def test_baseline(self):
        self.assertFalse(inspect(XML)['hardware_qualified'])

    def test_gnss_reserved_terminals(self):
        for pin in ('D2', 'E2', 'F9', 'G7'):
            for wrong in (None, 'GND', '+3V3_GPS'):
                with self.subTest(pin=pin, wrong=wrong):
                    model = native_model(XML)
                    model['nets']['U1101', pin] = wrong
                    with self.assertRaisesRegex(ValueError, 'missing or extra endpoints'):
                        check_boot(model, self.root)
        for name in ('GPS_F9_LINK', 'GPS_G7_LINK', 'GPS_RESERVED_D2_E2'):
            model = native_model(XML)
            model['nets']['EXTRA', '1'] = '/11-GNSS/' + name
            with self.assertRaisesRegex(ValueError, 'missing or extra endpoints'):
                check_boot(model, self.root)

    def test_gnss_ground_links(self):
        for ref in ('R1103', 'R1104'):
            with self.subTest(ref=ref):
                model = native_model(XML)
                model['nets'][ref, '2'] = None
                with self.assertRaisesRegex(ValueError, ref + '.2 wrong'):
                    check_boot(model, self.root)
                model = native_model(XML)
                model['values'][ref] = '100k'
                with self.assertRaisesRegex(ValueError, 'Component value drift'):
                    check_boot(model, self.root)
                for flag in ('dnp', 'exclude_from_board', 'exclude_from_bom'):
                    root = ET.parse(XML).getroot()
                    ET.SubElement(root.find(f"components/comp[@ref='{ref}']"), 'property', name=flag)
                    with self.assertRaisesRegex(ValueError, 'Unfitted ' + ref):
                        check_boot(self.model, root)

    def test_gnss_identity_and_lands(self):
        for ref in ('U1101', 'R1103', 'R1104'):
            tags = ['footprint', "fields/field[@name='MPN']"]
            if ref == 'U1101':
                tags.append("fields/field[@name='Candidate type']")
            for tag in tags:
                with self.subTest(ref=ref, tag=tag):
                    root = ET.parse(XML).getroot()
                    root.find(f"components/comp[@ref='{ref}']/" + tag).text = 'unexpected'
                    with self.assertRaisesRegex(ValueError, 'wrong land|wrong part|Unexpected GNSS'):
                        check_boot(self.model, root)

    def test_wrong_mux(self):
        row = next(row for row in self.rows if row['Net'] == 'FC_GPS_RX')
        row['GPIO MUX'] = '7'
        with self.assertRaisesRegex(ValueError, 'UART allocation conflict FC_GPS_RX'):
            check_map(self.rows)

    def test_conflicting_function(self):
        self.rows.append({'Package pin': '20', 'Pin name': 'PB2', 'Net': 'OTHER',
                          'Allocated function': 'USART1_RX', 'GPIO MUX': '7'})
        with self.assertRaisesRegex(ValueError, 'UART allocation conflict FC_ELRS_RX'):
            check_map(self.rows)

    def test_wrong_strap(self):
        self.model['values']['R1008'] = '100k'
        with self.assertRaisesRegex(ValueError, 'Component value drift R1008'):
            check_boot(self.model, self.root)

    def test_unpopulated_enable(self):
        part = self.root.find("components/comp[@ref='R1002']")
        ET.SubElement(part, 'property', name='dnp')
        with self.assertRaisesRegex(ValueError, 'Unfitted R1002'):
            check_boot(self.model, self.root)

    def test_shared_lines(self):
        for name in ('GPS_RESET_N', 'FC_GPS_TX', 'ELRS_NET_C10_PAD1'):
            with self.subTest(name=name):
                self.model['nets'][('U9999', '1')] = name
                with self.assertRaisesRegex(ValueError, name + ' missing or extra'):
                    check_boot(self.model, self.root)

    def test_missing_safe_boot(self):
        del self.model['nets'][('U1101', 'C7')]
        with self.assertRaisesRegex(ValueError, 'U1101.C7 wrong boot'):
            check_boot(self.model, self.root)


if __name__ == '__main__':
    XML = Path(sys.argv.pop(1))
    unittest.main()
