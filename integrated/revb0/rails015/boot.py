"""Cross-check ROM assumptions against the canonical XML and the N657 ball register."""
import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path
from xml.etree import ElementTree as ET

from trace import INVENTORY, need

PINMAP = Path(__file__).resolve().parents[1] / "13-ai-n657-pinmap.csv"
BALLS = {
    "B2": ("BOOT0", "", "AI_BOOT0"), "C2": ("NRST", "", "AI_NRST"),
    "P13": ("PA6", "DCMIPP_PIXCLK", "CAM_PCLK"),
    "G14": ("PN9", "DCMIPP_D5", "CAM_D5"),
    "G15": ("PN6", "XSPIM_P2_CLK", "FLASH_CLK"),
    "D14": ("PN1", "XSPIM_P2_NCS1", "FLASH_nCS"),
    "H15": ("PN2", "XSPIM_P2_IO0", "FLASH_IO0"),
    "K15": ("PN3", "XSPIM_P2_IO1", "FLASH_IO1"),
    "E14": ("PN4", "XSPIM_P2_IO2", "FLASH_IO2"),
    "F15": ("PN5", "XSPIM_P2_IO3", "FLASH_IO3"),
    "K12": ("VDDIO3", "", "3V3_AI_AUX"), "L12": ("VDDIO3", "", "3V3_AI_AUX"),
    "B9": ("PC11", "USART3_RX", "N657_UART_RX"),
    "B14": ("PE1", "USART3_TX", "N657_UART_TX"),
    "N13": ("PB12", "GPIO_OD", "DEC_RESET_N"),
    "A14": ("PE0", "GPIO_OD", "DEC_PDN"),
    "K3": ("PF5", "GPIO_OD", "CAM_CLK_DISABLE"),
    "L4": ("PF3", "GPIO_OD", "AI_TAP_DISABLE"),
    "N14": ("PB11", "I2C2_SDA_AF4", "DEC_SDA"),
    "N15": ("PB10", "I2C2_SCL_AF4", "DEC_SCL"),
}
NOR = {
    1: ("CS_N", "FLASH_nCS"), 2: ("IO1", "FLASH_IO1"), 3: ("IO2", "FLASH_IO2"),
    4: ("GND", "GND"), 5: ("IO0", "FLASH_IO0"), 6: ("CLK", "FLASH_CLK"),
    7: ("IO3", "FLASH_IO3"), 8: ("VCC", "3V3_AI_AUX"),
}


def check(pins, rows):
    need(len(rows) == 142, "ball count")
    for ball, (physical, af, net) in BALLS.items():
        need(rows.get(ball) == (physical, af, net), f"ball register {ball}")
        kind = {"C2": "bidirectional", "B2": "input", "K12": "power_in",
                "L12": "power_in"}.get(ball, "bidirectional")
        need(pins.get("U1301."+ball) == (net, physical+"_"+ball, kind), "U1301."+ball)
    for pin, (role, net) in NOR.items():
        kind = "input" if pin in (1, 6) else "power_in" if pin in (4, 8) else "bidirectional"
        need(pins.get(f"U321.{pin}") == (net, f"{role}_{pin}", kind), f"U321.{pin}")


def probe(xml):
    pins, rows = {}, {}
    for net in ET.parse(xml).findall("nets/net"):
        for n in net.findall("node"):
            key = n.get("ref")+"."+n.get("pin")
            need(key not in pins, key)
            pins[key] = (net.get("name"), n.get("pinfunction"), n.get("pintype"))
    with PINMAP.open(newline="") as fp:
        for r in csv.DictReader(fp):
            need(r["ball"] not in rows, r["ball"])
            rows[r["ball"]] = r["physical_pin_name"], r["selected_alt_function"], r["schematic_net"]
    check(pins, rows)
    count = 0
    for table, keys in [(pins, ["U1301."+ball for ball in BALLS] + [f"U321.{n}" for n in NOR]),
                        (rows, list(BALLS))]:
        for key in keys:
            saved = table[key]
            for column in range(3):
                table[key] = (*saved[:column], "changed", *saved[column+1:])
                try:
                    check(pins, rows)
                except ValueError:
                    count += 1
                else:
                    raise AssertionError((key, column))
                finally:
                    table[key] = saved
    with INVENTORY.open(newline="") as fp:
        inventory = {row["reference"]: row for row in csv.DictReader(fp)}
    unqualified = {ref: [inventory[ref]["value"], inventory[ref]["footprint_check"]]
                   for ref in "U321 C324 C325 R324 R325 R326 Y301 C318 C319 U304 U1301".split()}
    # UM3234 rev 6 Tables 8, 10, 15 and 28. These are requirements only.
    return dict(balls=BALLS, flash_pins=NOR, rejected_mutations=count,
                conditional_ROM={"BOOTSR_1_0": "00", "OTP_WORD11_8_5": [0, 3],
                                 "boot_configuration": 6, "XSPI1_P2_AF9": ["PN6", "PN1", "PN2", "PN3"],
                                 "opcode": "0x0B", "address_bits": 24, "dummy_cycles": 8,
                                 "direct_address_span_bytes": 1 << 24},
                assumed_flash_capacity_bytes=32 << 20, unqualified=unqualified,
                otp_verified=False, boot_proven=False, release=False,
                sha256={p.name: sha256(p.read_bytes()).hexdigest() for p in (xml, PINMAP, INVENTORY)})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("xml", type=Path)
    print(json.dumps(probe(parser.parse_args().xml), indent=2))
