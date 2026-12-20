"""Run against the pre-study canonical XML. All fault injections stay in memory."""
import csv
import math
from pathlib import Path
import sys
import unittest
from xml.etree import ElementTree as ET

from shutdown import INVENTORY, audit, decay_us, evaluate, indexed, margins

XML = Path(sys.argv.pop(1))


class TestShutdown(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = ET.parse(XML).getroot()
        with INVENTORY.open(newline="") as fp:
            cls.inventory = {r["reference"]: r for r in csv.DictReader(fp)}
        cls.report = evaluate(audit(cls.root, cls.inventory))

    def test_banks(self):
        for rail, uF in (("1V8_AI_AUX", 30.4), ("3V3_AI_AUX", 1.5),
                         ("AI_1V8_SMPS_INPUT", 42.2), ("AI_CORE", 65)):
            self.assertAlmostEqual(self.report["banks"][rail]["nominal_uF"], uF)
        self.assertNotIn("C323", self.report["banks"]["1V8_AI_AUX"]["direct_uF"])

    def test_removed_or_swapped_terminal(self):
        for pin in ("R1402.2", "R1403.2", "R1401.2", "R324.2", "U321.3", "U1301.B2",
                    "Y301.1", "R318.2", "C318.2", "C319.1", "C321.2", "C2603.1", "C3002.2", "Q2801.2", "Q2802.1"):
            with self.subTest(pin=pin):
                ref, pad = pin.split(".")
                node = self.root.find(f"./nets/net/node[@ref='{ref}'][@pin='{pad}']")
                node.set("pin", "removed")
                try:
                    with self.assertRaises(ValueError):
                        audit(self.root, self.inventory)
                finally:
                    node.set("pin", pad)

    def test_population(self):
        part = self.root.find("./components/comp[@ref='U321']")
        for key in ("dnp", "exclude_from_board", "exclude_from_bom"):
            marker = ET.SubElement(part, "property", name=key)
            try:
                with self.assertRaises(ValueError):
                    audit(self.root, self.inventory)
            finally:
                part.remove(marker)
        with self.assertRaises(ValueError):
            indexed([part, part], lambda c: c.get("ref"))
        with self.assertRaises(ValueError):
            indexed([self.inventory["U321"]]*2, lambda row: row["reference"])

    def test_unreviewed_driver(self):
        for name in ("AI_NRST", "AI_UART_ISO_EN", "FLASH_CLK", "AI_SWCLK"):
            net = self.root.find(f"./nets/net[@name='{name}']")
            node = ET.SubElement(net, "node", ref="X0", pin="1")
            try:
                with self.assertRaises(ValueError):
                    audit(self.root, self.inventory)
            finally:
                net.remove(node)

    def test_decay(self):
        self.assertAlmostEqual(decay_us(1, 10, math.e, 1, 0), 10)
        self.assertGreater(decay_us(1, 10, math.e, 1, 50), 10)
        self.assertIsNone(decay_us(1, 10, math.e, 1, 100))
        self.assertIsNone(margins(420, None)["50"])
        for current in (-1, math.nan, math.inf):
            with self.assertRaises(ValueError):
                decay_us(1, 10, math.e, 1, current)

    def test_shortfall(self):
        self.assertAlmostEqual(self.report["hold_us"], 421.27155, places=4)
        self.assertAlmostEqual(self.report["separate_6R8_example_us"], 478.03117, places=4)
        margin = self.report["historical_478us_margin_us_by_delay_us"]
        self.assertLess(margin["0"], 0)
        self.assertAlmostEqual(margin["50"], margin["0"] - 50)
        self.assertEqual(len(self.report["direct_RC"]), 48)
        for case in self.report["direct_RC"]:
            if case["rail"] == "1V8_AI_AUX" and case["decay_us"] is not None:
                self.assertLess(case["margin_us_by_delay_us"]["0"], 0)
        self.assertFalse(self.report["release"])

    def test_ctrl_preload(self):
        corners = {(r["vbat_V"], r["mA"]): r for r in self.report["CTRL"]}
        self.assertGreater(corners[3, 1]["rise_margin_V"], 0)
        self.assertLess(corners[3, 1.5]["rise_margin_V"], 0)
        self.assertEqual(corners[3, 1.5]["to_early_fall_us"], 0)


if __name__ == "__main__":
    unittest.main()
