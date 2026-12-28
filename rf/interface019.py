"""Check #4 / #19 FC allocation and populated startup paths on a native B0 export."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
from xml.etree import ElementTree as ET

from target019 import validate_export, verify_radio, verify_supply
from verify_integrated import ROOT, native_model, require


PINMAP = ROOT / 'firmware/pilot015/pin-resource-allocation.csv'
UART = (
    ('30', 'PA9', 'FC_ELRS_TX', 'USART1_TX', '7'),
    ('31', 'PA10', 'FC_ELRS_RX', 'USART1_RX', '7'),
    ('12', 'PA2', 'FC_GPS_TX', 'USART2_TX', '7'),
    ('18', 'PB0', 'FC_GPS_RX', 'USART2_RX', '6'),
)
PATHS = {
    'FC_GPS_TX': 'U101.12 U1101.H1',
    'FC_GPS_RX': 'U101.18 U1101.G1',
    'GPS_RESET_N': 'R1101.2 U1101.C4',
    '/11-GNSS/GPS_RESERVED_D2_E2': 'U1101.D2 U1101.E2',
    '/11-GNSS/GPS_F9_LINK': 'U1101.F9 R1103.1',
    '/11-GNSS/GPS_G7_LINK': 'U1101.G7 R1104.1',
    'ELRS_NET_C10_PAD1': 'U1003.7 C1010.1 R1002.1',
    'ELRS_NET_R6_PAD1': 'U1003.31 R1006.1',
}
# Track today's topology, including the external RESET_N pull-up under review.
VALUES = {
    'C1010': '1u 25v', 'R1002': '10k', 'R1006': '12k',
    'R1001': '100k', 'R1007': '10k', 'R1008': '10k', 'R1009': '10k',
    'U1101': 'MIA-M10Q', 'R1103': '0R', 'R1104': '0R',
    'R1101': '10k RESET_N pullup', 'J1101': 'GPS PASSIVE ANT',
}
FITTED = set(VALUES) | {'FB1101', 'J1005', 'J1006', 'J1010'}


def check_map(rows):
    keys = ('Package pin', 'Pin name', 'Net', 'Allocated function', 'GPIO MUX')
    fields = [tuple(row[key] for key in keys) for row in rows]
    for expected in UART:
        for index in range(4):
            matches = [row for row in fields if row[index] == expected[index]]
            require(matches == [expected], f'UART allocation conflict {expected[2]} ({keys[index]})')


def check_boot(model, root):
    for ref in sorted(FITTED):
        part = root.find(f"components/comp[@ref='{ref}']")
        require(part is not None and all(q.get('name') not in {'dnp', 'exclude_from_bom',
                'exclude_from_board'} for q in part.findall('property')), 'Unfitted ' + ref)
    # The old A7 sheet is deliberately preserved. Check only the actual B0 export here.
    for ref, code, land in [('U1101', 'MIA-M10Q-00B', 'UBLOX_MIA-M10Q_LGA_DRAFT'),
                            ('R1103', 'ERJ2GE0R00X', 'Panasonic_ERJ2G_Jumper_DRAFT'),
                            ('R1104', 'ERJ2GE0R00X', 'Panasonic_ERJ2G_Jumper_DRAFT')]:
        part, = root.findall(f"components/comp[@ref='{ref}']")
        require(part.findtext('footprint') == 'Nuron_Packages016:' + land, ref + ' wrong land')
        codes = [x.text for x in part.findall("./fields/field[@name='MPN']")]
        require(codes == [code], ref + ' wrong part')
        if ref == 'U1101':
            versions = [x.text for x in part.findall("./fields/field[@name='Candidate type']")]
            require(versions == ['MIA-M10Q-00B-02'], 'Unexpected GNSS variant')
    for ref, expected in VALUES.items():
        require(model['values'].get(ref) == expected, 'Component value drift ' + ref)
    nets = model['nets']
    for name, endpoints in PATHS.items():
        found = {f'{ref}.{pin}' for (ref, pin), label in nets.items() if label == name}
        require(found == set(endpoints.split()), name + ' missing or extra endpoints ' + str(sorted(found)))
    for name, endpoints in {
        'GND': 'C1010.2 R1006.2 R1103.2 R1104.2',
        '+3V3_ELRS': 'R1002.2 U1003.32',
        '+3V3_GPS': 'R1101.1 U1101.B1 U1101.J4',
        None: ('U1101.C7 U1101.J5 U1101.J6 U1101.C1 U1101.C5 U1101.D9 '
               'U1101.E7 U1101.G9 U1101.J1 U1101.J2 U1101.J3 U1101.J7'),
    }.items():
        for endpoint in endpoints.split():
            require(nets.get(tuple(endpoint.split('.')), 'missing') == name,
                    endpoint + ' wrong boot or supply connection')


def inspect(xml):
    root = ET.parse(xml).getroot()
    validate_export(root)
    model = native_model(xml)
    verify_supply(model)
    verify_radio(model)
    check_boot(model, root)
    with PINMAP.open(encoding='utf-8-sig', newline='') as stream:
        check_map(csv.DictReader(stream))
    return {
        'pinmap_sha256': hashlib.sha256(PINMAP.read_bytes()).hexdigest(),
        'native_xml_sha256': hashlib.sha256(xml.read_bytes()).hexdigest(),
        'fc_allocation': UART,
        'review': ['R1101 external pull-up', 'GPIO2 shared with radio reset',
                   'GPIO15 shared with radio select', 'UART partial-power injection'],
        'timing_verified': False, 'rf_calibrated': False, 'hardware_qualified': False,
    }


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('xml', type=Path)
    print(json.dumps(inspect(parser.parse_args().xml), indent=2))
