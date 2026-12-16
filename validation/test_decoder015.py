"""Issue 15. Check native pin names and power paths without waiving ERC."""
import re
import shutil
import sys
import subprocess
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from test_ai_input_composition import I, O, R, graph, parse, children, one
from n657_bga_data import BALLS, NETS
sys.path.insert(0, str(I/'revb0/retention037'))
from decoder_budget015 import pulse_hold_us, write_budget_us


# Independent coordinate transcription of ST DS14791 rev 11, Fig 7, page 81.
# A dot represents a missing ball. The package has no row I or O.
BALL_MATRIX = """
A PDR_ON OTG2_ID OTG2_HSDM NC OTG1_HSDM OTG1_TXRTUNE PH0 PC8 PC10 PC12 PE13 PE7 PE9 PE0 VSS
B PC15 BOOT0 OTG2_HSDP OTG1_ID OTG1_HSDP VDD33USB PH1 PC9 PC11 PH2 PE12 PD1 PE10 PE1 PE2
C PC14 NRST NC . . . . . . . . . PD8 PB0 PE3
D VBAT PWR_ON . VDDA18USB OTG2_TXRTUNE UCPD1_CC1 UCPD1_CC2 VDDIO4 VSS PE14 PE15 PE8 . PN1 PB6
E V08CAP PC13 . VDDA18AON . . . . . . . PB7 . PN4 PN8
F VDDA18PMU VSSAPMU VFBSMPS VSSAON . . . . . . . VDD . PN7 PN5
G VSSSMPS VSSSMPS VSSSMPS . . . . . . . . VDD . PN9 PN6
H VLXSMPS VLXSMPS VLXSMPS . . . . . . . . VDD . PN10 PN2
J VDDSMPS VDDSMPS VDDSMPS . . . . . . . . VSS . PN11 PN0
K PF4 PF10 PF5 VDDA18PLL . . . . . . . VDDIO3 . PN12 PN3
L PF2 PF14 . PF3 . . . . . . . VDDIO3 . PB4 PA15
M PF15 PF7 . VSS VDDCORE VDDCORE VDDCORE VDDCORE VDDCORE VSS PA8 VSS . PG2 PB5
N PF8 PF11 PF13 . . . . . . . . . PB12 PB11 PB10
P PF12 VREF+ VSSA CSI_D1N CSI_CKN CSI_D0N CSI_REXT VDDCSI PG14 PA12 PA9 PA2 PA6 PA1 PG10
R VSS VREF- VDDA18ADC CSI_D1P CSI_CKP CSI_D0P VDDA18CSI PA14 PA13 PA11 PA10 PA5 PG13 PA0 VSS
"""
CONTROLS = {
    'DEC_SCL': ('N15', 'U303.21', 'R312'),
    'DEC_SDA': ('N14', 'U303.22', 'R313'),
    'DEC_RESET_N': ('N13', 'U303.8', 'R310'),
    'DEC_PDN': ('A14', 'U303.28', 'R311'),
    'AI_TAP_DISABLE': ('L4', 'U302.6', 'R307'),
    'CAM_CLK_DISABLE': ('K3', 'U304.1', 'R308'),
}


class Decoder(unittest.TestCase):
    def test_all_package_coordinates(self):
        expected = {}
        for line in BALL_MATRIX.strip().splitlines():
            row, *pins = line.split()
            self.assertEqual(15, len(pins))
            for col, pin in enumerate(pins, start=1):
                if pin != '.':
                    expected[f'{row}{col}'] = pin
        self.assertEqual(142, len(expected))
        # Figure 7 abbreviates oscillator and debug aliases.
        names = {b: re.sub(r'(-OSC.*|\(.*)$', '', pin) for b, pin in BALLS.items()}
        self.assertEqual(expected, names)
        self.assertEqual(NETS, graph(O/'sheets/13-ai-n657-bga.kicad_sch')['U1301'])

    def test_contact_grid(self):
        sheet = parse((O/'sheets/13-ai-n657-bga.kicad_sch').read_text())
        endpoints = [xy[1:3] for wire in children(sheet, 'wire')
                     for xy in children(one(wire, 'pts'), 'xy')]
        for kind in ('global_label', 'no_connect'):
            endpoints.extend(one(sym, 'at')[1:3] for sym in children(sheet, kind))
        self.assertTrue(endpoints)
        for point in endpoints:
            for axis in point:
                self.assertAlmostEqual(float(axis)/1.27, round(float(axis)/1.27))

    def test_camera_bias_only(self):
        original = graph(I/'05-camera-tap.kicad_sch')
        self.assertEqual({'1':'DEC_RESET_N', '2':'GND'}, original['R310'])
        original['R310']['2'] = '3V3_AI_AUX'
        self.assertEqual(original, graph(O/'sheets/05-camera-tap.kicad_sch'))

    def test_driver(self):
        with tempfile.TemporaryDirectory() as tmp:
            exe = str(Path(tmp)/'decoder')
            subprocess.run(['cc', '-std=c11', '-Wall', '-Wextra', '-Werror', '-pedantic',
                            '-fsanitize=undefined', '-fno-sanitize-recover=all',
                            'firmware/tvp5150_start.c', 'firmware/test_tvp5150_start.c',
                            '-o', exe], check=True, cwd=R)
            subprocess.run([exe], check=True)

    def test_brownout_prohibits_emergency_i2c(self):
        self.assertAlmostEqual(936.7, write_budget_us(400000, wait_us=0))
        self.assertAlmostEqual(2216.7, write_budget_us(400000))
        self.assertAlmostEqual(855.11, pulse_hold_us(), places=2)
        self.assertLess(pulse_hold_us(pulse_w=.5, pulse_us=100), pulse_hold_us())
        self.assertEqual(0, pulse_hold_us(pulse_w=100, pulse_us=10))
        for hz in (0, -1, 400001, float('nan')):
            with self.assertRaises(ValueError):
                write_budget_us(hz)

    # Offline host CI does not install KiCad. Native verification is required
    # separately and the release gate remains closed if it is unavailable.
    @unittest.skipUnless(shutil.which('kicad-cli'), 'native KiCad CLI required')
    def test_native_netlist(self):
        with tempfile.TemporaryDirectory() as tmp:
            xml = Path(tmp)/'actual.xml'
            subprocess.run(['kicad-cli','sch','export','netlist','--format','kicadxml',
                            '-o',str(xml),str(O/'the1darkj-whoop-aio.kicad_sch')], check=True)
            doc = ET.parse(xml)
        nets, pins, types = {}, {}, {}
        for net in doc.findall('.//net'):
            name = net.get('name')
            nets[name] = set()
            for n in net.findall('node'):
                pin = n.get('ref')+'.'+n.get('pin')
                self.assertNotIn(pin, pins)
                nets[name].add(pin)
                pins[pin] = name
                types[pin] = n.get('pintype')

        def joins(net, *nodes):
            for pin in nodes:
                self.assertEqual(net, pins[pin], pin)

        for name, (ball, endpoint, r) in CONTROLS.items():
            self.assertEqual(nets[name], {'U1301.'+ball, endpoint, r+'.1'})
            joins('3V3_AI_MAIN' if r == 'R308' else '3V3_AI_AUX', r+'.2')
        joins('GND','R1301.2','R309.2','R314.2','U302.1','U302.5')
        joins('AI_BOOT0', 'R1301.1', 'U1301.B2')
        joins('CAM_PCLK','R309.1','U1301.P13','U304.4')
        joins('DEC_SCLK','U304.2','U303.9')
        joins('CAM_D7','U303.11','R314.1','U1301.E12')
        joins('3V3_AI_MAIN','U304.5','U1301.F12','U2301.1')
        joins('3V3_AI_AUX','U2301.6','U302.9','U303.10','U321.8')
        self.assertEqual(nets['PILOT_BUFFER_OUT'], {'U301.8','R302.1'})
        self.assertEqual(nets['AI_BUFFER_OUT'], {'U301.7','R304.1'})
        self.assertEqual(nets['AI_BUFFER_SOURCE'], {'R304.2','U302.11'})
        # All fourteen current supply findings, traced to physical source pins.
        joins('VBAT','U610.10','R2601.1')
        joins('+3V3_FC','U610.6','FB630.1','FB1101.1')
        joins('3V3_VIDEO','FB630.2','U301.4')
        joins('+3V3_GPS','FB1101.2','U1101.B1','U1101.J4')
        for i in range(1,5):
            joins('VBAT', f'R7{i}60.1')
            joins(f'E{i}_VDD',f'R7{i}60.2',f'U70{i}.4')
        joins('AI_PRIMARY_VIN','U2001.6','U320.7','U1501.6','U2001.3')
        joins('AI_1V8_SW','U320.6','L320.1')
        joins('1V8_AI_AUX','L320.2','U303.20','R316.1','R317.1','FB1301.1','FB1302.1')
        joins('1V8_DEC_PLL','R316.2','U303.4')
        joins('1V8_DEC_ANA','R317.2','U303.32')
        joins('AI_1V8_PMU_FILTERED','FB1301.2','U1301.F1')
        joins('AI_1V8_ANALOG','FB1302.2','U1301.K4')
        joins('/15-AI-SMPS-SUPPLY/AI_1V8_BUCK_SW','U1501.5','L1501.1')
        joins('AI_1V8_SMPS_INPUT','L1501.2','U1301.J1','U1301.J2','U1301.J3','U1501.3')
        joins('AI_SMPS_SW','U1301.H1','U1301.H2','U1301.H3','L1301.1')
        joins('AI_CORE','L1301.2','U1301.F3',*(f'U1301.M{n}' for n in range(5,10)))
        joins('/25-AI-CONTROL-RESERVOIR/CTRL_LIMIT_MID','R2601.2','R2602.1')
        joins('/25-AI-CONTROL-RESERVOIR/CTRL_DIODE_IN','R2602.2','U2601.1')
        joins('AI_CONTROL_VIN','U2601.3','U2601.6')
        for ref in ('U2001','U2601'):
            joins('GND', ref+'.2', ref+'.5')
            self.assertEqual(types[ref+'.5'], 'open_collector')


if __name__ == '__main__':
    unittest.main()
