"""Issue 17. Cross-check native schematic, candidate inventory and a single layout study.

Discrepancies are data in the report. A successful run is never a layout pass.
"""
from __future__ import annotations
import csv
import hashlib
import json
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path
import sys
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "integrated"))
from sexpr_audit import parse, children, one

BOARD = ROOT / "hardware/rev-b0/DRAFT-hdi-escape-NOT-FOR-FABRICATION.kicad_pcb"
BOM = ROOT / "manufacturing/b0-component-inventory-DRAFT.csv"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def indexed(pairs):
    table = {}
    for key, value in pairs:
        if not key or key in table:
            raise ValueError(f"Duplicate or blank identity {key}")
        table[key] = value
    return table


def pads(footprint):
    return {p[1] for p in children(footprint, "pad") if p[1]}


@lru_cache(None)
def geometry(name):
    path = (ROOT / name).resolve()
    if not path.is_relative_to(ROOT) or not path.is_file():
        raise ValueError(f"Missing or non-local footprint {name}")
    mod = parse(path.read_text(encoding="utf-8"))
    if mod[0] not in ("footprint", "module"):
        raise ValueError(f"Invalid footprint {name}")
    return pads(mod), digest(path)


def properties(footprint):
    return indexed((item[1], item[2]) for item in children(footprint, "property"))


def audit(xml):
    native = ET.parse(xml)
    comps = indexed((c.get("ref"), c) for c in native.findall("./components/comp"))
    nodes = indexed(((n.get("ref"), n.get("pin")), net.get("name"))
                    for net in native.findall("./nets/net") for n in net.findall("node"))
    pins = defaultdict(set)
    for ref, pin in nodes:
        pins[ref].add(pin)
    if not nodes or not comps:
        raise ValueError("Empty native export")
    with BOM.open(encoding="utf-8-sig", newline="") as fh:
        inventory = indexed((row["reference"], row) for row in csv.DictReader(fh))
    onboard = {r for r, row in inventory.items() if row["on_board"] == "1"}
    fitted = {r for r in onboard if inventory[r]["fitted_per_board"] == "1"}
    board = parse(BOARD.read_text(encoding="utf-8"))
    if not fitted or board[0] != "kicad_pcb":
        raise ValueError("Invalid inventory or study")
    sites = indexed((properties(f)["Reference"], f) for f in children(board, "footprint"))
    names = indexed((n[1], n[2]) for n in children(board, "net"))
    problems = defaultdict(list)
    hashes = {}
    for ref in sorted(onboard):
        row = inventory[ref]
        if ref not in comps:
            problems["absent_from_native_export"].append(ref)
        else:
            c = comps[ref]
            for key in ("value", "footprint"):
                if (c.findtext(key) or "") != row[key]:
                    problems["native_" + key + "_differs"].append(ref)
        if ref in fitted and (not row["candidate_mpn"].strip() or row["candidate_mpn"] == row["value"]):
            problems["fitted_mpn_blank_or_same_as_value_review"].append(ref)
        if row["footprint_path"]:
            numbers, sha = geometry(row["footprint_path"])
            hashes[row["footprint_path"]] = sha
            if pins[ref] - numbers:
                problems["native_pins_missing_from_library"].append([ref, sorted(pins[ref] - numbers)])
        else:
            problems["missing_geometry_or_assignment"].append([ref, row["footprint"]])
        if ref not in sites:
            continue
        site = sites[ref]
        if site[1] != row["footprint"]:
            problems["placed_footprint_differs"].append(ref)
        if pins[ref] - pads(site):
            problems["native_pins_missing_from_study"].append([ref, sorted(pins[ref] - pads(site))])
        for pad in children(site, "pad"):
            pin = pad[1]
            if not pin:
                continue
            net = one(pad, "net")
            actual = names[net[1]] if net else None
            if net and len(net) > 2 and actual != net[2]:
                raise ValueError(f"Inconsistent study net {ref}.{pin}")
            expected = nodes.get((ref, pin))
            if actual != expected:
                problems["study_pad_net_differs"].append([ref, pin, expected, actual])

    def status(refs):
        return dict(sorted(Counter(inventory[r]["footprint_check"] for r in refs).items()))

    esc = {r for r in onboard if inventory[r]["sheet"] == "07-four-esc.kicad_sch"}
    if not {"U701", "U702", "U703", "U704"} <= esc:
        raise ValueError("Four ESCs required")
    summary = {
        "study_only": BOARD.name, "electrical_parity_approved": False,
        "footprints_qualified": False, "manufacturing_authorised": False,
        "onboard": len(onboard), "fitted": len(fitted),
        "placed_onboard": len(sites.keys() & onboard), "placed_fitted": len(sites.keys() & fitted),
        "unplaced_fitted": len(fitted - sites.keys()), "esc_fitted": len(esc & fitted),
        "esc_unplaced_fitted": len((esc & fitted) - sites.keys()),
        "onboard_status": status(onboard), "fitted_status": status(fitted),
        "esc_fitted_status": status(esc & fitted),
        "problem_counts": {k: len(v) for k, v in problems.items()},
        "study_pad_net_differences": problems.get("study_pad_net_differs", []),
        "fitted_without_library_path": sorted(r for r in fitted if not inventory[r]["footprint_path"]),
        "tracks": len(children(board, "segment")), "vias": len(children(board, "via")),
    }
    return {"summary": summary, "discrepancies": dict(problems),
            "fitted_missing_placement": sorted(fitted - sites.keys()),
            "board_only_refs_including_mechanics": sorted(sites.keys() - onboard),
            "native_only_refs": sorted(comps.keys() - inventory.keys()),
            "sha256": {"netlist": digest(xml), "inventory": digest(BOM), "study": digest(BOARD),
                       "geometry": hashes}}


if __name__ == "__main__":
    result = audit(Path(sys.argv[1]))
    Path(sys.argv[2]).write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps(result["summary"], indent=2))
