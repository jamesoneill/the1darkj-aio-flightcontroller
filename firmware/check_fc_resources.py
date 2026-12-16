#!/usr/bin/env python3
"""Compare a native Rev B0 netlist with the provisional FC resource allocation.

This checks software/schematic consistency, not alternate-function correctness,
DMA timing, a Betaflight build, electrical acceptance, or flight safety.
"""
from __future__ import annotations
import argparse
import csv
import hashlib
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
PIN_MAP = ROOT / "firmware/pilot015/pin-resource-allocation.csv"
HEADER = ROOT / "firmware/pilot015/betaflight-resources.h"
# FC-side signals, irrespective of the peripheral at the far end of a UART.
NET_DEFINES = {
    "DSHOT1": "MOTOR1_PIN", "DSHOT2": "MOTOR2_PIN",
    "DSHOT3": "MOTOR3_PIN", "DSHOT4": "MOTOR4_PIN",
    "GYRO_CS_N": "GYRO_1_CS_PIN", "GYRO_INT1": "GYRO_1_EXTI_PIN",
    "SPI1_SCK": "SPI1_SCK_PIN", "SPI1_MISO": "SPI1_SDI_PIN",
    "SPI1_MOSI": "SPI1_SDO_PIN", "SPI2_SCK": "SPI2_SCK_PIN",
    "SPI2_MISO": "SPI2_SDI_PIN", "SPI2_MOSI": "SPI2_SDO_PIN",
    "OSD_CS_N": "MAX7456_SPI_CS_PIN", "FC_ELRS_TX": "UART1_TX_PIN",
    "FC_ELRS_RX": "UART1_RX_PIN", "FC_GPS_TX": "UART2_TX_PIN",
    "FC_GPS_RX": "UART2_RX_PIN", "FC_AI_TX": "UART3_TX_PIN",
    "FC_AI_RX": "UART3_RX_PIN", "VTX_CTRL": "UART7_TX_PIN",
    "I2C2_SCL": "I2C2_SCL_PIN", "I2C2_SDA": "I2C2_SDA_PIN",
    "BAT_ADC": "ADC_VBAT_PIN", "CURR_ADC": "ADC_CURR_PIN",
    "FC_LED_N": "LED0_PIN", "PMW_CS_N": "WHOOP_CUSTOM_PMW_CS_PIN",
    "PMW_RESET_N": "WHOOP_CUSTOM_PMW_RESET_PIN",
    "PMW_MOTION_N": "WHOOP_CUSTOM_PMW_MOTION_PIN",
    "TOF_DOWN_XSHUT": "WHOOP_CUSTOM_TOF_DOWN_XSHUT_PIN",
    "TOF_FRONT_XSHUT": "WHOOP_CUSTOM_TOF_FRONT_XSHUT_PIN",
    "AI_EN": "WHOOP_CUSTOM_AI_ENABLE_PIN",
    "FC_VIDEO_DISABLE": "WHOOP_RESERVED_VIDEO_DISABLE_PIN",
    "FLASH_CS_N": "WHOOP_OPTIONAL_BLACKBOX_CS_PIN",
}


def audit(netlist: Path, pin_map: Path = PIN_MAP, header: Path = HEADER) -> dict:
    tree = ET.parse(netlist)
    with pin_map.open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    header_text = header.read_text(encoding="utf-8")
    # C translation splices backslash-newline before removing comments. Honor
    # that order so split directives and continued // comments cannot bypass
    # duplicate checks. This remains a deliberately limited fragment checker.
    spliced = header_text.replace("\\\n", "")
    uncommented = re.sub(r"/\*.*?\*/|//[^\n]*", " ", spliced, flags=re.S)
    definitions: dict[str, list[str]] = {}
    for name, value in re.findall(r"^[ \t]*#[ \t]*define[ \t]+(\w+)[ \t]+([^\n]+)", uncommented, re.M):
        definitions.setdefault(name, []).append(value.strip())
    errors = []
    if re.search(r"^\s*#\s*(?:if|ifdef|ifndef|elif|else|undef|include)\b", uncommented, re.M):
        errors.append("resource audit accepts only an unconditional standalone fragment")
    if definitions.get("FC_TARGET_MCU") != ["AT32F435G"]:
        errors.append("resource fragment MCU must remain AT32F435G for the CGU7")
    if (definitions.get("WHOOP_RESERVED_VIDEO_DISABLE_PIN") != ["PB8"]
            or len(re.findall(r"\bPB8\b", uncommented)) != 1
            or "WHOOP_CUSTOM_VIDEO_ENABLE_PIN" in uncommented):
        errors.append("PB8 must appear only in the reserved pilot video definition")
    if [r["Package pin"] for r in rows if r["Pin name"].split("/")[0] == "PB8"] != ["45"] or not any(
            r["Package pin"] == "45" and r["Net"] == "FC_VIDEO_DISABLE"
            and r["Allocated function"] == "Reserved" for r in rows):
        errors.append("U101.45 must stay reserved on FC_VIDEO_DISABLE")
    expected_pins = {str(pin) for pin in range(1, 50)}
    row_pins = [row["Package pin"] for row in rows]
    if len(rows) != 49 or set(row_pins) != expected_pins:
        errors.append("pin map must describe each CGU7 QFN48+EP pin exactly once")
    nets_by_pin: dict[str, list[str]] = {}
    for net in tree.findall("./nets/net"):
        for node in net.findall("node"):
            if node.get("ref") == "U101":
                nets_by_pin.setdefault(node.attrib["pin"], []).append(net.attrib["name"].lstrip("/"))
    if set(nets_by_pin) != expected_pins:
        errors.append("native U101 netlist must contain all 49 package pins")
    component = tree.find("./components/comp[@ref='U101']")
    if component is None or component.findtext("value") != "AT32F435CGU7":
        errors.append("U101 must be the allocated AT32F435CGU7")
    net_to_gpio = {}
    for row in rows:
        pin, net = row["Package pin"], row["Net"]
        if nets_by_pin.get(pin) != [net]:
            errors.append(f"U101 pin {pin}: expected {net}; actual {nets_by_pin.get(pin, [])}")
        gpio = row["Pin name"].split("/")[0]
        if re.fullmatch(r"P[A-H]\d+", gpio):
            if net in net_to_gpio:
                errors.append(f"GPIO signal {net} allocated more than once")
            net_to_gpio[net] = gpio
    for net, define in NET_DEFINES.items():
        expected = net_to_gpio.get(net)
        if expected is None or definitions.get(define) != [expected]:
            errors.append(f"{define}: expected {expected} for {net}; actual {definitions.get(define, [])}")
    timer_rows = re.findall(r"TIMER_PIN_MAP\(\s*(\d+)\s*,\s*(P[A-H]\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*\)", uncommented)
    if len(timer_rows) != 4 or {int(r[0]) for r in timer_rows} != {0, 1, 2, 3}:
        errors.append("exactly four unique indexed motor timer assignments required")
    for index, gpio, occurrence, _dma in timer_rows:
        expected = net_to_gpio.get(f"DSHOT{int(index) + 1}")
        if gpio != expected or int(occurrence) != (2 if index == "3" else 1):
            errors.append(f"timer motor {int(index) + 1}: {gpio} disagrees with {expected}")
    dma_options = [int(row[3]) for row in timer_rows]
    for name, values in definitions.items():
        if name.endswith("_DMA_OPT"):
            if len(values) != 1 or not re.fullmatch(r"-?\d+", values[0]):
                errors.append(f"ambiguous DMA assignment: {name}")
            elif int(values[0]) >= 0:
                dma_options.append(int(values[0]))
    if any(option > 13 for option in dma_options) or len(set(dma_options)) != len(dma_options):
        errors.append("simultaneous clients must have distinct AT32 DMA options 0..13")
    return {
        "scope": "provisional FC allocation versus native schematic netlist",
        "resource_consistency_passed": not errors,
        "mcu_pins_checked": len(rows), "resource_defines_checked": len(NET_DEFINES),
        "motor_timer_rows": len(timer_rows), "dma_options": dma_options,
        "native_tool": tree.findtext("./design/tool"),
        "input_sha256": {path.name: hashlib.sha256(path.read_bytes()).hexdigest()
                         for path in (netlist, pin_map, header)},
        "errors": errors, "betaflight_target_built": False,
        "fabrication_release": False,
        "limitations": ["Provisional alternate functions and DMA choices require pinned-upstream review",
                        "This check does not build binaries or validate alignment, calibration or timing",
                        "PMW3901 and VL53L1X diagnostic callbacks have no production hardware bindings"],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--netlist", type=Path, required=True,
                        help="fresh kicad-cli sch export netlist --format kicadxml output")
    args = parser.parse_args()
    try:
        result = audit(args.netlist)
    except (OSError, ET.ParseError, KeyError, ValueError) as error:
        print(json.dumps({"resource_consistency_passed": False, "error": str(error),
                          "fabrication_release": False}, indent=2))
        return 1
    print(json.dumps(result, indent=2))
    return 0 if result["resource_consistency_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())