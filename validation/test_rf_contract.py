"""Exercise real RF/GNSS connectivity failures; no hardware qualification."""
from copy import deepcopy
import importlib.util
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("rf_integrated_contract", ROOT / "rf/verify_integrated.py")
rf = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(rf)


class RFContractTest(unittest.TestCase):
    def mutate_sheet(self, relative, before, after):
        source = (ROOT / "integrated" / relative).read_text(encoding="utf-8")
        self.assertIn(before, source)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "mutated.kicad_sch"
            path.write_text(source.replace(before, after), encoding="utf-8")
            return rf.sheet_model(path)

    def test_current_source_and_assembled_hierarchy(self):
        report = rf.check(ROOT)
        self.assertEqual(report["source_and_consolidated_sheets"], 8)
        self.assertFalse(report["native_netlist_checked"])

    def test_swapped_crsf_direction_rejected(self):
        model = self.mutate_sheet(rf.SHEETS["radio"],
                                 '(global_label "FC_ELRS_TX"', '(global_label "FC_ELRS_RX"')
        with self.assertRaisesRegex(ValueError, "expected FC_ELRS_TX"):
            rf.verify_model(model, "radio", "swapped receiver UART")

    def test_ai_switched_radio_supply_rejected(self):
        model = self.mutate_sheet(rf.SHEETS["radio"],
                                 '(global_label "+3V3_ELRS"', '(global_label "AI_3V3"')
        with self.assertRaisesRegex(ValueError, "expected \\+3V3_ELRS"):
            rf.verify_model(model, "radio", "switched radio supply")

    def test_ai_controlled_regulator_enable_rejected(self):
        model = self.mutate_sheet(rf.SHEETS["supply"],
                                 '(global_label "VBAT"', '(global_label "AI_EN"')
        with self.assertRaisesRegex(ValueError, "expected VBAT"):
            rf.verify_model(model, "supply", "AI controlled enable")

    def test_swapped_gnss_direction_rejected(self):
        model = self.mutate_sheet(rf.SHEETS["gnss"],
                                 '(global_label "FC_GPS_RX"', '(global_label "FC_GPS_TX"')
        with self.assertRaisesRegex(ValueError, "expected FC_GPS_RX"):
            rf.verify_model(model, "gnss", "swapped GNSS UART")

    def test_stale_silicon_identity_rejected(self):
        model = rf.sheet_model(ROOT / "integrated" / rf.SHEETS["radio"])
        model = deepcopy(model)
        model["values"]["U1002"] = "SX1280"
        with self.assertRaisesRegex(ValueError, "expected SX1281"):
            rf.verify_model(model, "radio", "wrong silicon")

    def test_wrong_spi_pin_rejected(self):
        model = self.mutate_sheet(rf.SHEETS["radio"],
                                 '(global_label "ELRS_SCK"', '(global_label "ELRS_MOSI"')
        with self.assertRaisesRegex(ValueError, "expected ELRS_SCK"):
            rf.verify_model(model, "radio", "wrong SPI clock")

    def test_manufacturer_nc_pad_cannot_be_connected_or_missing(self):
        model = rf.sheet_model(ROOT / "integrated" / rf.SHEETS["radio"])
        model["nets"]["U1006", "3"] = "GND"
        with self.assertRaisesRegex(ValueError, "expected None"):
            rf.verify_model(model, "radio", "NC pad grounded")
        del model["nets"]["U1006", "3"]
        with self.assertRaisesRegex(ValueError, "missing endpoint"):
            rf.verify_model(model, "radio", "NC pad omitted")

    def test_native_nc_marker_on_connected_net_rejected(self):
        xml = '<export><components/><nets><net name="GND"><node ref="U1006" pin="3" pintype="passive+no_connect"/><node ref="U670" pin="3"/></net></nets></export>'
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "shorted-nc.xml"
            path.write_text(xml, encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "NC endpoint on a connected net"):
                rf.native_model(path)

    def test_native_netlist_requires_each_endpoint_once(self):
        xml = '<export><components/><nets><net name="a"><node ref="U670" pin="1"/></net><net name="b"><node ref="U670" pin="1"/></net></nets></export>'
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "duplicate.xml"
            path.write_text(xml, encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "duplicate endpoint"):
                rf.native_model(path)

    def test_native_export_does_not_accept_absent_component_values(self):
        model = {"nets": dict(rf.ENDPOINTS["radio"]), "values": {}, "functions": {}}
        with self.assertRaisesRegex(ValueError, "expected"):
            rf.verify_model(model, "radio", "incomplete native XML", whole_board=True)


if __name__ == "__main__":
    unittest.main(verbosity=2)
