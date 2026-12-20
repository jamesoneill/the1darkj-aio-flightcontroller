"""Trace canonical pilot/AI crossings in a fresh KiCad XML export (#15, #18).

The checks preserve both the fitted paths and known missing controls. A new
driver or a changed domain requires review, not a silent extension of this audit.
"""
import csv
from hashlib import sha256
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'firmware/targets'))
import wiring

INVENTORY = ROOT / 'manufacturing/b0-component-inventory-DRAFT.csv'

# Require exact node sets. wiring also checks camera, VTX, BOOT0 and PA6,
# the 142 N657 pins, the camera bus and the split PB8/boost-enable nets.
SIGNALS = {
    **wiring.SIGNALS,
    'FC_ELRS_TX': 'U101.30 U1003.25 J1006.1',
    'FC_ELRS_RX': 'U101.31 U1003.26 J1005.1',
    'FC_AI_TX': 'U101.21 U1401.5',
    'FC_AI_RX': 'U101.22 R1402.1 U1401.4',
    'N657_UART_RX': 'U1301.B9 R1403.1 U1401.8',
    'N657_UART_TX': 'U1301.B14 U1401.1',
    'AI_UART_ISO_EN': 'R1401.1 U1401.6',
    'AI_EN': 'U101.20 R104.1',
    'FC_BOOT0': 'R103.1 TP106.1 U101.44',
    'FC_NRST': 'C110.1 J1202.3 R102.2 TP103.1 U101.7',
    'VTX_CTRL': 'U101.40 J902.4',
    'AI_SWDIO': 'U1301.R9',
    'AI_SWCLK': 'U1301.R8',
    'AI_PWR_ON_OUT': 'U1301.D2',
    'AI_CHARGE_REQUEST': 'R2404.1 U2402.1 U2403.1',
    'AI_RESERVOIR_EN': 'R2202.1 U2201.3 U2403.4',
    'AI_MAIN_EN': 'R1604.1 U1601.1',
    'AI_AUX33_EN': 'R2301.1 U2301.3 U2903.6',
    'AI_AUX_ENABLE_FROM_SEQUENCER': 'R323.1 U2902.6 U320.1',
    'AI_SMPS_EN': 'R1501.1 U1501.1',
    'AI_AON_EN': 'R1701.1 U1701.3',
    'AI_DISCHARGE_REQUEST': 'R2901.1 U2901.3',
    'FLASH_nCS': 'R324.1 U1301.D14 U321.1',
    'FLASH_CLK': 'U1301.G15 U321.6',
    'FLASH_IO0': 'U1301.H15 U321.5',
    'FLASH_IO1': 'U1301.K15 U321.2',
    'FLASH_IO2': 'U1301.E14 U321.3 R325.1',
    'FLASH_IO3': 'U1301.F15 U321.7 R326.1',
}

UNDRIVEN = ('AI_CHARGE_REQUEST', 'AI_DISCHARGE_REQUEST', 'AI_MAIN_EN', 'AI_AON_EN',
            'AI_AUX_ENABLE_FROM_SEQUENCER', 'AI_AUX33_EN', 'AI_SMPS_EN', 'AI_UART_ISO_EN')

AI_VBAT = set(('C2201.1 C2402.1 C2403.1 C2404.1 R2101.1 R2401.1 R2403.1 R2601.1 '
               'U2201.1 U2401.3 U2401.6 U2402.2 U2402.7 U2402.8 U2403.5').split())
RAILS = {
    'VBAT': 'R801.2 U610.1 U610.10 U670.1 U670.10 U620.3 L620.1 R622.1',
    '+3V3_ELRS': ('U670.6 U1002.11 U1002.15 U1003.1 U1003.11 U1003.17 U1003.29 '
                  'U1003.3 U1003.30 U1003.32 U1003.4 U1006.19 U1006.20 U1006.21 U1006.22'),
    '+3V3_FC': 'U610.6 U101.1 U101.24 U101.36 U101.48 R102.1 C1401.1 R1402.2 U1401.3 FB630.1',
    '+5V_VIDEO_RAW': 'U620.6 FB620.1',
    '+5V_VIDEO': 'FB620.2 R905.1 J902.1',
    '3V3_VIDEO': 'FB630.2 U301.4 C312.1 C315.1',
    'AI_PRIMARY_VIN': 'U2001.6 U1601.10 U320.7 U1501.6 U1701.1',
    'AI_CONTROL_VIN': 'U2601.6 U2901.5 U2902.5 U2903.5',
    '3V3_AI_MAIN': 'U1601.6 U2301.1 U1401.7 R1403.2 C1402.1 U1301.F12 U1301.D8 U304.5 R308.2',
    '3V3_AI_AUX': ('U2301.6 U302.9 U303.10 U321.8 U1301.K12 U1301.L12 '
                   'R307.2 R310.2 R311.2 R312.2 R313.2 R324.2 R325.2 R326.2'),
    '1V8_AI_AUX': 'L320.2 U303.20 R316.1 R317.1 U1301.D4',
    '1V8_AI_AON': 'U1701.5 U1301.A1 U1301.E4',
    'GND': ('U610.2 U670.2 U620.4 U101.8 U1003.33 U301.5 U302.1 U302.3 U302.5 '
            'U1401.2 U321.4 J901.2 J902.2 R103.2 R104.2 R105.2 R1401.2 C1401.2 '
            'C1402.2 R301.2 R303.2 R306.2 R309.2 R314.2 R323.2 R1301.2 R1501.2 '
            'R1604.2 R1701.2 R2202.2 R2301.2 R2404.2 R2901.2'),
}

VALUES = {
    **wiring.DECODER, 'U1401': 'TXU0202DCUR', 'R1401': '47k', 'R1402': '47k', 'R1403': '47k',
    'U101': 'AT32F435CGU7', 'U1003': 'ESP8285', 'U1002': 'SX1281', 'U1006': 'SE2431L',
    'U610': 'TPS63802DLAR', 'U670': 'TPS63802DLAR', 'U620': 'TPS61023DRLR',
    'R622': '100k EN pullup; VIDEO ON default', 'R104': '100k', 'R105': '100k',
    'U321': 'W25Q256JVEIQ PROTOTYPE ONLY', 'R324': '10k', 'R325': '10k', 'R326': '10k',
    'U2901': '74LVC1G97GW', 'U2902': '74LVC1G97GW', 'U2903': '74LVC1G97GW',
    'U2402': '74LVC1G74DC', 'U2403': '74LVC1G08GW', 'U2201': 'TPS2553DBVR',
    'U1501': 'TPS6282618DMQR', 'U1601': 'TPS63802DLAR', 'U1701': 'LP5907MFX-1.8/NOPB',
    'U2301': 'TPS22918DBVR', 'U320': 'TPS62823DLCR', 'R2202': '10k 1% EN pull-down',
    'R323': '470k', 'R1604': '100k EN pull-down', 'R2301': '100k 1%', 'R1501': '100k 1%',
    'R1701': '100k 1%', 'R2404': '10k 1% request pull-down', 'R2901': '100k 1% request pull-down',
}
# Give U1401 its own domain. C1401/R1401/R1402 belong to its FC side.
PILOT_TAP = set('C301 C302 C312 C315 R301 R302 R303 R304 U301'.split())
PILOT_UART = {'C1401', 'R1401', 'R1402'}
CROSSINGS = {
    'VBAT': {'pilot', 'ai'}, 'GND': {'pilot', 'ai', 'bridge'},
    'AI_BUFFER_SOURCE': {'pilot', 'ai'},
    **{name: {'bridge', 'pilot'} for name in ('+3V3_FC', 'AI_UART_ISO_EN', 'FC_AI_RX', 'FC_AI_TX')},
    **{name: {'bridge', 'ai'} for name in ('3V3_AI_MAIN', 'N657_UART_RX', 'N657_UART_TX')},
}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def domains(tree, rows):
    by_ref = {r['reference']: r for r in rows}
    need(len(by_ref) == len(rows), 'duplicate inventory reference')
    parts = {c.get('ref'): c for c in tree.findall('./components/comp')}
    need(set(parts) == {r for r in by_ref if not r.startswith('#FLG')}, 'inventory mismatch')
    result = {}
    for ref, part in parts.items():
        row = by_ref[ref]
        names = [p.get('value') for p in part.findall("property[@name='Sheetfile']")]
        need(names == ['sheets/' + row['sheet']], 'sheet mismatch ' + ref)
        sheet = int(row['sheet'][:2])
        need(1 <= sheet <= 29, 'unknown sheet ' + ref)
        if ref == 'U1401':
            result[ref] = 'bridge'
        elif sheet == 5:
            result[ref] = 'pilot' if ref in PILOT_TAP else 'ai'
        elif sheet == 14:
            result[ref] = 'pilot' if ref in PILOT_UART else 'ai'
        else:
            result[ref] = 'ai' if sheet == 6 or sheet >= 13 else 'pilot'
    for ref in set(VALUES) | set(wiring.DNP):
        part, row = parts[ref], by_ref[ref]
        expected = ref in wiring.DNP
        need(row['dnp'] == str(int(expected)) and row['fitted_per_board'] == str(int(not expected))
             and row['on_board'] == '1', 'inventory population ' + ref)
        need(part.findtext('value') == row['value'] == VALUES.get(ref, row['value']), 'value ' + ref)
        for flag in ('dnp', 'exclude_from_bom'):
            need(len(part.findall(f"property[@name='{flag}']")) == int(expected), 'XML fit ' + ref)
        need(part.find("property[@name='exclude_from_board']") is None, 'excluded ' + ref)
    return result


def trace(tree, rows):
    need(tree.findtext('./design/tool') == 'Eeschema 10.0.8', 'unexpected KiCad version')
    wiring.check_groups(tree)
    domain = domains(tree, rows)
    groups, pins, mixed = {}, {}, {}
    for net in tree.findall('./nets/net'):
        name = net.get('name')
        nodes = net.findall('node')
        need(nodes, 'empty net ' + name)
        groups[name] = {wiring.key(n) for n in nodes}
        sides = {}
        for node in nodes:
            pin = wiring.key(node)
            pins[pin] = node
            sides.setdefault(domain[node.get('ref')], []).append(pin)
        if len(sides) > 1:
            mixed[name] = {k: sorted(v) for k, v in sides.items()}
    for name, endpoints in SIGNALS.items():
        need(groups.get(name) == set(endpoints.split()), 'signal ' + name)
    for name, endpoints in RAILS.items():
        need(set(endpoints.split()) <= groups.get(name, set()), 'rail ' + name)
    need({n: set(x) for n, x in mixed.items()} == CROSSINGS,
         'review crossing set ' + str(sorted(set(mixed) ^ set(CROSSINGS))))
    need(set(mixed['VBAT']['ai']) == AI_VBAT, 'unexpected battery tap')
    for name in UNDRIVEN:
        for pin in groups[name]:
            expected = 'passive' if pin.startswith('R') else 'input'
            need(pins[pin].get('pintype') == expected, 'unexpected driver on ' + name)
    for pin, kind in {'R2202.1': 'passive', 'U2201.3': 'input', 'U2403.4': 'output',
                      'U101.20': 'bidirectional', 'R104.1': 'passive'}.items():
        need(pins[pin].get('pintype') == kind, 'control role ' + pin)
    for i, (function, kind) in enumerate(zip(
            'B2 GND VCCA A2Y A1 OE VCCB B1Y'.split(),
            'input power_in power_in output input input power_in output'.split()), 1):
        p = pins[f'U1401.{i}']
        need((p.get('pinfunction'), p.get('pintype')) == (f'{function}_{i}', kind), 'translator pin role')
    for p, expected in {'U101.20': 'PB2/BOOT1_20', 'U101.30': 'PA9_30', 'U101.31': 'PA10_31', 'U101.21': 'PB10_21',
                        'U101.22': 'PB11_22', 'U1003.25': 'U0RXD_25', 'U1003.26': 'U0TXD_26',
                        'U302.11': 'COM1_11', 'U302.10': 'NC1_10', 'U301.7': 'CH2_OUT_7',
                        'U301.8': 'CH1_OUT_8'}.items():
        need(pins[p].get('pinfunction') == expected, 'pin function ' + p)
    return {'component_count': len(domain), 'endpoint_count': len(pins),
            'crossings': mixed, 'undriven_controls': UNDRIVEN,
            'signal_groups': {k: sorted(groups[k]) for k in SIGNALS},
            'supply_and_return_anchors': {k: v.split() for k, v in RAILS.items()}}


# Direction is "driven (or pulled) from" to "can reach". This is a
# conservative exposure scan, not a claim that a clamp will conduct.
PULLS = {
    'DEC_SCL': ('R312', 2200), 'DEC_SDA': ('R313', 2200),
    'DEC_RESET_N': ('R310', 10000), 'DEC_PDN': ('R311', 10000),
    'AI_TAP_DISABLE': ('R307', 100000),
}
POWER = ('+3V3_FC', '3V3_AI_MAIN', '3V3_AI_AUX', '1V8_AI_AUX')
FC, MAIN, AUX, AUX18 = POWER


def exposure(live):
    """Evaluate each steady-state rail combination including fault states."""
    hazards = []
    if FC in live and AUX not in live:
        hazards.append('live U301 output at U302.11 while the mux is unpowered')
    if (FC in live) != (MAIN in live):
        hazards.append('U1401 unequal supplies, check both UART directions and RX pull-ups')
    if AUX in live and MAIN not in live:
        hazards.append('five AUX pull-ups can feed MAIN-domain pads')
        hazards.append('decoder outputs can reach unpowered U304 and MCU inputs')
    if MAIN in live and AUX not in live:
        hazards.append('PF5 held low enables U304 with decoder SCLK undefined')
        hazards.append('MAIN GPIO drive or internal pulls may feed unpowered AUX controls')
    if (AUX in live) != (AUX18 in live):
        hazards.append('decoder I/O and analogue/core supplies disagree')
    return {'energised': [r for r in POWER if r in live], 'review': hazards}


def screens():
    from itertools import product
    cases = [exposure({rail for rail, on in zip(POWER, bits) if on})
             for bits in product((False, True), repeat=len(POWER))]
    # R302 feeds fitted R303. R901 makes a VTX input parallel to R303.
    loads = []
    for external in (None, 75):
        shunt = 75 if external is None else 1 / (1 / 75 + 1 / external)
        loads.append({'assumed_vtx_ohm': external, 'pilot_shunt_ohm': shunt,
                      'U301_8_load_ohm': 75 + shunt, 'pilot_to_buffer_ratio': shunt / (75 + shunt)})
    sinks = {net: {'via': ref, 'zero_volt_sink_uA': round(3.3e6 / ohms, 3)}
             for net, (ref, ohms) in PULLS.items()}
    return {
        'binary_supply_screens': cases,
        'pulls_at_assumed_AUX_3V3': sinks,
        'both_bus_lines_held_low_mA': (sinks['DEC_SCL']['zero_volt_sink_uA']
                                        + sinks['DEC_SDA']['zero_volt_sink_uA']) / 1000,
        'ideal_pilot_load_cases': loads,
        'unresolved': {
            'startup': 'AI_EN stops at R104. AI_NRST has no external supervisor. Verify BOOT0 and PA6/BOOT1.',
            'uart': 'R1401 holds OE low. No fitted authority driver. Intermediate rail isolation unknown.',
            'held_bus': 'No finite standby-completion guarantee under SCL/SDA stall. Require independent cutoff.',
            'held_controls': 'PF3/PF5 can defeat pull-ups. PDN/reset sequencing needs hardware interlock.',
            'ramp': 'Check VBAT sag, CTRL retention, reset timing, shared ground, leakage and backfeed.',
            'video': 'Verify real VTX termination, shared U301 loading and live mux input during AUX collapse.',
            'receiver': 'Check radio, FC and pilot video continuity through AI faults with genuine hardware.',
        },
        'isolation_verified': False, 'release': False,
    }


def inventory():
    with INVENTORY.open(newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


if __name__ == '__main__':
    xml = Path(sys.argv[1])
    result = trace(ET.parse(xml), inventory())
    result.update(screens())
    result['sha256'] = {p.name: sha256(p.read_bytes()).hexdigest()
                        for p in (xml, INVENTORY, wiring.PIN_MAP, Path(wiring.__file__), Path(__file__))}
    print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))
