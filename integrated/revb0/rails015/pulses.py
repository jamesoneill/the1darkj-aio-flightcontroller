"""#15 isolated clock derivative. Preserve the original inhibited circuit and every unrelated pin."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
import math
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sequence015"))
from check import check, logic, read, reject_previous_reset
from generate import compose, PARTS, G, T, K

LOCAL = "/30-AI-SEQUENCER/"
CLOCKS = (("U3109", "HOLD", "3143", "R3111", "C3155"),
          ("U3114", "ARM", "3144", "R3109", "C3154"))


def derivative():
    parts = dict(PARTS)
    for ff, net, suffix, resistor, cap in CLOCKS:
        kind, value, mpn, pins = parts[ff]
        rc, cp = net + "_DELAY_LOCAL", net + "_CP_LOCAL"
        check(pins[0] == rc and parts[resistor][3][1] == rc
              and parts[cap][3] == [rc, G], "delay chain changed")
        check("U"+suffix not in parts and "C"+suffix not in parts, "occupied references")
        parts[ff] = kind, value, mpn, [cp, *pins[1:]]
        # U3143/4 Y = C ? A : B. A = CTRL, B = GND. Retain the RC delay at C.
        parts["U"+suffix] = K, K, K+",125", [G, G, T, cp, T, rc]
        parts["C"+suffix] = (*parts["C3102"][:3], [T, G])
    check(len(parts) == 104, "site count")
    return parts


def sites(components):
    return {ref: (c.findtext("value"), c.findtext("footprint"),
                  c.find("property[@name='dnp']") is not None,
                  tuple(sorted((p.get("name"), p.get("value")) for p in c.findall("property"))))
            for ref, c in components.items()}


def compare(before, after, old, new):
    expected, devices = dict(before), dict(old)
    check(old["R3101"][2] and new["R3101"][2], "inhibit fitted")
    for ff, net, suffix, resistor, cap in CLOCKS:
        rc, cp = LOCAL + net + "_DELAY_LOCAL", LOCAL + net + "_CP_LOCAL"
        check(before[ff+".1"] == (rc, "input") and before[ff+".8"][0] == T
              and before[resistor+".2"][0] == before[cap+".1"][0] == rc
              and before[cap+".2"][0] == G, ff + " original RC")
        check(old[resistor][0] == "10k 1%" and old[cap][0] == "1nF 50V C0G"
              and old[ff][0] == "74LVC1G74DC", ff + " timing inputs")
        expected[ff+".1"] = (cp, "input")
        for p, pair in enumerate([(G, "input"), (G, "power_in"), (T, "input"),
                                  (cp, "output"), (T, "power_in"), (rc, "input")], 1):
            expected[f"U{suffix}.{p}"] = pair
        expected["C"+suffix+".1"] = (T, "passive")
        expected["C"+suffix+".2"] = (G, "passive")
        for kind in ("U", "C"):
            devices[kind+suffix] = old[kind+"3102"]
    check(devices == new, "unexpected part, footprint, candidate or population")
    check(expected == after, "unexpected pin delta")


def pulse_margins(v, rd_low, recovery, cp_low, cp_high, setup, hold):
    """Latch-pin windows in ns. Only the 3.0–3.6 V test row is considered."""
    actual = (rd_low, recovery, cp_low, cp_high, setup, hold)
    check(all(math.isfinite(x) for x in (v, *actual)), "nonfinite timing")
    if not 3.0 <= v <= 3.6:
        return None
    return {name: x - required for name, x, required in zip(
        ("rd_low", "recovery", "cp_low", "cp_high", "setup", "hold"),
        actual, (2.7, 1.2, 2.7, 2.7, 1.3, 1.0))}


def windows():
    # Sensitivities from the #28 RC input. An ideal step drives a passive network.
    # 0.8V and 2.0V are guaranteed digital limits, not Schmitt trip voltages.
    cases = []
    for v in (3.0, 3.3, 3.6):
        for r in (9900, 10000, 10100):
            for nf in (0.9, 1.0, 1.1):
                tau_ns = r * nf
                rise = tau_ns * math.log((v - 0.8)/(v - 2.0))/1.2
                fall = tau_ns * math.log(2.0/0.8)/1.2
                cases.append(dict(v=v, ohm=r, nF=nf, rise_ns_per_V=rise,
                                  fall_ns_per_V=fall, low_from_full_ns=tau_ns*math.log(v/0.8),
                                  high_from_zero_ns=tau_ns*math.log(v/(v-2.0))))
    check(all(min(row["rise_ns_per_V"], row["fall_ns_per_V"]) > 10 for row in cases),
          "re-evaluate slow input conclusion")
    # Hypothetical events at a latch pin. No inference from settled Boolean states.
    ideal = [3.3, 2.7, 1.2, 2.7, 2.7, 1.3, 1.0]
    check(all(m == 0 for m in pulse_margins(*ideal).values()), "window boundary")
    for i in range(1, len(ideal)):
        bad = list(ideal)
        bad[i] -= 0.01
        check(min(pulse_margins(*bad).values()) < 0, "missed short window")
    events = {"early_HOLD_release": pulse_margins(3.3, 2, 5, 8, 8, 5, 5),
              "coincident_request": pulse_margins(3.3, 10, 0, 8, 8, 5, 5),
              "CTRL_brownout": pulse_margins(2.4, 10, 5, 8, 8, 5, 5)}
    check(events["early_HOLD_release"]["rd_low"] < 0
          and events["coincident_request"]["recovery"] < 0
          and events["CTRL_brownout"] is None, "unsafe timing classification")
    return dict(study_RC=cases, hypothetical_latch_pin_margins_ns=events,
                derivative_output_slew_verified=False, timing_closed=False,
                R3101_DNP=True, power_authorized=False)


def verify(directory):
    before, old = read(directory/"study.xml")
    after, new = read(directory/"buffered.xml")
    old, new = sites(old), sites(new)
    compare(before, after, old, new)
    delta = [key for key in after if before.get(key) != after[key]]
    check(len(delta) == 18, "unexpected count")
    for key in delta:
        try:
            compare(before, {**after, key: ("wrong", "input")}, old, new)
        except ValueError:
            continue
        raise AssertionError(key)
    def findings(name):
        report = json.loads((directory/(name+".json")).read_bytes())
        rows = Counter((sheet["path"], v["severity"], v["type"], v["description"],
                        tuple(i["uuid"] for i in v["items"]))
                       for sheet in report["sheets"] for v in sheet["violations"])
        return rows, report["ignored_checks"]
    check(findings("study") == findings("buffered"), "ERC changes require review")
    logic(after)
    reject_previous_reset(after)
    result = windows()
    result["sha256"] = {p.name: sha256(p.read_bytes()).hexdigest()
                        for p in (directory/"study.xml", directory/"buffered.xml")}
    (directory/"windows.json").write_text(json.dumps(result, indent=2, allow_nan=False)+"\n")
    print("Inhibited clock comparison: 2 CP changes, 16 added pins, 18 mutations rejected.",
          "All ERC findings and ignores preserved.")
    print("Minimum modeled original rise ns/V", min(x["rise_ns_per_V"] for x in result["study_RC"]))
    print("Illustrative margins ns", result["hypothetical_latch_pin_margins_ns"])
    print("R3101 DNP. Buffer output slew unverified. Timing remains open.")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("generate", "verify"))
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    if args.mode == "generate":
        compose(args.directory.resolve()/"buffered", derivative())
    else:
        verify(args.directory)
