"""Synthetic mutation tests for resource drift; these grant no hardware approval."""
import csv
from pathlib import Path
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "firmware"))
from check_fc_resources import audit, HEADER, PIN_MAP


class FlightResourceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder = Path(self.tmp.name)
        self.netlist = self.folder / "synthetic.xml"
        self.header = self.folder / "fragment.h"
        self.header.write_text(HEADER.read_text(encoding="utf-8"), encoding="utf-8")
        self.pin_map = self.folder / "pins.csv"
        self.pin_map.write_text(PIN_MAP.read_text(encoding="utf-8"), encoding="utf-8")
        with self.pin_map.open(newline="", encoding="utf-8") as stream:
            self.rows = list(csv.DictReader(stream))
        self.tree = ET.Element("export")
        design = ET.SubElement(self.tree, "design")
        ET.SubElement(design, "tool").text = "SYNTHETIC TEST FIXTURE (not native evidence)"
        comps = ET.SubElement(self.tree, "components")
        comp = ET.SubElement(comps, "comp", ref="U101")
        ET.SubElement(comp, "value").text = "AT32F435CGU7"
        nets = ET.SubElement(self.tree, "nets")
        for row in self.rows:
            net = ET.SubElement(nets, "net", name=row["Net"])
            ET.SubElement(net, "node", ref="U101", pin=row["Package pin"])

    def result(self):
        ET.ElementTree(self.tree).write(self.netlist, encoding="utf-8")
        return audit(self.netlist, self.pin_map, self.header)

    def change_header(self, old, new):
        text = self.header.read_text(encoding="utf-8")
        self.assertIn(old, text)
        self.header.write_text(text.replace(old, new), encoding="utf-8")

    def test_consistent_fixture_does_not_claim_target_or_hardware_release(self):
        result = self.result()
        self.assertTrue(result["resource_consistency_passed"], result["errors"])
        self.assertEqual(result["mcu_pins_checked"], 49)
        self.assertEqual(result["resource_defines_checked"], 33)
        self.assertFalse(result["betaflight_target_built"])
        self.assertFalse(result["fabrication_release"])

    def test_uart_transmit_receive_swap_is_rejected(self):
        tx = self.tree.find("./nets/net/node[@pin='30']")
        rx = self.tree.find("./nets/net/node[@pin='31']")
        tx.set("pin", "31")
        rx.set("pin", "30")
        result = self.result()
        self.assertFalse(result["resource_consistency_passed"])
        self.assertEqual(sum("U101 pin 3" in error for error in result["errors"]), 2)

    def test_motor_header_drift_is_rejected(self):
        self.change_header("#define MOTOR1_PIN PB6", "#define MOTOR1_PIN PB7")
        self.assertFalse(self.result()["resource_consistency_passed"])

    def test_missing_physical_mcu_pin_is_rejected(self):
        # ElementTree's limited XPath cannot express the full predicate portably.
        for net in self.tree.findall("./nets/net"):
            for node in list(net):
                if node.get("pin") == "49":
                    net.remove(node)
        self.assertFalse(self.result()["resource_consistency_passed"])

    def test_duplicate_macro_does_not_silently_pick_a_value(self):
        with self.header.open("a", encoding="utf-8") as stream:
            stream.write("\n#define UART1_RX_PIN PA9\n")
        self.assertFalse(self.result()["resource_consistency_passed"])

    def test_spaced_duplicate_directive_is_rejected(self):
        with self.header.open("a", encoding="utf-8") as stream:
            stream.write("\n# define MOTOR1_PIN PB7\n")
        self.assertFalse(self.result()["resource_consistency_passed"])

    def test_split_duplicate_directive_is_rejected(self):
        with self.header.open("a", encoding="utf-8") as stream:
            stream.write("\n#de\\\nfine MOTOR1_PIN PB7\n")
        self.assertFalse(self.result()["resource_consistency_passed"])

    def test_continued_line_comment_does_not_create_a_directive(self):
        with self.header.open("a", encoding="utf-8") as stream:
            stream.write("\n// ignored continuation \\\n#define MOTOR1_PIN PB7\n")
        self.assertTrue(self.result()["resource_consistency_passed"])
    def test_timer_points_at_wrong_motor(self):
        self.change_header("TIMER_PIN_MAP(0, PB6, 1, 0)", "TIMER_PIN_MAP(0, PB7, 1, 0)")
        self.assertFalse(self.result()["resource_consistency_passed"])

    def test_duplicated_timer_index_is_rejected(self):
        self.change_header("TIMER_PIN_MAP(1, PB7, 1, 1)", "TIMER_PIN_MAP(0, PB7, 1, 1)")
        self.assertFalse(self.result()["resource_consistency_passed"])

    def test_dma_collision_is_rejected(self):
        self.change_header("#define SPI1_TX_DMA_OPT 5", "#define SPI1_TX_DMA_OPT 4")
        self.assertFalse(self.result()["resource_consistency_passed"])

    def test_wrong_timer_occurrence_is_rejected(self):
        self.change_header("TIMER_PIN_MAP(3, PB1, 2, 3)", "TIMER_PIN_MAP(3, PB1, 1, 3)")
        self.assertFalse(self.result()["resource_consistency_passed"])

    def test_conditional_fragment_requires_real_preprocessor_review(self):
        with self.header.open("a", encoding="utf-8") as stream:
            stream.write("\n#if 0\n#define DISABLED_VALUE PA0\n#endif\n")
        self.assertFalse(self.result()["resource_consistency_passed"])

    def test_wrong_mcu_family_fragment_is_rejected(self):
        self.change_header("#define FC_TARGET_MCU AT32F435G", "#define FC_TARGET_MCU STM32F405")
        self.assertFalse(self.result()["resource_consistency_passed"])
    def test_wrong_package_is_rejected(self):
        self.tree.find("./components/comp/value").text = "AT32F435VMT7"
        self.assertFalse(self.result()["resource_consistency_passed"])

    def test_missing_or_duplicate_pin_map_rows_are_rejected(self):
        fieldnames = list(self.rows[0])
        for rows in (self.rows[:-1], self.rows + [self.rows[0]]):
            with self.pin_map.open("w", newline="", encoding="utf-8") as stream:
                writer = csv.DictWriter(stream, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(rows)
            self.assertFalse(self.result()["resource_consistency_passed"])


if __name__ == "__main__":
    unittest.main()