"""Static checks of BB51 A/X machine instructions in paired comparison builds.

The comparison inputs are pinned by build.py. This decodes specific paths in
that exact revision, not arbitrary 8051 code. No timing tuple is approved.
"""
from copy import deepcopy
import xml.etree.ElementTree as ET

from lower import check

# Silicon Labs BB51 RM tables 15.1 and 15.2, and section 15.4.3.
# CMP0- = P0.4. CMP0+ A/B/C = P0.3/P0.1/P0.2. P1SKIP mask routes
# CEX0 and CEX1 to the selected pair of PWM and complementary outputs.
MUX = dict(A=0x12, B=0x10, C=0x11)
PWM = dict(A=0x90, B=0x92, C=0x94)  # P1 bit addresses, high-side COM follows
# Each tuple is (high-side on, low-side PWM, floating comparator source).
FORWARD = ("ACB", "ABC", "CBA", "CAB", "BAC", "BCA")
REVERSE = ("CAB", "CBA", "ABC", "ACB", "BCA", "BAC")


def transition(states, i):
    previous, state = states[i - 1], states[i]
    high, low, floating = state
    check(sorted(state) == list("ABC"), "invalid six-step assignment")
    select = bytes([0x75, 0xD5, 0xFF ^ (3 << (PWM[low] - 0x90))])
    assert_high = bytes([0xC2, PWM[high] + 1])  # CLR active-low COM
    if previous[0] != high:
        check(previous[1] == low, "both drives changed")
        switch = bytes([0xD2, PWM[previous[0]] + 1]) + assert_high + select
    else:
        check(previous[1] != low, "no drive changed")
        switch = bytes([0xC2, PWM[previous[1]]]) + select + assert_high
    # Mask interrupts, change bridge, re-enable, configure comparator, RET.
    return b"\xc2\xaf" + switch + bytes([0xD2, 0xAF, 0x75, 0x9F, MUX[floating], 0x22])


def expectations(dt, pwm):
    bits = {24: 10, 48: 9, 96: 8}[pwm]
    check(0 < dt < 256, "comparison requires nonzero dead time")
    patterns = {
        "P0_analog_and_skip": "7580ff 75f1e1 75a400 7580ff 75d4ff",
        "crossbar": "75e340 75e202",
        "run_clock": "75a710 75c110 75a700 75a903",
        "timer_PCA_CMP_setup": (
            "758851 758e01 7589aa 758c00 758d00 75c804 759104 "
            f"75d840 75d908 75f7{0x80 + bits - 8:02x} 759e07 759600 "
            "75da42 75db42 759b80 759d00"
        ),
        "DShot_INT0_INT1_P05": "75e4d5 302703 75e45d",
        "DShot_T0_telemetry_drive": "758e01 7589a2 d285 43a420",
        "DShot_T0_telemetry_float": "53a4df d285 c2a9 8f8e 7589aa",
        "CMP0_low_high_braking": "75f000 301d0e 75f040 8009 75f040 301d03 75f000",
        "read_CMP0_output": "e59b 5440 b5f00d",
        "T1_subtract_counts": f"c3 e9 94{dt:02x} fb ea 9400 fc 5005",
        "T1_write_both_channels": "89fc 8bea" if bits == 8 else "89fb 8afc 8be9 8cea",
    }
    result = {name: bytes.fromhex(value) for name, value in patterns.items()}
    for i in range(6):
        forward, reverse = transition(FORWARD, i), transition(REVERSE, i)
        # JB Flags0.2, reverse. Flags0 is at byte 0x22 in bit RAM.
        result[f"step_{i + 1}"] = bytes([0x20, 0x12, len(forward)]) + forward + reverse
    return result


def locate(rom, patterns):
    # Locate each exact, contiguous instruction sequence once below EEPROM.
    data = bytes(rom.get(i, 0) for i in range(0x3000))
    found = {}
    for name, signature in patterns.items():
        offset = data.find(signature)
        check(offset >= 0 and data.find(signature, offset + 1) < 0, f"missing or ambiguous {name}")
        check(all(i in rom for i in range(offset, offset + len(signature))), f"hole in {name}")
        found[name] = offset
    # These two forward branches end their signatures. Check the destination
    # in addition to the displacement, not just the CJNE or JNC opcode.
    for name, target in (("read_CMP0_output", b"\x20\x10\x0b"),   # JB startup
                         ("T1_subtract_counts", b"\xc3\xeb")):   # CLR C / MOV A,R3
        address = found[name] + len(patterns[name]) + patterns[name][-1]
        check(bytes(rom.get(address + i, 0) for i in range(len(target))) == target,
              f"unexpected branch target for {name}")
    starts = [found[f"step_{i + 1}"] for i in range(6)]
    check(all(b - a == len(patterns["step_1"]) for a, b in zip(starts, starts[1:])),
          "commutation block order or length changed")
    return found


def inspect_paths(rom, dt, pwm):
    patterns = expectations(dt, pwm)
    positions = locate(rom, patterns)
    controls = 0
    for name, pos in positions.items():
        # Corrupt an operand in scratch memory, never the assembler output.
        index = pos + len(patterns[name]) - 2
        bad = rom.copy()
        bad[index] ^= 1
        try:
            locate(bad, patterns)
        except ValueError as exc:
            check(str(exc) == "missing or ambiguous " + name, "unexpected control result")
            controls += 1
        else:
            raise ValueError(f"accepted mutated instruction in {name}")
    bits = {24: 10, 48: 9, 96: 8}[pwm]
    clocks = (49e6 * 0.98, 49e6, 49e6 * 1.02)
    return {
        "instruction_addresses": {k: hex(v) for k, v in positions.items()},
        "rejected_mutations": controls, "comparator_pair": "CMP0+ floating, CMP0- P0.4",
        "high_pwm_floating": {"forward": FORWARD, "reverse": REVERSE},
        "run_clock_hz_low_typ_high": clocks,
        "pwm_resolution_bits": bits,
        "centered_pwm_hz_low_typ_high": [f / (2 ** (bits + 1)) for f in clocks],
        "unclipped_compare_skew_ns_low_typ_high": [1e9 * dt / f for f in reversed(clocks)],
        "timing_qualified": False, "gate_nonoverlap_verified": False,
    }


def interfaces(tree):
    """Additional terminal and population checks after topology.audit."""
    nets = {n.get('name'): [f"{p.get('ref')}.{p.get('pin')}" for p in n.findall("node")]
            for n in tree.findall("./nets/net")}
    parts = {p.get("ref"): p for p in tree.findall("./components/comp")}
    check(len(nets) == len(tree.findall("./nets/net")), "duplicate net name")
    check(len(parts) == len(tree.findall("./components/comp")), "duplicate part declaration")
    used, optional = set(), set()

    def exact(net, *pins):
        check(sorted(nets.get(net, [])) == sorted(pins), f"{net} unexpected endpoints")
        used.update(p.split('.')[0] for p in pins)

    # Package-pin order taken from firmware/pilot015/pin-resource-allocation.csv.
    for i, fc_pin in enumerate((42, 43, 13, 19), 1):
        u, prefix = f"U70{i}", f"E{i}_"
        exact(f"DSHOT{i}", f"U101.{fc_pin}", f"R7{i}61.1")
        exact(prefix + "RX", f"R7{i}61.2", u + ".17")
        exact(prefix + "C2CK", f"TP{i}92.1", u + ".5")
        exact(prefix + "C2D", f"TP{i}93.1", u + ".6")
        exact(prefix + "VNEUT", u + ".18", f"R7{i}90.2", f"R7{i}91.1", f"C7{i}90.1")
        optional.add(f"C7{i}90")
        for k, (phase, pin) in enumerate(zip("ABC", (19, 1, 20))):
            exact(prefix + "BEMF_" + phase, f"{u}.{pin}", f"R7{i}{k}5.2",
                  f"R7{i}{k}6.1", f"C7{i}{k}1.1")
            optional.add(f"C7{i}{k}1")
    for ref in sorted(used):
        check(ref in parts, f"{ref} missing part")
        flags = {p.get("name") for p in parts[ref].findall("property")}
        if ref in optional:
            check("dnp" in flags, f"{ref} filter populated")
        else:
            check(not flags & {"dnp", "exclude_from_bom", "exclude_from_board"},
                  f"{ref} signal path unpopulated")

    # Nominal impedances and a static sensitivity example, deliberately
    # separate from the ideal-resistor corner report and transient analysis.
    k = 10 / 43
    source_ohm = 33000 * k
    differential = 0.010 + 2 * 2e-6 * source_ohm
    return {
        "dshot_U101_to_U70x_17": [42, 43, 13, 19], "filters_dnp": sorted(optional),
        "CMP_source_ohm_nominal": source_ohm,
        "CMP_input_only_tau_ns_typical": source_ohm * 2.8e-3,
        "CMP_offset_plus_opposed_leakage_V_25C": differential,
        "as_drawn_terminal_shift_V_nominal_resistors": differential / k,
        "average_study_terminal_shift_V_nominal_resistors": differential / (k * 2 / 3),
        "DShot_high_margin_V_loaded_example_only": round((3.3 - 0.4) - 0.7 * 4.2, 4),
        "valid_across_temperature": False, "electrical_qualification": False,
    }


def verify_interfaces(tree):
    result = interfaces(tree)
    mutations = {
        "duplicate net name": lambda root: root.find("nets").append(
            deepcopy(root.find("nets/net[@name='DSHOT1']"))),
        "duplicate part declaration": lambda root: root.find("components").append(
            deepcopy(root.find("components/comp[@ref='U701']"))),
        "C7190 filter populated": lambda root: root.find("components/comp[@ref='C7190']").remove(
            root.find("components/comp[@ref='C7190']/property[@name='dnp']")),
        "E2_RX unexpected endpoints": lambda root: ET.SubElement(
            root.find("nets/net[@name='E2_RX']"), "node", ref="TP999", pin="1"),
        "R7361 missing part": lambda root: root.find("components").remove(
            root.find("components/comp[@ref='R7361']")),
        "U704 signal path unpopulated": lambda root: ET.SubElement(
            root.find("components/comp[@ref='U704']"), "property", name="dnp"),
    }
    for expected, mutate in mutations.items():
        root = deepcopy(tree.getroot())
        mutate(root)
        try:
            interfaces(root)
        except ValueError as exc:
            check(str(exc) == expected, f"unexpected mutation result {exc}")
        else:
            raise ValueError(f"accepted {expected}")
    result["rejected_mutations"] = list(mutations)
    return result
