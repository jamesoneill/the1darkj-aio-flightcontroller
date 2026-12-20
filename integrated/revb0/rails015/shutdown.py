"""Nuron #3/#15. Conditional shutdown counterexamples from the canonical KiCad XML."""
import argparse
import csv
from hashlib import sha256
import json
import math
from pathlib import Path
import re
import sys
from xml.etree import ElementTree as ET

from trace import INVENTORY, need

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "retention037"))
from retention_screen import screen

# Complete memberships. Hidden extra drivers or loads change the result.
SIGNALS = {
    "DEC_XTAL1": "C318.1 R318.1 U303.5 Y301.1",
    "DEC_XTAL2": "C319.1 R318.2 U303.6 Y301.2",
    "AI_BOOT0": "R1301.1 U1301.B2", "AI_NRST": "U1301.C2",
    "AI_SWCLK": "U1301.R8", "AI_SWDIO": "U1301.R9", "AI_PWR_ON_OUT": "U1301.D2",
    "AI_UART_ISO_EN": "R1401.1 U1401.6",
    "FC_AI_RX": "R1402.1 U101.22 U1401.4", "FC_AI_TX": "U101.21 U1401.5",
    "N657_UART_RX": "R1403.1 U1301.B9 U1401.8", "N657_UART_TX": "U1301.B14 U1401.1",
    "FLASH_nCS": "R324.1 U1301.D14 U321.1", "FLASH_CLK": "U1301.G15 U321.6",
    "FLASH_IO0": "U1301.H15 U321.5", "FLASH_IO1": "U1301.K15 U321.2",
    "FLASH_IO2": "R325.1 U1301.E14 U321.3", "FLASH_IO3": "R326.1 U1301.F15 U321.7",
    "AI_AUX18_DISCHARGE_DRAIN": "Q2801.3 R2801.2",
    "AI_AUX33_DISCHARGE_DRAIN": "Q2802.3 R2802.2",
    "AI_AUX18_DISCHARGE_EN": "Q2801.1 R2803.1 U2902.4",
    "AI_AUX33_DISCHARGE_EN": "Q2802.1 R2804.1 U2903.4",
    "/25-AI-CONTROL-RESERVOIR/CTRL_DIODE_IN": "C2601.1 R2602.2 U2601.1",
    "/25-AI-CONTROL-RESERVOIR/CTRL_LIMIT_MID": "R2601.2 R2602.1",
    "AI_CONTROL_VIN": ("C2501.1 C2602.1 C2603.1 C2701.1 C2901.1 C2902.1 C2903.1 R2503.1 R2504.1 "
                       "R2701.1 U2501.5 U2601.3 U2601.6 U2701.3 U2701.5 U2701.6 U2901.5 U2902.5 U2903.5"),
    "AI_AUX18_ABOVE_RAW": "R2503.2 U2501.1",
    "AI_AUX33_BELOW_RAW": "R2504.2 U2501.6",
    "AI_CONTROL_VALID_RAW": "R2701.2 U2701.1 U2901.6",
    "/28-AI-DISCHARGE-VETO/AI_DISCHARGE_QUALIFIED_LOCAL": "U2901.4 U2902.1 U2903.1",
    "AI_DISCHARGE_REQUEST": "R2901.1 U2901.3",
    "AI_AUX_ENABLE_FROM_SEQUENCER": "R323.1 U2902.6 U320.1",
    "AI_AUX33_EN": "R2301.1 U2301.3 U2903.6",
}
POWER = {
    "GND": "C318.2 C319.2 U1401.2 R1401.2 R1301.2 U321.4 Q2801.2 Q2802.2 R2803.2 R2804.2 "
           "C2601.2 R2901.2 U2901.1 U2902.3 U2903.3",
    "VBAT": "R2601.1",
    "+3V3_FC": "R1402.2 U1401.3", "3V3_AI_MAIN": "R1403.2 U1401.7",
    "1V8_AI_AUX": "R2801.1",
    "3V3_AI_AUX": "R2802.1 R324.2 R325.2 R326.2 U321.8 U1301.K12 U1301.L12",
}
VALUES = {
    "Y301": "14.31818MHz TOTAL +/-50ppm", "R318": "100k",
    "C318": "LOAD_C1 TBD", "C319": "LOAD_C2 TBD",
    "U321": "W25Q256JVEIQ PROTOTYPE ONLY", "U1401": "TXU0202DCUR",
    "U1301": "STM32N657Z0H3Q", "R1301": "10k 1% / BOOT0 default low",
    "R2801": "33R 1% 0.25W", "R2802": "68R 1% 0.25W",
    **dict.fromkeys("R324 R325 R326".split(), "10k"),
    **dict.fromkeys("R1401 R1402 R1403".split(), "47k"),
    **dict.fromkeys("Q2801 Q2802".split(), "DMN3200U-7"),
    **dict.fromkeys("R2803 R2804".split(), "10k 1%"),
    **dict.fromkeys("R2601 R2602".split(), "220R 1%"),
    **dict.fromkeys("R2503 R2504 R2701".split(), "100k 1%"),
    "R2901": "100k 1% request pull-down", "C2601": "1uF 10V X5R",
    "U2501": "TLV6700DDCR", "U2701": "TPS3808G25DBVR", "U2601": "LM66100DCKR",
    **dict.fromkeys("U2901 U2902 U2903".split(), "74LVC1G97GW"),
    **dict.fromkeys("C3001 C3002".split(), "470uF 6.3V polymer"),
    **dict.fromkeys("C2602 C2603".split(), "22uF 10V X5R"),
}
# Freeze individual reference sets to detect a detached return, a new capacitor or a moved bank.
BANKS = {
    "1V8_AI_AUX": "C1312 C1313 C1314 C1319 C309 C321 C322",
    "3V3_AI_AUX": "C1317 C1320 C308 C314 C324 C325",
    "AI_1V8_PMU_FILTERED": "C1328", "AI_1V8_ANALOG": "C1321",
    "1V8_DEC_ANA": "C311 C317", "1V8_DEC_PLL": "C310 C316",
}


def indexed(items, reference):
    rows = {}
    for item in items:
        ref = reference(item)
        need(ref and ref not in rows, f"missing or duplicate reference {ref}")
        rows[ref] = item
    return rows


def audit(root, inventory):
    nets = {}
    pins = {}
    for net in root.findall("./nets/net"):
        name = net.get("name")
        need(name not in nets, f"duplicate net {name}")
        nets[name] = set()
        for node in net.findall("node"):
            pin = node.get("ref") + "." + node.get("pin")
            need(pin not in pins, f"duplicate terminal {pin}")
            nets[name].add(pin)
            pins[pin] = name
    for name, expected in SIGNALS.items():
        need(nets.get(name) == set(expected.split()), f"{name} changed: {nets.get(name)}")
    for name, members in POWER.items():
        need(set(members.split()) <= nets.get(name, set()), f"{name} supply or bias")
    comps = indexed(root.findall("./components/comp"), lambda c: c.get("ref"))

    def fitted(ref):
        need(ref in inventory and ref in comps, ref)
        part, row = comps[ref], inventory[ref]
        excluded = {"dnp", "exclude_from_board", "exclude_from_bom"}
        need(not any(p.get("name") in excluded for p in part.findall("property"))
             and row["dnp"] == "0"
             and row["fitted_per_board"] == "1" and row["on_board"] == "1", f"{ref} fit")
        need(part.findtext("value") == row["value"] == VALUES.get(ref, row["value"]),
             f"{ref} value")
        return row["value"]

    for ref in VALUES:
        fitted(ref)
    banks = {}
    for rail in [*BANKS, "AI_CONTROL_VIN", "AI_PRIMARY_VIN", "AI_1V8_SMPS_INPUT",
                 "AI_CORE", "1V8_AI_AON", "3V3_AI_MAIN"]:
        caps = {}
        for pin in sorted(nets[rail]):
            ref, pad = pin.split(".", 1)
            if not re.fullmatch(r"C\d+", ref):
                continue
            need(pad in ("1", "2"), pin)
            other = ref + (".2" if pad == "1" else ".1")
            need(other in pins, f"unassigned return {other}")
            if pins[other] != "GND":
                continue  # feedback and coupling capacitors are not bulk decoupling
            match = re.match(r"(\d+(?:\.\d+)?)([pnu])F\b", fitted(ref))
            need(match, f"{ref} capacitance")
            caps[ref] = float(match[1]) * {"p": 1e-6, "n": 1e-3, "u": 1}[match[2]]
        if rail in BANKS:
            need(set(caps) == set(BANKS[rail].split()), f"{rail} bank changed: {caps}")
        banks[rail] = {"direct_uF": caps, "nominal_uF": math.fsum(caps.values())}
    for rail, pair in [("AI_CONTROL_VIN", "C2602 C2603"), ("AI_PRIMARY_VIN", "C3001 C3002")]:
        need(set(pair.split()) <= banks[rail]["direct_uF"].keys(), rail + " reservoir")
    return banks


def decay_us(uF, ohm, start, stop, mA):
    """Solve C dV/dt = Iinjected - V/R. None means threshold unreachable."""
    need(all(math.isfinite(x) for x in (uF, ohm, start, stop, mA))
         and uF > 0 and ohm > 0 and start > stop > 0 and mA >= 0, "invalid RC")
    floor = mA * ohm / 1000
    if floor >= stop:
        return None
    return ohm * uF * math.log((start - floor) / (stop - floor))


def margins(hold, decay):
    return {str(delay): None if decay is None else hold - delay - decay
            for delay in (0, 10, 50, 100)}


def control_load_line(vbat, mode, low_pullups, high_gate_outputs, downstream_uF, other_uA=50):
    """A conditional ideal-diode/load-line screen, holding the output states fixed."""
    # Upper resistive demand at the threshold, using ideal full-swing outputs.
    conductance = low_pullups / 99000 + high_gate_outputs / 9900
    series = 2 * 220 * 1.01
    rise = 2.42407375
    early_fall = 2.36495
    other_A = other_uA * 1e-6
    rth = 1 / (1/series + conductance)
    final = (vbat/series - other_A) * rth
    # C2601, 1 uF before the diode, charges with the downstream bank only
    # in this ideal shorted-diode startup model. It cannot fund isolation.
    result = dict(vbat_V=vbat, sunk_100k=low_pullups, sourced_10k=high_gate_outputs,
                  available_other_uA_at_rise=1e6*((vbat-rise)/series-conductance*rise),
                  assumed_other_uA=other_uA, equilibrium_V=final)
    if mode == "cold_reset_aux_below":
        result["cold_rise_ms"] = (-rth * (downstream_uF + 1) / 1000 * math.log1p(-rise/final)
                                  if final > rise else None)
    else:
        from_v = 2.8  # hypothetical already charged output when VBAT is lost
        result["isolated_2V8_to_early_fall_ms"] = downstream_uF / (1000*conductance) * math.log(
            (other_A + conductance*from_v) / (other_A + conductance*early_fall))
    return result


def evaluate(banks):
    hold = 1e6 * screen(3.0, 2.8, 1.0)
    rc = []
    for rail, r, start in [("1V8_AI_AUX", 33, 1.98), ("3V3_AI_AUX", 68, 3.6)]:
        ohm = r * 1.01 + 0.2
        for scale in (0.8, 1.0, 1.2):
            cap = banks[rail]["nominal_uF"] * scale
            for stop in (0.6, 0.387):
                for mA in (0, 1, 10, 20):
                    t = decay_us(cap, ohm, start, stop, mA)
                    rc.append(dict(rail=rail, scale=scale, uF=cap, start_V=start, stop_V=stop,
                                   ohm=ohm, injection_mA=mA, unreachable_from_mA=1000*stop/ohm,
                                   decay_us=t, margin_us_by_delay_us=margins(hold, t)))
    control = []
    for vbat in (3.0, 3.2, 4.2):
        for mA in (0.5, 1, 1.25, 1.5, 2, 3):
            v = vbat - 440 * 1.01 * mA / 1000
            # Zero diode loss, steady preload. At loss, isolated and constant current.
            fall = max(0, v - 2.36495) * 44 * 0.8 * 1000 / mA
            control.append(dict(vbat_V=vbat, mA=mA, best_start_V=v,
                                rise_margin_V=v-2.42407375, to_early_fall_us=fall))
    # Arithmetic reconstruction only. The derivative's 6.8 ohm resistor is absent
    # from canonical R2801. Do not combine this sensitivity with the direct banks.
    trial = decay_us(44, 6.8 * 1.01 + 0.2, 1.8, 0.387, 0)
    return dict(hold_us=hold, historical_478us_margin_us_by_delay_us=margins(hold, 478),
                separate_6R8_example_us=trial, separate_6R8_margin_us=margins(hold, trial),
                direct_RC=rc, CTRL=control,
                CTRL_load_line={mode:[control_load_line(vbat, mode, sinks, high, banks["AI_CONTROL_VIN"]["nominal_uF"])
                                      for vbat in (2.5, 3.0, 4.2)]
                                for mode, sinks, high in [
                                    ("cold_reset_aux_below",2,0), ("idle_valid_aux_below",1,0),
                                    ("discharge_valid_both_aux_above",1,2),
                                    ("discharge_valid_aux18_below_aux33_above",2,2)]},
                banks=banks, signals=SIGNALS, bias_and_supply=POWER,
                release=False, power_authorized=False)


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("xml", type=Path)
    xml = args.parse_args().xml
    with INVENTORY.open(newline="") as fp:
        rows = indexed(csv.DictReader(fp), lambda row: row["reference"])
    report = evaluate(audit(ET.parse(xml).getroot(), rows))
    report["sha256"] = {p.name: sha256(p.read_bytes()).hexdigest() for p in (xml, INVENTORY)}
    report["unreachable"] = "null decay and margin mean no finite time in the stated model"
    print(json.dumps(report, indent=2, allow_nan=False))
