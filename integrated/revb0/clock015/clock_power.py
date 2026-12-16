#!/usr/bin/env python3
"""Issue 15. Component and timing screens only. See CLOCK-POWER.md for limits."""
import argparse
import csv
from dataclasses import dataclass
import hashlib
import json
from math import isfinite, log
from pathlib import Path


@dataclass(frozen=True)
class Buffer:
    mpn: str
    vil: float
    vih: float
    limit_ns_v: float
    cin_pf: float          # typical
    ii_ua: float           # selected datasheet test point
    ioz_ua: float          # selected datasheet test point
    tpd_ns: tuple          # min,max at 15 pF (different vendor test conditions)


# TI SCES223U sections 5.3, 5.5, 5.6 and Nexperia Rev 11 Tables 6, 7, 8.
TI = Buffer("SN74LVC1G125DCKR", .8, 2., 10., 4., 5., 10., (.6, 3.7))
AUP = Buffer("74AUP1G125GW,125", .9, 2., 200., .9, .75, .75, (1.8, 6.1))
# Nexperia Rev 11 Table 8, -40 to +125 C, 3.0 to 3.6 V.
# Each row is (CL pF, propagation min/max ns, disable max ns).
LOADS = ((5, 1.2, 4.4, 3.9), (15, 1.8, 6.1, 7.4), (30, 2.5, 8.3, 13.1))
# ST DS14791 Rev 11 Table 67. Leakage is characterised. Pin C is typical.
MCU_PF, MCU_UA = 5., 5.

# Independent transcription from ST Tables 18 to 21 and the B0 supply map.
# AF9 is NOT the right choice on PN9. GPIO outputs use open drain only.
PINS = (
    ("P13", "PA6", "CAM_PCLK", "DCMIPP_PIXCLK", 9),
    ("P11", "PA9", "CAM_D0", "DCMIPP_D0", 9),
    ("R11", "PA10", "CAM_D1", "DCMIPP_D1", 9),
    ("A8", "PC8", "CAM_D2", "DCMIPP_D2", 9),
    ("B8", "PC9", "CAM_D3", "DCMIPP_D3", 9),
    ("C14", "PB0", "CAM_D4", "DCMIPP_D4", 9),
    ("G14", "PN9", "CAM_D5", "DCMIPP_D5", 10),
    ("D15", "PB6", "CAM_D6", "DCMIPP_D6", 9),
    ("E12", "PB7", "CAM_D7", "DCMIPP_D7", 9),
    ("K1", "PF4", "CAM_HSYNC", "DCMIPP_HSYNC", 9),
    ("L14", "PB4(NJTRST)", "CAM_VSYNC", "DCMIPP_VSYNC", 9),
    ("K3", "PF5", "CAM_CLK_DISABLE", "GPIO_OD", None),
    ("L4", "PF3", "AI_TAP_DISABLE", "GPIO_OD", None),
    ("N13", "PB12", "DEC_RESET_N", "GPIO_OD", None),
    ("A14", "PE0", "DEC_PDN", "GPIO_OD", None),
    ("N15", "PB10", "DEC_SCL", "I2C2_SCL_AF4", 4),
    ("N14", "PB11", "DEC_SDA", "I2C2_SDA_AF4", 4),
)
BANKS = {"PC8": "VDDIO4", "PC9": "VDDIO4", "PN9": "VDDIO3"}
SUPPLIES = {"F12": ("VDD", "MAIN"), "G12": ("VDD", "MAIN"), "H12": ("VDD", "MAIN"),
            "D8": ("VDDIO4", "MAIN"), "K12": ("VDDIO3", "AUX"), "L12": ("VDDIO3", "AUX")}


def audit(path):
    """Match ball, name, role and net. AF numbers are requirements, not register readback."""
    with path.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    pins = {r["ball"]: r for r in rows}
    if len(rows) != 142 or len(pins) != 142:
        raise ValueError("expected 142 unique balls")
    for ball, (name, rail) in SUPPLIES.items():
        r = pins.get(ball, {})
        if (r.get("physical_pin_name"), r.get("schematic_net")) != (name, "3V3_AI_" + rail):
            raise ValueError("supply map mismatch on " + ball)
    matrix = []
    for ball, pad, net, func, af in PINS:
        r = pins.get(ball, {})
        if (r.get("physical_pin_name"), r.get("schematic_net"),
                r.get("selected_alt_function")) != (pad, net, func):
            raise ValueError("pin map mismatch on " + ball)
        if sum(x["schematic_net"] == net for x in rows) != 1:
            raise ValueError("ambiguous camera signal " + net)
        matrix.append(dict(ball=ball, pad=pad, net=net, required_af=af,
                           bank=BANKS.get(pad, "VDD"), role=func))
    return dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(), mapping=matrix)


def positive(*values):
    if not all(isfinite(v) and v > 0 for v in values):
        raise ValueError("positive finite inputs required")


def rail(v):
    if not 3.0 <= v <= 3.6:
        raise ValueError("model only covers a stable 3.0 to 3.6 V supply")


def release(part, main_v=3.3, r_kohm=10., added_pf=0., leakage=False):
    """PF5 releases OE. A fixed parasitic sink changes the resistor's asymptote."""
    rail(main_v)
    positive(r_kohm)
    if not isfinite(added_pf) or added_pf < 0:
        raise ValueError("invalid extra capacitance")
    cap = MCU_PF + part.cin_pf + added_pf
    sink_ua = MCU_UA + part.ii_ua if leakage else 0.
    top = main_v - r_kohm * sink_ua / 1000
    headroom = top - part.vih
    if headroom <= 0:
        return dict(reaches_high=False, oe_high_headroom_v=headroom,
                    slew_screen=False, release_ns=None)
    tau_ns = r_kohm * cap
    average = tau_ns * log((top-part.vil) / headroom) / (part.vih-part.vil)
    at_high = tau_ns / headroom
    return dict(reaches_high=True, oe_high_headroom_v=headroom,
                total_pf=cap, sink_ua=sink_ua, release_ns=tau_ns * log(top / headroom),
                rise_10_90_ns=tau_ns * log(9.), average_ns_v=average,
                at_vih_ns_v=at_high, cap_at_slew_limit_pf=part.limit_ns_v * headroom / r_kohm,
                slew_screen=at_high <= part.limit_ns_v)


def strap(main_v, r_kohm, load_pf, source_ua):
    """R309 discharges PA6 after the buffer has released. Assumes no internal pull."""
    rail(main_v)
    positive(r_kohm, load_pf)
    if not isfinite(source_ua) or source_ua < 0:
        raise ValueError("invalid leakage")
    floor = r_kohm * source_ua / 1000
    low = .4 * main_v - .27  # DS14791 Table 66, low-side threshold
    if floor >= low:
        return None
    return r_kohm * load_pf * log((main_v-floor) / (low-floor))


def timing(delay_min, delay_max, skew_ns=0.):
    """Independent ±skew budget. ST limits are reference values for a different bus."""
    positive(delay_min, delay_max)
    if not isfinite(skew_ns) or skew_ns < 0 or delay_min > delay_max:
        raise ValueError("invalid skew or delay interval")
    # TI TVP §4.7. 13.4 ns is a minimum plateau, hence a conservative
    # lower bound on each separation of adjacent half-amplitude crossings.
    low_min = high_min = 13.4
    source_delay, source_hold = 8., 2.
    setup, hold = 2., 3.
    return dict(falling_old_data_hold_margin_ns=source_hold-delay_max-skew_ns-hold,
                rising_setup_margin_ns=low_min+delay_min-source_delay-skew_ns-setup,
                rising_hold_margin_ns=high_min+source_hold-delay_max-skew_ns-hold)


def domains(main_v, aux_v):
    """Screen valid rails only. Treat partial rails as unresolved, never as zero."""
    if not all(isfinite(v) and v >= 0 for v in (main_v, aux_v)):
        raise ValueError("invalid supply")
    if not (3 <= main_v <= 3.6 and 3 <= aux_v <= 3.6):
        if main_v == 0 and 3 <= aux_v <= 3.6:
            return "AUX biased with MAIN absent. Block backfeed risk"
        if aux_v == 0 and 3 <= main_v <= 3.6:
            return "AUX absent. AUP permits floating A only with a valid disable"
        if main_v == aux_v == 0:
            return "Both AI rails off. Live analogue source still needs review"
        return "Ramp or unsupported rail. No logic or isolation credit"
    # Vin upper limit (DS14791 Tables 22 and 25). Do not use absolute
    # maxima as a guarantee of acceptable power-off leakage.
    return dict(aux_to_main_headroom_v=min(3.6, main_v+.3)-aux_v,
                aup_sclk_low_margin_v=AUP.vil-.22*aux_v,
                ti_sclk_low_margin_v=TI.vil-.22*aux_v,
                sclk_high_margin_v=.8*aux_v-AUP.vih)


def scenario(load_pf, pmin, pmax, tdis):
    # These tolerances and shunt loads are sensitivity inputs, not BOM guarantees.
    oe = release(AUP, main_v=3., r_kohm=10.1, added_pf=10., leakage=True)
    pa6 = strap(3., 10.1, load_pf, MCU_UA+AUP.ioz_ua)
    return dict(y_pf=load_pf, propagation_ns=[pmin, pmax], disable_ns=tdis,
                strap_discharge_ns=pa6, conditional_release_to_strap_ns=oe["release_ns"]+tdis+pa6,
                zero_skew=timing(pmin, pmax), skew_2_ns=timing(pmin, pmax, 2.),
                qualified=False)


def reset_window(elapsed_ns, pf5_released, main_valid, load_pf=15):
    """Time after a requested stop. A numerical crossing only screens a case.
    In particular, a slow OE waveform falls outside the tdis measurement.
    """
    if not isfinite(elapsed_ns) or elapsed_ns < 0:
        raise ValueError("invalid sample time")
    if not main_valid:
        return "supply outside model"
    if not pf5_released:
        return "PF5 held low, gate release unbounded"
    choices = {row[0]:row for row in LOADS}
    if load_pf not in choices:
        raise ValueError("use a tabulated load")
    row = scenario(*choices[load_pf])
    budget = row["conditional_release_to_strap_ns"]
    if elapsed_ns < budget - row["disable_ns"] - row["strap_discharge_ns"]:
        return "OE can still be low"
    if elapsed_ns < budget - row["strap_discharge_ns"]:
        return "output release pending"
    if elapsed_ns < budget:
        return "PA6 discharge pending"
    return "conditional low only, real disable and boot time unverified"


def report():
    return dict(
        hardware_approval=False, power_off_isolation_proven=False,
        timing_qualified=False, assumed_resistor_variation_percent=1.,
        oe={p.mpn:dict(nominal=release(p), stress={str(c):release(p, 3., 10.1, c, True)
                       for c in (0., 5., 10., 15., 20.)}) for p in (TI,AUP)},
        rail_states={f"{m:g}V_MAIN_{a:g}V_AUX":domains(m,a)
                     for m in (0., 1.5, 3., 3.3, 3.6) for a in (0., 1.5, 3., 3.3, 3.6)},
        sample_windows={f"{t}ns":reset_window(t, True, True)
                        for t in (0., 150., 185., 200., 350., 400., 600.)},
        held_low_case=reset_window(1e6, False, True),
        aup_outputs=[scenario(*row) for row in LOADS],
        ti_15pf_reference=timing(*TI.tpd_ns),
        r307_budget_ua={str(v):(v-1.45)*1000/100 for v in (2.3, 3., 3.3, 3.6)},
        r308_at_3v3_ideal_low_mw=3.3**2/10.,
        r309_at_3v3_high_half_time_mw=.5*3.3**2/10.)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pinmap", type=Path, required=True)
    args=parser.parse_args()
    data=report()
    data["pinmap"]=audit(args.pinmap)
    print(json.dumps(data, sort_keys=True, indent=2, allow_nan=False))


if __name__=="__main__":
    main()
