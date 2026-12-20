"""Issues 16/7. Trace evidence per board site. No release or procurement output."""
import argparse
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path
import re
import subprocess
import sys
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from hardware.audit_esc_layout import BOM, digest, geometry, indexed


def records(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames or len(set(reader.fieldnames)) != len(reader.fieldnames):
            raise ValueError(f"missing or duplicate headings in {path}")
        for row in reader:
            if None in row or None in row.values():
                raise ValueError(f"malformed row {path}:{reader.line_num}")
            yield row


def column(row, *names):
    return next((row[name] for name in names if name in row), "")


def table_index(paths):
    entries = []
    for path in paths:
        for row in records(path):
            ref = column(row, "aio_ref", "ref", "reference", "Ref", "Reference")
            entries.append((ref, dict(
                table=str(path.relative_to(ROOT)),
                table_value=column(row, "value", "Value", "mpn_or_value"),
                table_footprint=column(row, "footprint", "Footprint", "footprint_candidate",
                                       "draft_footprint", "reference_footprint"),
                table_mpn=column(row, "candidate_mpn", "manufacturer_mpn", "MPN", "MPN candidate"),
                table_qty4=column(row, "Four-board instances", "qty_four", "four_boards",
                                  "four_board_quantity", "Four-board quantity", "Qty for four",
                                  "qty_for_four", "quantity_four_aio"),
                table_source=column(row, "Source", "source"))))
    return indexed(entries)


def population(r):
    flags = tuple(r[k] for k in ("on_board", "fitted_per_board", "dnp"))
    if (any(v not in ("0", "1") for v in flags) or
            r["quantity_four_boards"] != str(4*int(flags[1])) or
            (flags[1] == "1" and (flags[0] == "0" or flags[2] == "1"))):
        raise ValueError("invalid population at " + r["reference"])
    if flags[0] == "0":
        return "off_board"
    return "fitted" if flags[1] == "1" else "dnp" if flags[2] == "1" else "unfitted_other"


def code_kind(raw):
    """A code-shaped string is never evidence of a valid manufacturer suffix."""
    code = raw.strip()
    if not code:
        return "blank"
    if code.upper().startswith("PCB"):
        return "pad_label"
    if (code.upper() in {"SELECT", "UNRESOLVED", "TBD", "DNP", "N/A"} or
            re.fullmatch(r"\d+(?:\.\d+)?(?:[RKM]|[pnu]F)", code, re.I) or
            not re.fullmatch(r"(?=.*[A-Za-z])(?=.*[0-9])[A-Za-z0-9,./=_+-]+", code)):
        return "placeholder_or_value"
    return "unverified_code"


def trace(row, comp, pins, table, ic):
    ref = row["reference"]
    pop = population(row)
    errors = []
    flags = []
    expected = row["footprint"]
    part = row["candidate_mpn"]
    kind = code_kind(part)
    table_kind = code_kind(table.get("table_mpn", ""))
    if not table:
        flags.append("no_subsystem_row")
    else:
        for key, val in (("table_value", row["value"]), ("table_footprint", expected),
                         ("table_qty4", row["quantity_four_boards"])):
            if table[key] != val and (key != "table_qty4" or table[key]):
                flags.append(key + "_differs")
        if table_kind == "unverified_code":
            if kind != "unverified_code":
                flags.append("code_only_in_subsystem_mpn_field")
            elif part != table["table_mpn"]:
                flags.append("candidate_mpn_differs")
    if re.search(r"testpoint|pad|pogo", expected, re.I) or ref.startswith("TP"):
        flags.append("check_bare_copper_vs_bom")
    native_value = native_fp = native_doc = native_mpn = native_dnp = native_excluded = ""
    if comp is None:
        errors.append("missing_native_reference")
    else:
        native_value = comp.findtext("value", "")
        native_fp = comp.findtext("footprint", "")
        native_doc = comp.findtext("datasheet", "")
        mpn_fields = comp.findall("./fields/field[@name='MPN']")
        native_mpn = comp.findtext("./fields/field[@name='MPN']", "")
        if len(mpn_fields) > 1 or native_mpn != part:
            errors.append("native_mpn_differs")
        def flag(key):
            tags = comp.findall(f"property[@name='{key}']")
            if len(tags) > 1 or any(t.get("value") is not None for t in tags):
                errors.append("malformed_" + key)
            return int(bool(tags))

        native_dnp = flag("dnp")
        native_excluded = flag("exclude_from_bom")
        # KiCad keeps a separate DNP bit. For explicit options report both
        # bits without using the exclusion bit as a substitute for DNP.
        if pop != "dnp" and native_excluded != int(pop == "unfitted_other"):
            errors.append("native_bom_exclusion_differs")
        for key, val in (("value", native_value), ("footprint", native_fp), ("dnp", str(native_dnp))):
            if row[key] != val:
                errors.append("native_" + key + "_differs")
        if flag("exclude_from_board"):
            errors.append("native_off_board")
    if not pins:
        errors.append("no_native_endpoints")
    if ic and ic["design_value"] != row["value"]:
        errors.append("stale_manufacturer_reference")
    if not ic.get("manufacturer_source"):
        flags.append("no_reviewed_manufacturer_link")
    if pop == "fitted" and kind != "unverified_code":
        flags.append("no_inventory_code")
    pads = set()
    sha = ""
    if not expected:
        flags.append("no_assignment")
    elif not row["footprint_path"]:
        flags.append("no_local_path")
    if row["footprint_path"]:
        path = Path(row["footprint_path"])
        if path.stem != expected.partition(":")[2] or path.suffix != ".kicad_mod":
            errors.append("library_name_differs")
        pads, sha = geometry(row["footprint_path"])
        if pins - pads:
            errors.append("missing_numbered_pads")
        if pads - pins:
            flags.append("extra_numbered_pads")
        if ic.get("nominal_pins") and len(pads) != int(ic["nominal_pins"]):
            flags.append("check_pad_count_including_ep")
    return {**row, "population": pop, "candidate_kind": kind,
            "table_candidate_kind": table_kind, **table, **ic,
            "native_value": native_value, "native_footprint": native_fp, "native_mpn": native_mpn,
            "native_dnp": native_dnp, "native_exclude_from_bom": native_excluded,
            "native_datasheet_as_written": native_doc,
            "native_pin_count": len(pins), "numbered_pad_count": len(pads) if sha else "",
            "missing_pad_numbers": " ".join(sorted(pins - pads)) if sha else "",
            "extra_pad_numbers": " ".join(sorted(pads - pins)) if sha else "",
            "geometry_sha256": sha, "conflicts": " ".join(errors), "review": " ".join(flags),
            "disposition": "UNQUALIFIED"}


# The exposed pads are additional to the nominal lead counts. Require the
# ordinary ground pins on the very same native net as both exposed pads.
RETURNS = {("U101", "47"): ("VSS_47", "power_in"),
           ("U101", "49"): ("EPAD_49", "power_in"),
           ("U1701", "2"): ("GND_2", "power_in"),
           ("U1701", "5"): ("EP_GND_5", "passive")}


def ground_returns(native, sites):
    found = {}
    if len(native.findall("./nets/net[@name='GND']")) != 1:
        raise ValueError("missing or ambiguous native GND")
    for net in native.findall("./nets/net"):
        for node in net.findall("node"):
            key = ref, pin = node.get("ref"), node.get("pin")
            if key not in RETURNS:
                continue
            role = node.get("pinfunction"), node.get("pintype")
            if key in found or net.get("name") != "GND" or role != RETURNS[key]:
                raise ValueError(f"invalid ground return {key} {role} on {net.get('name')}")
            row = sites.get(ref)
            if (not row or population(row) != "fitted" or not row["footprint_path"] or
                    pin not in geometry(row["footprint_path"])[0]):
                raise ValueError(f"missing fitted return land {key}")
            found[key] = {"function": role[0], "type": role[1], "net": net.get("name")}
    if found.keys() != RETURNS.keys():
        raise ValueError(f"missing native returns {RETURNS.keys() - found.keys()}")
    return {f"{ref}.{pin}": found[ref, pin] for ref, pin in sorted(found)}


def audit(xml):
    table_list = HERE / "tables.txt"
    tables = [ROOT / name for name in table_list.read_text().splitlines() if name]
    sources = table_index(tables)
    ic_file = HERE / "manufacturer.csv"
    docs = indexed((r.pop("ref"), r) for r in records(ic_file))
    inventory = indexed((r["reference"], r) for r in records(BOM))
    sites = {k: v for k, v in inventory.items() if population(v) != "off_board"}
    if not sites or not any(population(r) == "fitted" for r in sites.values()):
        raise ValueError("no fitted inventory")
    native = ET.parse(xml)
    if native.findtext("./design/tool") != "Eeschema 10.0.8":
        raise ValueError("expected native KiCad 10.0.8")
    components = indexed((c.get("ref"), c) for c in native.findall("./components/comp"))
    pins = defaultdict(set)
    for node in native.findall("./nets/net/node"):
        ref, pin = node.get("ref"), node.get("pin")
        if ref not in components or not pin or pin in pins[ref]:
            raise ValueError(f"invalid native endpoint {ref}.{pin}")
        pins[ref].add(pin)
    rows = [trace(sites[r], components.get(r), pins[r], sources.get(r, {}), docs.get(r, {}))
            for r in sorted(sites)]
    by_state = {}
    for state in ("fitted", "dnp", "unfitted_other"):
        group = [r for r in rows if r["population"] == state]
        by_state[state] = dict(sites=len(group),
                               candidates=Counter(r["candidate_kind"] for r in group),
                               review=Counter(k for r in group for k in r["review"].split()),
                               conflicts=Counter(k for r in group for k in r["conflicts"].split()))
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()
    summary = dict(commit=git("rev-parse", "HEAD"), tree=git("rev-parse", "HEAD^{tree}"),
                   input_sha256={str(p.relative_to(ROOT)): digest(p)
                                 for p in [BOM, ic_file, table_list, *tables]},
                   native_sha256=digest(xml), native_tool=native.findtext("./design/tool"),
                   ground_returns=ground_returns(native, sites),
                   populations=by_state, board_sites=len(rows), qualified=0,
                   production_approved=False, physical_test_performed=False,
                   excluded_off_board=sorted(inventory.keys()-sites.keys()),
                   table_only={k: sources[k] for k in sorted(sources.keys()-inventory.keys())},
                   native_only=sorted(components.keys()-inventory.keys()),
                   stale_document_refs=sorted(docs.keys()-sites.keys()),
                   missing_ic_reviews=sorted(k for k in sites if k.startswith("U") and k not in docs),
                   conflicts={r["reference"]: r["conflicts"] for r in rows if r["conflicts"]},
                   discrepancies={r["reference"]: r["review"] for r in rows if "_differs" in r["review"]})
    return rows, summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("netlist", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    rows, summary = audit(args.netlist)
    args.out.mkdir(parents=True, exist_ok=True)
    columns = dict.fromkeys(key for row in rows for key in row)
    with (args.out / "review.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(columns))
        writer.writeheader()
        writer.writerows(rows)
    (args.out / "summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")
    print(json.dumps({k: v for k, v in summary.items() if k != "input_sha256"}, indent=2))
    if any(summary[k] for k in ("native_only", "conflicts", "stale_document_refs", "missing_ic_reviews")):
        raise SystemExit("source conflict, inspect review.csv")


if __name__ == "__main__":
    main()
