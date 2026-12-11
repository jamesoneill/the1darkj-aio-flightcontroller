#!/usr/bin/env python3
"""Check B0 RF/GNSS sheet endpoints, optionally a fresh native XML netlist.

Connectivity regression only: not ERC, RF qualification, firmware evidence or
proof of fault isolation. Never runs a generator or changes the design.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "integrated"))
from sexpr_audit import UF, children, one, parse, pt
from pin_connect_audit import on, pincoord

SHEETS = {
    "flight": "03-flight-imu.kicad_sch",
    "radio": "revb0/10-elrs-rf.kicad_sch",
    "supply": "revb0/02b-elrs-supply.kicad_sch",
    "gnss": "11-gnss.kicad_sch",
}
VALUES = {
    "U101": "AT32F435CGU7", "U1002": "SX1281", "U1003": "ESP8285",
    "U1006": "SE2431L", "U670": "TPS63802DLAR", "U1101": "MIA-M10Q",
}
# ESP8285 package pins and GPIO numbers from Espressif's pin list; signal names
# match the pinned upstream Generic 2400 Diversity PA hardware target. Power
# calibration and a complete/qualified ELRS target are deliberately absent.
FIRMWARE_PINS = {
    "serial_rx": (3, "25", "FC_ELRS_TX"),
    "serial_tx": (1, "26", "FC_ELRS_RX"),
    "radio_busy": (5, "24", "ELRS_BUSY"),
    "radio_dio1": (4, "16", "ELRS_DIO"),
    "radio_miso": (12, "10", "ELRS_MISO"),
    "radio_mosi": (13, "12", "ELRS_MOSI"),
    "radio_nss": (15, "13", "ELRS_CS"),
    "radio_rst": (2, "14", "ELRS_RST"),
    "radio_sck": (14, "9", "ELRS_SCK"),
    "ant_ctrl": (9, "18", "ELRS_ANT_SEL"),
    "power_txen": (10, "19", "ELRS_PWR_TXEN"),
    "button": (0, "15", "ELRS_BOOT"),
    "led": (16, "8", "ELRS_ELRS_LED"),
}
# Skyworks SE2431L datasheet 202410L Figure 2 / Table 1. These source-open
# pins are now identified; this does not qualify the remaining pad library.
FRONTEND_NC_PADS = ("3", "4", "5", "7", "8", "17")
# Existing connected design and source register. Enforce orientation and the
# absence of an intentional AI enable path in source AND assembled sheets.
ENDPOINTS = {
    "flight": {("U101", "30"): "FC_ELRS_TX", ("U101", "31"): "FC_ELRS_RX",
               ("U101", "12"): "FC_GPS_TX", ("U101", "18"): "FC_GPS_RX"},
    "radio": {("U1003", "25"): "FC_ELRS_TX", ("U1003", "26"): "FC_ELRS_RX",
              ("U1002", "11"): "+3V3_ELRS", ("U1002", "15"): "+3V3_ELRS",
              **{("U1003", n): "+3V3_ELRS" for n in ("1", "3", "4", "11", "17", "29", "30", "32")},
              **{("U1006", n): "+3V3_ELRS" for n in ("19", "20", "21", "22")},
              **{("U1003", pin): net for _, pin, net in FIRMWARE_PINS.values()},
              **{("U1002", pin): net for pin, net in {
                  "3": "ELRS_RST", "7": "ELRS_BUSY", "8": "ELRS_DIO",
                  "16": "ELRS_MISO", "17": "ELRS_MOSI",
                  "18": "ELRS_SCK", "19": "ELRS_CS"}.items()},
              ("U1006", "16"): "ELRS_ANT_SEL", ("U1006", "24"): "ELRS_PWR_TXEN",
              **{("U1006", pin): None for pin in FRONTEND_NC_PADS}},
    "supply": {("U670", "10"): "VBAT", ("U670", "1"): "VBAT",
               ("U670", "2"): "GND", ("U670", "6"): "+3V3_ELRS",
               ("R670", "1"): "+3V3_ELRS", ("R671", "2"): "GND"},
    "gnss": {("U1101", "G1"): "FC_GPS_RX", ("U1101", "H1"): "FC_GPS_TX",
             ("U1101", "B1"): "+3V3_GPS", ("U1101", "J4"): "+3V3_GPS",
             ("FB1101", "1"): "+3V3_FC", ("FB1101", "2"): "+3V3_GPS"},
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def properties(node):
    return {p[1]: p[2] for p in children(node, "property")}


def sheet_model(path):
    """Resolve labels through wire segments; refuse ambiguous/NC connections."""
    doc = parse(path.read_text(encoding="utf-8"))
    lib = {s[1]: s for s in children(one(doc, "lib_symbols"), "symbol")}
    edges = [tuple(pt(p) for p in children(one(w, "pts"), "xy"))
             for w in children(doc, "wire")]
    labels = [(pt(one(n, "at")), n[1])
              for kind in ("label", "global_label") for n in children(doc, kind)]
    nc = {pt(one(n, "at")) for n in children(doc, "no_connect")}
    points = {p for e in edges for p in e} | {p for p, _ in labels}
    points |= {pt(one(n, "at")) for n in children(doc, "junction")}
    uf = UF()
    for a, b in edges:
        uf.u(a, b)
    # A wire endpoint or explicit junction/label on another segment joins it.
    for p in points:
        for a, b in edges:
            if on(p, a, b):
                uf.u(p, a)
    names = {}
    for p, label in labels:
        names.setdefault(uf.find(p), set()).add(label)
    nets, values, functions = {}, {}, {}
    for inst in children(doc, "symbol"):
        props = properties(inst)
        ref = props["Reference"]
        require(ref not in values, f"{path}: duplicate {ref}")
        require(one(inst, "mirror") is None, f"{path}: mirrored pin audit unsupported: {ref}")
        values[ref] = props["Value"]
        symbol = lib[one(inst, "lib_id")[1]]
        for sub in children(symbol, "symbol"):
            for pin in children(sub, "pin"):
                number = one(pin, "number")[1]
                key = ref, number
                require(key not in nets, f"{path}: duplicate pin {key}")
                p = pincoord(pin, tuple(map(float, one(inst, "at")[1:])))
                # Only a pin exactly on an already resolved wire/label can
                # inherit its label. The generated sheets use short stubs.
                touching = [uf.find(a) for a, b in edges if on(p, a, b)]
                touching.append(uf.find(p))
                attached = set().union(*(names.get(q, set()) for q in touching))
                require(len(attached) <= 1, f"{path}: shorted labels at {key}: {attached}")
                require(not (p in nc and attached), f"{path}: NC pin connected: {key}")
                nets[key] = next(iter(attached), None)
                functions[key] = one(pin, "name")[1]
    return {"nets": nets, "values": values, "functions": functions}


def verify_model(model, role, context, whole_board=False):
    for endpoint, expected in ENDPOINTS[role].items():
        require(endpoint in model["nets"], f"{context}: missing endpoint {endpoint}")
        actual = model["nets"].get(endpoint)
        require(actual == expected,
                f"{context}: {endpoint} expected {expected}, got {actual}")
    role_refs = {ref for ref, _ in ENDPOINTS[role]}
    for ref in role_refs & VALUES.keys():
        expected = VALUES[ref]
        require(model["values"].get(ref) == expected,
                f"{context}: {ref} expected {expected}, got {model['values'].get(ref)}")
    if role == "radio" and not whole_board:
        forbidden = {n for n in model["nets"].values()
                     if n and ("AI" in n or n in ("VBAT", "+3V3_FC"))}
        require(not forbidden, f"{context}: RF006 on forbidden power/control nets {forbidden}")


def native_model(path):
    """Read KiCad XML without treating export success as native ERC success."""
    root = ET.parse(path).getroot()
    require(root.tag == "export", "not a KiCad XML netlist")
    values = {c.get("ref"): c.findtext("value") for c in root.findall("components/comp")}
    nets, functions = {}, {}
    for net in root.findall("nets/net"):
        nodes = net.findall("node")
        for node in nodes:
            key = node.get("ref"), node.get("pin")
            require(key not in nets, f"native netlist: duplicate endpoint {key}")
            marked_nc = "no_connect" in node.get("pintype", "").split("+")
            if marked_nc:
                require(len(nodes) == 1 and net.get("name", "").startswith("unconnected-"),
                        f"native netlist: NC endpoint on a connected net {key}")
            nets[key] = None if marked_nc else net.get("name")
            functions[key] = node.get("pinfunction")
    return {"nets": nets, "values": values, "functions": functions}


def check(root=ROOT, native_netlist=None):
    contract = json.loads((root / "rf/elrs_reference_contract.json").read_text(encoding="utf-8"))
    require(contract["radio"]["radio_ic"] == VALUES["U1002"], "RF contract has stale silicon")
    require(contract["radio"]["frontend_nc_pads"] == list(FRONTEND_NC_PADS),
            "frontend NC contract differs from manufacturer pin list")
    require(contract["power"]["radio_power_net"] == "+3V3_ELRS", "RF supply contract mismatch")
    require(contract["power"]["enable_net"] == "VBAT", "RF enable must stay battery-tied")
    require(contract["firmware"]["candidate_gpio"] == {
        name: gpio for name, (gpio, _, _) in FIRMWARE_PINS.items()
    }, "firmware GPIO crosswalk differs from reviewed package mapping")
    require(contract["validation"]["reference_netlist_imported_to_aio"] is True,
            "RF contract must distinguish implemented schematic from unqualified hardware")
    assembled = root / "hardware/rev-b0"
    hierarchy = parse((assembled / "the1darkj-whoop-aio.kicad_sch").read_text(encoding="utf-8"))
    files = [properties(n)["Sheetfile"] for n in children(hierarchy, "sheet")]
    require(len(files) == len(set(files)), "duplicate consolidated sheet file")
    for role, relative in SHEETS.items():
        generated = "sheets/" + Path(relative).name
        require(files.count(generated) == 1, f"missing consolidated {role} sheet")
        for path in (root / "integrated" / relative, assembled / generated):
            verify_model(sheet_model(path), role, str(path.relative_to(root)))
    if native_netlist:
        model = native_model(native_netlist)
        for role in SHEETS:
            verify_model(model, role, "native XML", whole_board=True)
    return {"status": "PASS_CONNECTIVITY_ONLY_NOT_RF_QUALIFIED",
            "source_and_consolidated_sheets": 8,
            "critical_endpoints_per_copy": sum(map(len, ENDPOINTS.values())),
            "native_netlist_checked": bool(native_netlist)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--native-netlist", type=Path,
                        help="Fresh kicad-cli sch export netlist --format kicadxml output")
    args = parser.parse_args()
    try:
        print(json.dumps(check(native_netlist=args.native_netlist), indent=2))
    except (KeyError, ValueError, OSError, ET.ParseError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        sys.exit(2)
