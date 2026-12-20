"""Mutation tests for the issue 16 component trace. No ordering or fabrication."""
import sys
import unittest
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from manufacturing.qualification016 import audit as a
from hardware.audit_esc_layout import children, one, parse


class Parts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inv = a.indexed((r["reference"], r) for r in a.records(a.BOM))
        cls.tables = a.table_index([a.ROOT / p for p in (a.HERE / "tables.txt").read_text().splitlines()])

    def test_statuses_are_not_interchangeable(self):
        self.assertEqual(Counter(map(a.population, self.inv.values())),
                         {"fitted": 501, "dnp": 24, "unfitted_other": 8, "off_board": 11})
        for key, val in (("dnp", "1"), ("quantity_four_boards", "1"), ("on_board", "0")):
            with self.assertRaises(ValueError):
                a.population({**self.inv["U101"], key: val})

    def test_placeholders_are_not_part_codes(self):
        for raw in ("SELECT", "0R", "100nF", "10k", "22R high gate", "UNRESOLVED"):
            self.assertEqual(a.code_kind(raw), "placeholder_or_value")
        self.assertEqual(a.code_kind("PCB_PAD"), "pad_label")
        self.assertEqual(a.code_kind(""), "blank")
        for code in ("74AUP1G125GW,125", "2N7002", "EFM8BB51F16G-C-QFN20"):
            self.assertEqual(a.code_kind(code), "unverified_code")

    def test_unique_sources_and_local_files(self):
        with self.assertRaises(ValueError):
            a.indexed([("R1", 1), ("R1", 2)])
        with self.assertRaises(ValueError):
            a.geometry("../outside.kicad_mod")
        self.assertEqual(self.tables["LENS503"]["table_mpn"], "L214-ZSZ")

    def test_assembly_and_pin_mutations(self):
        row = self.inv["U304"]
        part = ET.Element("comp")
        ET.SubElement(part, "value").text = row["value"]
        ET.SubElement(part, "footprint").text = row["footprint"]
        fields = ET.SubElement(part, "fields")
        ET.SubElement(fields, "field", name="MPN").text = row["candidate_mpn"]
        pins = set("12345")
        result = a.trace(row, part, pins, self.tables["U304"], {})
        self.assertFalse(result["conflicts"])
        self.assertIn("table_value_differs", result["review"])
        self.assertIn("table_footprint_differs", result["review"])
        self.assertEqual(result["table_value"], "SN74LVC1G125DCKR")
        ET.SubElement(part, "property", name="dnp")
        part.find("value").text = "incorrect"
        part.find("footprint").text = "incorrect"
        result = a.trace(row, part, pins | {"99"}, {}, {"design_value": "old"})
        for flag in ("native_dnp_differs", "native_value_differs", "native_footprint_differs",
                     "stale_manufacturer_reference", "missing_numbered_pads"):
            self.assertIn(flag, result["conflicts"])
        self.assertEqual(result["missing_pad_numbers"], "99")
        self.assertEqual(result["disposition"], "UNQUALIFIED")

    def test_bom_exclusion_is_separate_from_dnp(self):
        for ref, excluded in (("U304", False), ("TP101", True), ("Q620", True)):
            row = self.inv[ref]
            part = ET.Element("comp")
            ET.SubElement(part, "value").text = row["value"]
            ET.SubElement(part, "footprint").text = row["footprint"]
            if row["dnp"] == "1":
                ET.SubElement(part, "property", name="dnp")
            for present in (False, True):
                if present:
                    ET.SubElement(part, "property", name="exclude_from_bom")
                result = a.trace(row, part, {"1"}, {}, {})
                self.assertEqual(result["native_exclude_from_bom"], int(present))
                self.assertEqual("native_bom_exclusion_differs" in result["conflicts"],
                                 ref != "Q620" and present != excluded)
                self.assertNotIn("native_dnp_differs", result["conflicts"])
            ET.SubElement(part, "property", name="exclude_from_bom")
            result = a.trace(row, part, {"1"}, {}, {})
            self.assertIn("malformed_exclude_from_bom", result["conflicts"])

    def test_u302_ordering_code_matches_native_field(self):
        row = self.inv["U302"]
        comp = ET.fromstring("<comp><fields/></comp>")
        fields = comp.find("fields")
        for codes, valid in (([], False), (["TMUX1072"], False), (["TMUX1072RUTR"], True),
                             (["TMUX1072RUTR", "TMUX1072RUTR"], False)):
            fields.clear()
            for code in codes:
                ET.SubElement(fields, "field", name="MPN").text = code
            result = a.trace(row, comp, set(), {}, {})
            self.assertEqual("native_mpn_differs" not in result["conflicts"], valid)

    def test_historical_code_does_not_fill_inventory(self):
        result = a.trace({**self.inv["U101"], "candidate_mpn": ""}, None, set(), self.tables["U101"], {})
        self.assertEqual(result["candidate_mpn"], "")
        self.assertEqual(result["table_mpn"], "AT32F435CGU7")
        self.assertIn("code_only_in_subsystem_mpn_field", result["review"])
        self.assertIn("missing_native_reference", result["conflicts"])

    def test_ground_pins_and_exposed_pads_share_native_ground(self):
        native = ET.fromstring("""<export><nets><net name="GND">
          <node ref="U101" pin="47" pinfunction="VSS_47" pintype="power_in"/>
          <node ref="U101" pin="49" pinfunction="EPAD_49" pintype="power_in"/>
          <node ref="U1701" pin="2" pinfunction="GND_2" pintype="power_in"/>
          </net><net name="VBAT"/></nets></export>""")
        gnd, supply = native.findall("./nets/net")
        self.assertEqual(len(a.ground_returns(native, self.inv)), 3)
        for node in list(gnd):
            gnd.remove(node)
            with self.assertRaises(ValueError):
                a.ground_returns(native, self.inv)
            supply.append(node)
            with self.assertRaises(ValueError):
                a.ground_returns(native, self.inv)
            supply.remove(node)
            gnd.append(node)
            saved = node.get("pinfunction")
            node.set("pinfunction", "WRONG")
            with self.assertRaises(ValueError):
                a.ground_returns(native, self.inv)
            node.set("pinfunction", saved)
        for ref in ("U101", "U1701"):
            sites = {**self.inv, ref: {**self.inv[ref], "footprint_path": ""}}
            with self.assertRaises(ValueError):
                a.ground_returns(native, sites)

    def test_artery_qfn48_geometry_and_stencil(self):
        # Artery component library v1.2, AT32F435CxU7. Convert the published
        # mil coordinates to KiCad mm, keeping the manufacturer's rounding.
        row = self.inv["U101"]
        body = parse((a.ROOT / row["footprint_path"]).read_text())
        pads = children(body, "pad")
        pins = a.indexed((int(p[1]), p) for p in pads if p[1])
        self.assertEqual(set(pins), set(range(1, 50)))
        offsets = [-86.61, -70.87, -55.12, -39.37, -23.62, -7.87,
                   7.87, 23.62, 39.37, 55.12, 70.87, 86.61]
        centres = ([(-117.126, v) for v in offsets] + [(v, 117.126) for v in offsets]
                   + [(117.126, -v) for v in offsets] + [(-v, -117.126) for v in offsets])
        for n, centre_mil in enumerate(centres, start=1):
            pad = pins[n]
            sides = 33.4646, 7.874
            if n in range(13, 25) or n > 36:
                sides = sides[::-1]
            for key, expected in (("at", centre_mil), ("size", sides)):
                self.assertEqual(tuple(map(float, one(pad, key)[1:])),
                                 tuple(round(v * .0254, 6) for v in expected))
            self.assertEqual(pad[2:4], ["smd", "rect"])
            self.assertEqual(float(one(pad, "solder_mask_margin")[1]), .0508)
        ep = pins[49]
        self.assertEqual(tuple(map(float, one(ep, "size")[1:])), (3.169996, 3.169996))
        self.assertEqual(one(ep, "at")[1:], ["0", "0"])
        self.assertEqual(set(one(ep, "layers")[1:]), {"F.Cu", "F.Mask"})
        paste = [p for p in pads if not p[1]]
        self.assertEqual(len(paste), 4)
        self.assertEqual({tuple(map(float, one(p, "at")[1:])) for p in paste},
                         {(x, y) for x in (-.8, .8) for y in (-.8, .8)})
        for aperture in paste:
            self.assertEqual(one(aperture, "size")[1:], ["1.2", "1.2"])
            self.assertEqual(one(aperture, "layers")[1:], ["F.Paste"])

    def test_tdk_lga14_top_view_and_stencil(self):
        row = self.inv["U102"]
        body = parse((a.ROOT / row["footprint_path"]).read_text())
        pins = a.indexed((int(p[1]), p) for p in children(body, "pad"))
        self.assertEqual(set(pins), set(range(1, 15)))
        side = [-.75, -.25, .25, .75]
        end = [-.5, 0, .5]
        centres = ([(-1.1625, v) for v in side] + [(v, .9125) for v in end]
                   + [(1.1625, -v) for v in side] + [(-v, -.9125) for v in end])
        openings = {}
        for rect in children(body, "fp_rect"):
            if one(rect, "layer")[1] == "F.Paste":
                x, y = map(float, one(rect, "start")[1:])
                xx, yy = map(float, one(rect, "end")[1:])
                openings[round((x+xx)/2, 5), round((y+yy)/2, 5)] = (xx-x, yy-y)
        self.assertEqual(set(openings), set(centres))
        for n, xy in enumerate(centres, start=1):
            pad = pins[n]
            dims = (.25, .475) if n in (5, 6, 7, 12, 13, 14) else (.475, .25)
            self.assertEqual(tuple(map(float, one(pad, "at")[1:])), xy)
            self.assertEqual(tuple(map(float, one(pad, "size")[1:])), dims)
            self.assertEqual(set(one(pad, "layers")[1:]), {"F.Cu", "F.Mask"})
            self.assertEqual(float(one(pad, "solder_mask_margin")[1]), .05)
            for actual, copper in zip(openings[xy], dims):
                self.assertAlmostEqual(actual, copper * .9 ** .5, delta=.000002)

    def test_u302_rut_top_view_and_lands(self):
        # TI 4220310/A. Pin numbering is viewed from the component side of
        # the board. Pads 6 and 12 have different orientation and Y centres.
        row = self.inv["U302"]
        self.assertEqual(row["candidate_mpn"], "TMUX1072RUTR")
        self.assertEqual(row["footprint_check"], "DRAFT_LAND_PATTERN")
        self.assertEqual(row["production_approved"], "NO")
        path = a.ROOT / row["footprint_path"]
        self.assertEqual(row["footprint"], path.parent.stem + ":" + path.stem)
        land = parse(path.read_text())
        pads = a.indexed((p[1], p) for p in children(land, "pad"))
        centers = [(-.70,-.80), (-.70,-.40), (-.70,0), (-.70,.40), (-.70,.80), (0,.85),
                   (.70,.80), (.70,.40), (.70,0), (.70,-.40), (.70,-.80), (0,-.85)]
        self.assertEqual(len(pads), len(centers))
        for n, xy in enumerate(centers, start=1):
            with self.subTest(pin=n):
                pad = pads[str(n)]
                self.assertEqual(pad[2:4], ["smd", "roundrect"])
                self.assertEqual(tuple(map(float, one(pad, "at")[1:])), xy)
                self.assertEqual(tuple(map(float, one(pad, "size")[1:])),
                                 (.20,.70) if n in (6,12) else (.70,.20))
                self.assertEqual(float(one(pad, "roundrect_rratio")[1]), .25)
                self.assertEqual(set(one(pad, "layers")[1:]), {"F.Cu", "F.Mask", "F.Paste"})
                self.assertGreater(float(one(pad, "solder_mask_margin")[1]), 0)
                self.assertLessEqual(float(one(pad, "solder_mask_margin")[1]), .05)

    def test_flash_memory_and_support_lands(self):
        candidates = {
            "C324": ("GRM155R71C104KA88D", "Capacitor_SMD:C_0402_1005Metric"),
            "C325": ("GRM188R71A105KA61D", "Capacitor_SMD:C_0603_1608Metric"),
            **dict.fromkeys(("R324", "R325", "R326"), ("RC0402FR-0710KL", "Resistor_SMD:R_0402_1005Metric")),
            "U321": ("W25Q256JVEIQ", "The1DarkJ_B0_Flash016:Winbond_WSON8_8x6mm_E_DRAFT"),
            "L670": ("DFE201612E-R47M=P2", self.inv["L1601"]["footprint"]),
        }
        for ref, (mpn, land) in candidates.items():
            row = self.inv[ref]
            self.assertEqual((row["candidate_mpn"], row["footprint"]), (mpn, land))
            self.assertEqual(row["production_approved"], "NO")
            self.assertTrue((a.ROOT / row["footprint_path"]).is_file())
        fp = parse((a.ROOT / self.inv["U321"]["footprint_path"]).read_text())
        def xy(item, key):
            return tuple(map(float, one(item, key)[1:3]))
        pads = children(fp, "pad")
        copper = {p[1]: p for p in pads if "F.Cu" in one(p, "layers")}
        self.assertEqual(set(copper), {"", *map(str, range(1, 9))})
        for i in range(1, 9):
            x = -4.15 if i <= 4 else 4.15
            y = [-1.905, -.635, .635, 1.905][i-1 if i<=4 else 8-i]
            self.assertEqual(xy(copper[str(i)], "at"), (x, y))
            self.assertEqual(xy(copper[str(i)], "size"), (1.50, .80))
        self.assertEqual(xy(copper[""], "at"), (0, 0))
        self.assertEqual(xy(copper[""], "size"), (3.25, 4.05))
        stencil = {(p[3], xy(p, "at"), xy(p, "size")) for p in pads if "F.Paste" in one(p, "layers")}
        expected = {("rect", (x,y), (1.4,.7)) for x in (-4.20,4.20) for y in (-1.905,-.635,.635,1.905)}
        for center in ((-.65,-.9),(.65,-.9),(0,0),(-.65,.9),(.65,.9)):
            expected.add(("circle", center, (.65,.65)))
        self.assertEqual(stencil, expected)

    def test_switch_lands_match_motor_and_manufacturer(self):
        for switch, mpn, width, length, y in (
                (1, "AO3401A", .800, .800, 1.2),
                (2, "IRLML6244TRPBF", .802, .972, .885)):
            sites = {f"Q{motor}{phase}{switch}" for motor in range(1, 5) for phase in range(3)}
            self.assertEqual({ref for ref, row in self.inv.items() if row["candidate_mpn"] == mpn}, sites)
            paths = {self.inv[ref]["footprint_path"] for ref in sites}
            self.assertEqual(len(paths), 1)
            body = parse((a.ROOT / paths.pop()).read_text())
            pads = children(body, "pad")
            self.assertEqual(len(pads), 3)
            expected = {"1": (-.95, y), "2": (.95, y), "3": (0, -y)}
            for pad in pads:
                self.assertEqual(pad[2:4], ["smd", "rect"])
                self.assertEqual(tuple(map(float, one(pad, "at")[1:])), expected.pop(pad[1]))
                self.assertEqual(tuple(map(float, one(pad, "size")[1:])), (width, length))
                self.assertEqual(set(one(pad, "layers")[1:]), {"F.Cu", "F.Mask", "F.Paste"})
            self.assertFalse(expected)

    def test_missing_package_is_visible(self):
        result = a.trace(self.inv["Y301"], None, set(), {}, {})
        self.assertIn("no_assignment", result["review"])
        self.assertEqual(result["numbered_pad_count"], "")


if __name__ == "__main__":
    unittest.main()
