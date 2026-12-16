"""Native XML mutations, not synthetic hardware results. Pass a fresh export."""
import copy
from pathlib import Path
import sys
import unittest
import xml.etree.ElementTree as ET

from boundary import AUX, FC, MAIN, exposure, inventory, screens, trace


class Boundary(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = inventory()
        cls.native = ET.parse(XML)
        cls.report = trace(cls.native, cls.rows)

    def setUp(self):
        self.doc = copy.deepcopy(self.native)

    def move(self, endpoint, target):
        ref, pin = endpoint.split('.')
        for net in self.doc.findall('./nets/net'):
            node = net.find(f"node[@ref='{ref}'][@pin='{pin}']")
            if node is not None:
                net.remove(node)
                self.doc.find(f"./nets/net[@name='{target}']").append(node)
                return
        self.fail(endpoint)

    def test_native_partition(self):
        crossing = self.report['crossings']
        self.assertEqual(len(crossing), 10)
        self.assertEqual(len(crossing['VBAT']['ai']), 15)
        self.assertEqual(crossing['AI_BUFFER_SOURCE'], {'pilot': ['R304.2'], 'ai': ['U302.11']})
        self.assertEqual(crossing['FC_AI_TX']['bridge'], ['U1401.5'])
        self.assertNotIn('AI_EN', crossing)

    def test_reject_fault_paths(self):
        for pin, dest in [
            ('U101.45', 'VIDEO_EN'), ('U1003.26', 'FC_AI_RX'),
            ('R1402.2', '3V3_AI_MAIN'), ('R1401.2', '+3V3_FC'),
            ('U1401.7', '+3V3_FC'), ('R104.2', 'AI_MAIN_EN'),
            ('R303.2', '3V3_AI_AUX'), ('R310.2', 'GND'), ('R308.2', '3V3_AI_AUX'),
            ('U670.10', 'AI_PRIMARY_VIN'), ('U1301.P13', 'DEC_SCLK'),
            ('R324.2', '3V3_AI_MAIN'), ('U101.40', 'AI_UART_ISO_EN'),
        ]:
            with self.subTest(pin=pin, dest=dest):
                self.doc = copy.deepcopy(self.native)
                self.move(pin, dest)
                with self.assertRaises(ValueError):
                    trace(self.doc, self.rows)

    def test_unexpected_crossing_outside_named_signals(self):
        self.move('C1301.1', 'FC_FB')
        with self.assertRaisesRegex(ValueError, 'crossing'):
            trace(self.doc, self.rows)

    def test_extra_ai_battery_connection(self):
        self.move('C1301.1', 'VBAT')
        with self.assertRaisesRegex(ValueError, 'battery tap'):
            trace(self.doc, self.rows)

    def test_same_pin_driver_change(self):
        for name in self.report['undriven_controls']:
            for pin in self.report['signal_groups'][name]:
                with self.subTest(net=name, endpoint=pin):
                    ref, number = pin.split('.')
                    node = self.doc.find(f"./nets/net/node[@ref='{ref}'][@pin='{number}']")
                    original = node.get('pintype')
                    node.set('pintype', 'output')
                    with self.assertRaisesRegex(ValueError, 'unexpected driver'):
                        trace(self.doc, self.rows)
                    node.set('pintype', original)
        self.doc.find("./nets/net/node[@ref='U2403'][@pin='4']").set('pintype', 'input')
        with self.assertRaisesRegex(ValueError, 'control role'):
            trace(self.doc, self.rows)

    def test_translator_role_and_termination(self):
        node = self.doc.find("./nets/net/node[@ref='U1401'][@pin='5']")
        node.set('pintype', 'output')
        with self.assertRaisesRegex(ValueError, 'translator'):
            trace(self.doc, self.rows)
        self.doc = copy.deepcopy(self.native)
        self.doc.find("./components/comp[@ref='R303']/value").text = '0R'
        with self.assertRaisesRegex(ValueError, 'R303'):
            trace(self.doc, self.rows)

    def test_population_drift(self):
        rows = copy.deepcopy(self.rows)
        next(row for row in rows if row['reference'] == 'R906')['fitted_per_board'] = '1'
        with self.assertRaisesRegex(ValueError, 'population'):
            trace(self.doc, rows)
        with self.assertRaisesRegex(ValueError, 'duplicate inventory'):
            trace(self.doc, self.rows + self.rows[:1])
        ET.SubElement(self.doc.find("./components/comp[@ref='R1401']"), 'property', name='dnp')
        with self.assertRaisesRegex(ValueError, 'XML fit'):
            trace(self.doc, self.rows)

    def test_models_stay_on_hold(self):
        r = screens()
        self.assertEqual(len({tuple(c['energised']) for c in r['binary_supply_screens']}), 16)
        self.assertIn('U302.11', str(exposure({FC})['review']))
        self.assertIn('PF5', str(exposure({FC, MAIN})['review']))
        self.assertIn('five AUX', str(exposure({AUX})['review']))
        self.assertEqual(r['both_bus_lines_held_low_mA'], 3)
        high_z, terminated = r['ideal_pilot_load_cases']
        self.assertAlmostEqual(high_z['pilot_to_buffer_ratio'], .5)
        self.assertAlmostEqual(terminated['pilot_to_buffer_ratio'], 1 / 3)
        self.assertEqual(terminated['U301_8_load_ohm'], 112.5)
        self.assertIs(r['isolation_verified'], False)
        self.assertIs(r['release'], False)


if __name__ == '__main__':
    XML = Path(sys.argv.pop(1))
    unittest.main()
