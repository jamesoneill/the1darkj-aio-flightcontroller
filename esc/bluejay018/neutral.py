"""Issues 6/17. Normalised DC crossing screen for the four existing bridges.

Counterfactual only. No motor, firmware timing, loading or waveform assumptions
are qualified here. The separate A/X audit binds the sources to the netlist.
"""
from itertools import product, permutations
from fractions import Fraction as F
from pathlib import Path
import json
import sys
import xml.etree.ElementTree as ET

from topology import audit, extract, require


def crossing(top, bottom, sources, ground, floating):
    """Solve k*x = sum(g_i*v_i)/(sum(g_i)+g_ground), for v_float=x.

    All resistances are in kOhm. DC terminal levels are fractions of VBAT.
    The floating terminal also drives one arm of the candidate reference.
    """
    k = bottom / (top + bottom)
    total = 1 / ground
    driven = feedback = F(0)
    for phase, (r, level) in sources.items():
        g = 1 / r
        total += g
        if phase == floating:
            feedback += g
        else:
            driven += g * level
    require(k * total > feedback, "singular or inverted transfer")
    return driven / (k * total - feedback)


def evaluate(high, low, floating, h=F(1), l=F(0), tolerance=F(1, 100)):
    def roots(a, b, c, d, e, f):
        existing = {"VBAT": (33 * c, F(1))}
        candidate = {high: (99 * c, h), low: (99 * d, l), floating: (99 * e, None)}
        return tuple(crossing(33 * a, 10 * b, arms, 10 * f, floating)
                     for arms in (existing, candidate))

    native, model = roots(*([F(1)] * 6))
    require(native == 1 and model == (h + l) / 2, "nominal transfer")
    endpoints = (1 - tolerance, 1 + tolerance)
    corners = [roots(*values) for values in product(endpoints, repeat=6)]
    nominal = (native, model)
    return {name: {"nominal": float(nominal[i]), "min": float(min(v[i] for v in corners)),
                   "max": float(max(v[i] for v in corners))}
            for i, name in enumerate(("as_drawn", "unconnected_average_study"))}


def report(bluejay, netlist):
    # Reject altered divider values, endpoints, source identity or comparator mux.
    mapping = audit(extract(bluejay), ET.parse(netlist))
    results = {}
    for i in range(1, 5):
        for high, low, floating in permutations("ABC"):
            result = evaluate(high, low, floating)
            require(result["as_drawn"]["min"] > F(1, 2), "unexpected crossing")
            results[f"E{i}: H={high} L={low} floating={floating}"] = result
    require(len(results) == 24, "incomplete states")
    # Non-ideal clamp witness. A fixed VBAT/2 reference also misses this one.
    shifted = evaluate("C", "A", "B", F(9, 10), F(1, 20), F(0))
    require(shifted["unconnected_average_study"]["nominal"] == 0.475,
            "moving midpoint regression")
    return {"normalisation": "terminal voltage divided by VBAT",
            "esc_mux": mapping["mapped_esc_signal_pins_per_copy"],
            "dc_only": True, "electrical_qualification": False,
            "timing_selected": False, "phase_paths": 12,
            "illustrative_independent_tolerance_fraction": 0.01,
            "states": results, "example_high_0.90_low_0.05_nominal": shifted}


if __name__ == "__main__":
    output = report(Path(sys.argv[1]), Path(sys.argv[2]))
    Path(sys.argv[3]).write_text(json.dumps(output, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"states": len(output["states"]),
                      "bounds": next(iter(output["states"].values()))}, indent=2))
