"""Rev B0 pilot boost topology and manufacturing population guards."""
import csv
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'integrated'))
from revb0 import pilot015 as pilot
from power_review003 import after_power003_pads, _migrate_sheet

BASE = '89fda76c41a96b7b2acd956c9f39bcdcfb1c56fb'


def validate(xml):
    def check(ok, message):
        if not ok:
            raise ValueError(message)
    for ref in (*pilot.DNP, 'R622', 'U620', 'R105'):
        c, = xml.findall("./components/comp[@ref='" + ref + "']")
        for field in ('dnp', 'exclude_from_bom'):
            check(len(c.findall("property[@name='" + field + "']")) == int(ref in pilot.DNP),
                  ref + ' population mismatch')
    for ref, value in [('R622', '100k EN pullup; VIDEO ON default'), ('R105', '100k'),
                       ('U620', 'TPS61023DRLR')]:
        check(xml.findtext("./components/comp[@ref='" + ref + "']/value") == value, ref + ' changed')
    pins = {}
    names = set()
    for net in xml.findall('./nets/net'):
        name = net.attrib['name']
        check(name not in names, 'duplicate net')
        names.add(name)
        for node in net.findall('node'):
            where = node.attrib['ref'] + '.' + node.attrib['pin']
            check(where not in pins, 'duplicate endpoint')
            pins[where] = name
    for name, group in [(pilot.PARKED, {'U101.45', 'R105.1', 'R623.1'}),
                        (pilot.VIDEO, {'R622.2', 'U620.2', 'Q620.3'}),
                        ('VIDEO_GATE', {'R623.2', 'R624.1', 'Q620.1'})]:
        check({p for p in pins if pins[p] == name} == group, name + ' topology changed')
    for p in ('R105.2', 'Q620.2', 'R624.2', 'R622.1'):
        check(pins.get(p) == ('VBAT' if p == 'R622.1' else 'GND'), p + ' return changed')


class Pilot(unittest.TestCase):
    def test_migration(self):
        for name in (pilot.POWER, pilot.FC):
            path = 'hardware/rev-b0/sheets/' + name
            original = subprocess.check_output(['git', 'show', BASE + ':' + path], cwd=ROOT)
            # The historical pilot, flight-land and grid patches each apply
            # only to the sheets recorded by their exact migration fixture.
            expected = original
            for change in ('015pilot', '016flight', '003grid', '015sources', '003gyro', '063gyro'):
                expected = _migrate_sheet(name, expected, change)
            expected = _migrate_sheet(name, expected, '016lands')
            self.assertEqual(expected, (ROOT / path).read_text().encode())
        with self.assertRaises(AssertionError):
            after_power003_pads({'U101': {'45': 'OTHER'}})

    def test_preserve_inventory(self):
        path = 'manufacturing/b0-component-inventory-DRAFT.csv'
        original = subprocess.check_output(['git', 'show', BASE + ':' + path], cwd=ROOT)
        old = ('05-camera-tap.kicad_sch,U304,SN74LVC1G125DCKR,Package_TO_SOT_SMD:SOT-353_SC-70-5,'
               '1,1,4,0,MISSING_BUNDLED_GEOMETRY,,,NO')
        new = ('05-camera-tap.kicad_sch,U304,74AUP1G125GW,The1DarkJ_B0_Clock015:'
               'Nexperia_SOT353-1_74AUP1G125GW_DRAFT,1,1,4,0,DRAFT_LAND_PATTERN,'
               'integrated/revb0/clock015/The1DarkJ_B0_Clock015.pretty/'
               'Nexperia_SOT353-1_74AUP1G125GW_DRAFT.kicad_mod,"74AUP1G125GW,125",NO')
        self.assertEqual(original.decode().splitlines().count(old), 1)
        expected = original.decode().replace(old, new)
        old_tap = '05-camera-tap.kicad_sch,U302,TMUX1072RUTR,,1,1,4,0,MISSING_FOOTPRINT,,,NO'
        new_tap = ('05-camera-tap.kicad_sch,U302,TMUX1072RUTR,The1DarkJ_B0_Tap016:'
                   'TI_RUT0012A_TMUX1072_DRAFT,1,1,4,0,DRAFT_LAND_PATTERN,'
                   'integrated/revb0/tap016/The1DarkJ_B0_Tap016.pretty/'
                   'TI_RUT0012A_TMUX1072_DRAFT.kicad_mod,TMUX1072RUTR,NO')
        self.assertEqual(expected.splitlines().count(old_tap), 1)
        expected = expected.replace(old_tap, new_tap)
        for ref, old_land, old_path, new_land, mpn in (
            ('U101', 'AIO_FC:AT32F435CGU7_QFN48_6x6_P0.4_EP3.17',
             'integrated/../rev-a5-source/flight/subsection/AIO_FC.pretty/AT32F435CGU7_QFN48_6x6_P0.4_EP3.17',
             'Artery_AT32F435CxU7_QFN48_DRAFT', 'AT32F435CGU7'),
            ('U102', 'Package_LGA:LGA-14_3x2.5mm_P0.5mm_LayoutBorder3x4y',
             'integrated/../rev-a5-source/flight/subsection/vendor/Package_LGA.pretty/LGA-14_3x2.5mm_P0.5mm_LayoutBorder3x4y',
             'TDK_ICM42688P_LGA14_DRAFT', 'ICM-42688-P'),
        ):
            prefix = f'03-flight-imu.kicad_sch,{ref},{mpn},'
            old_row = f'{prefix}{old_land},1,1,4,0,BUNDLED_GEOMETRY_UNAPPROVED,{old_path}.kicad_mod,,NO'
            new_row = (f'{prefix}The1DarkJ_B0_Flight016:{new_land},1,1,4,0,DRAFT_LAND_PATTERN,'
                       f'integrated/revb0/flightland016/The1DarkJ_B0_Flight016.pretty/{new_land}.kicad_mod,{mpn},NO')
            self.assertEqual(expected.splitlines().count(old_row), 1)
            expected = expected.replace(old_row, new_row)
        expected = _migrate_sheet(Path(path).name, expected.encode(), '015sources').decode()
        aon_row = ('17-ai-aon-supply.kicad_sch,U1701,{part},the1darkj-B0-AON:{land},'
                   '1,1,4,0,DRAFT_LAND_PATTERN,integrated/revb0/aon013/the1darkj-B0-AON.pretty/'
                   '{land}.kicad_mod,{part},NO')
        old_aon = aon_row.format(part='LD39020ADTPU18R', land='ST_DFN4_1x1_LD39020_DRAFT')
        self.assertEqual(expected.splitlines().count(old_aon), 1)
        expected = expected.replace(old_aon, aon_row.format(part='LP5907MFX-1.8/NOPB', land='TI_DBV0005A_LP5907_DRAFT'))
        expected = _migrate_sheet(Path(path).name, expected.encode(), '016flash').decode()
        expected = _migrate_sheet(Path(path).name, expected.encode(), '003gyro').decode()
        expected = _migrate_sheet(Path(path).name, expected.encode(), '016esc').decode()
        expected = _migrate_sheet(Path(path).name, expected.encode(), '063gyro').decode()
        expected = _migrate_sheet(Path(path).name, expected.encode(), '016lands').decode()
        expected = _migrate_sheet(Path(path).name, expected.encode(), '067gnss').decode()
        self.assertEqual(expected.splitlines(), (ROOT / path).read_text().splitlines())
        with (ROOT / path).open(newline='') as f:
            items = {row['reference']: row for row in csv.DictReader(f)}
        for ref in (*pilot.DNP, 'U620', 'R622', 'R105'):
            self.assertEqual(int(items[ref]['dnp']), int(ref in pilot.DNP))
            self.assertEqual(int(items[ref]['fitted_per_board']), int(ref not in pilot.DNP))

    def test_anchors_and_population(self):
        fc = (ROOT / 'integrated' / pilot.FC).read_text()
        for uid in pilot.IDS:
            with self.assertRaisesRegex(ValueError, 'anchors'):
                pilot.apply(fc.replace(uid, 'changed'), pilot.FC)
        power = (ROOT / 'integrated' / pilot.POWER).read_text()
        for ref in pilot.DNP:
            pos = power.rindex('(dnp yes)', 0, power.index('(property "Reference" "' + ref + '"'))
            changed = power[:pos] + power[pos:].replace('(dnp yes)', '(dnp no)', 1)
            with self.assertRaisesRegex(ValueError, ref + ' dnp'):
                pilot.apply(changed, pilot.POWER)

    @unittest.skipUnless(shutil.which('kicad-cli'), 'native XML needs KiCad')
    def test_export_and_mutations(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / 'pilot.xml'
            subprocess.run(['kicad-cli', 'sch', 'export', 'netlist', '--format', 'kicadxml',
                            '-o', out, ROOT / 'hardware/rev-b0/the1darkj-whoop-aio.kicad_sch'], check=True)
            data = out.read_bytes()
        validate(ET.fromstring(data))
        for r in pilot.DNP:
            bad = ET.fromstring(data)
            c = bad.find("./components/comp[@ref='" + r + "']")
            c.remove(c.find("property[@name='dnp']"))
            with self.assertRaisesRegex(ValueError, 'population'):
                validate(bad)
        for ref, pin in [('R105', '1'), ('U101', '45'), ('R623', '1')]:
            bad = ET.fromstring(data)
            net = bad.find("./nets/net[@name='FC_VIDEO_DISABLE']")
            n = net.find("node[@ref='" + ref + "'][@pin='" + pin + "']")
            net.remove(n)
            bad.find("./nets/net[@name='VIDEO_EN']").append(n)
            with self.assertRaisesRegex(ValueError, 'topology'):
                validate(bad)


if __name__ == '__main__':
    unittest.main()
