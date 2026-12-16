"""Resolve and compare exact ELRS target sources. Does not write firmware."""
import argparse
from xml.etree import ElementTree as ET
import hashlib
import json
from pathlib import Path
import subprocess
from verify_integrated import ROOT, FIRMWARE_PINS, require, check, native_model

TARGETS = 'c93edbcc6db36fd6d83f0b3f98f9bc3fe4c405b1'
ELRS = 'a9d4a9cb5b5687c4c9d7e9e7fbdf44ad93651da6'
LAYOUT = 'RX/Generic 2400 Diversity PA.json'
FILES = {
    'targets.json': '7f73f456ec8ce1179139ba604fff5368d7d6b38f1277d3c5206fc492f32857b0',
    LAYOUT: '3baeddff5577713506a5bd171ac6317588081f28c4ce3fdfd0111345ecc1fd1e',
    'src/targets/common.ini': '28a8246c6dfc3232f5afaf4f648b2f055cc132cbd4f39e75f1dff1ff304d236c',
    'src/targets/esp8285-rx.ini': '45f6def63f95cfae8687a74a8a87f0f4f44fc62f613095b74fa6fe16a064b990',
}
ENV = 'Unified_ESP8285_2400_RX_via_UART'


def verified(repo, commit, name):
    def git(*args):
        return subprocess.check_output(['git','-C',str(repo),*args])
    require(git('rev-parse','HEAD').decode().strip() == commit, f'Unexpected revision of {repo}')
    raw = git('show',commit+':'+name)
    require(hashlib.sha256(raw).hexdigest() == FILES[name], name+' digest mismatch')
    require(raw == (repo/name).read_bytes(), name+' working copy differs from Git')
    return raw


def resolve(entry, layout):
    require(entry['platform'] == 'esp8285' and entry['firmware']+'_via_UART' == ENV,
            'Wrong platform or firmware')
    require('RX/'+entry['layout_file'] == LAYOUT, 'Wrong hardware profile')
    require(entry['overlay'] == {'radio_dcdc':True} and entry['overlay']['radio_dcdc'] is True,
            'Missing or changed AnyLeaf DC-DC overlay')
    profile = {**layout, **entry['overlay']}
    locked = {}
    for key, (gpio, _, _) in FIRMWARE_PINS.items():
        require(type(profile[key]) is int and profile[key] == gpio, key+' pin mismatch')
        locked[key] = profile[key]
    # Do not emit PA table or LNA gain as a usable airframe configuration.
    return {'gpio':locked, 'radio_dcdc':profile['radio_dcdc']}


def validate_export(root):
    """Reject ambiguous native inputs before invoking a compiler."""
    require(root.tag == 'export' and len(root.findall('design')) == 1 and
            len(root.findall('design/tool')) == 1 and
            (root.findtext('design/tool') or '').startswith('Eeschema ') and
            len(root.findall('components')) == len(root.findall('nets')) == 1,
            'Expected one native KiCad export')
    parts = set()
    for item in root.findall('components/comp'):
        ref = item.get('ref', '')
        require(ref and ref.strip() == ref and ref not in parts, 'Invalid component reference')
        parts.add(ref)
        require(len(item.findall('value')) == 1, 'Missing or duplicate value ' + ref)
    groups, endpoints = set(), set()
    for net in root.findall('nets/net'):
        name = net.get('name', '')
        nodes = net.findall('node')
        require(name and name.strip() == name and name not in groups and nodes, 'Invalid net')
        groups.add(name)
        for node in nodes:
            ref, pin = node.get('ref'), node.get('pin', '')
            kind = node.get('pintype', '')
            require(ref in parts and pin.strip() and pin.strip() == pin and kind.strip() and
                    (ref, pin) not in endpoints, 'Invalid endpoint')
            endpoints.add((ref, pin))
            marked = 'no_connect' in kind.split('+')
            require(marked == name.startswith('unconnected-') and (not marked or len(nodes) == 1),
                    'Invalid no-connect flag')
    require(len(root.findall('.//node')) == len(endpoints), 'Misplaced nodes')
    require(len(root.findall('.//comp')) == len(parts), 'Misplaced component')
    require(len(root.findall('.//net')) == len(groups), 'Misplaced net')
    for ref in ('U101', 'U670', 'U1002', 'U1003', 'U1004', 'U1006', 'U1101', 'R1102',
                'J1001', 'J1008', 'J1101', 'L670', 'R670', 'R671', 'R672', 'C670', 'C671', 'C672',
                'L1001', 'C1004', 'C1005', 'C1014', 'C1015', 'C1016', 'C1020', 'L1002', 'L1003',
                'R1001', 'R1007', 'R1008', 'R1009'):
        require(ref in parts, 'Missing ' + ref)
        part = root.find(f"components/comp[@ref='{ref}']")
        require(all(q.get('name') not in {'dnp', 'exclude_from_bom', 'exclude_from_board'}
                    for q in part.findall('property')), 'Unfitted RF path ' + ref)


def verify_supply(model):
    """TI SLVSEU9D Table 7-1 and Fig. 10-1 applied to all 25 supply-sheet endpoints."""
    nets = {
        'VBAT': 'U670.1 U670.10 R672.1 C670.1',
        'GND': 'U670.2 U670.3 U670.8 C670.2 C671.2 C672.2 R671.2',
        '+3V3_ELRS': 'U670.6 R670.1 C671.1 C672.1',
        'ELRS_FB': 'U670.4 R670.2 R671.1',
        'ELRS_PG': 'U670.5 R672.2 TP670.1',
        'ELRS_SW1': 'U670.9 L670.1',
        'ELRS_SW2': 'U670.7 L670.2',
    }
    values = {'U670':'TPS63802DLAR','L670':'0.47uH','R670':'511k 1%','R671':'91k 1%',
              'R672':'100k 1%','C670':'10uF 10V X5R','C671':'22uF 10V X5R',
              'C672':'22uF 10V X5R','TP670':'ELRS_PG_TEST'}
    for ref,value in values.items():
        require(model['values'].get(ref)==value, ref+' wrong supply component')
    for net, pins in nets.items():
        expected = {tuple(pin.split('.')) for pin in pins.split()}
        for pin in expected:
            label = model['nets'].get(pin)
            require(label==net or (net.startswith('ELRS_') and label=='/02B-ELRS-SUPPLY/'+net),
                    f'{pin} wrong ELRS supply net')
        if net.startswith('ELRS_'):
            actual = {pin for pin,n in model['nets'].items() if n==label}
            require(actual==expected, net+' unexpected branch or split local net')


def verify_radio(model):
    def joined(net, *pins):
        for pin in pins:
            require(model['nets'][tuple(pin.split('.'))] == net, pin+' RF path mismatch')
        if net and net.startswith(('GPS_RF_', 'ELRS_', 'FC_ELRS_')):
            actual = {ref + '.' + pad for (ref, pad), label in model['nets'].items() if label == net}
            require(actual == set(pins), net + ' extra endpoint')
    joined('FC_ELRS_RX', 'J1005.1', 'U1003.26', 'U101.31')
    joined('FC_ELRS_TX', 'J1006.1', 'U1003.25', 'U101.30')
    joined('ELRS_V_DCC','U1002.2','U1002.12','L1001.1','C1004.1','C1005.2')
    joined('ELRS_V_DCC2','U1002.14','L1001.2')
    joined('ELRS_RADIO_OUT','U1002.22','U1004.1')
    joined('ELRS_FRONTEND_IN','U1004.3','U1006.6')
    joined(None,'U1003.5','U1101.A4','U1101.J5','U1101.J6','U1101.C6','U1101.H9')
    joined('GND','U1004.2','U1004.4','R1001.2','U1101.A5','J1101.2','J1101.3')
    joined('ELRS_PWR_TXEN','U1003.19','R1001.1','U1006.24')
    joined('+3V3_ELRS','U1006.20','U1006.21','R1009.1','R1007.2')
    joined('ELRS_BOOT','U1003.15','R1009.2','J1010.1')
    joined('ELRS_RST','U1003.14','R1007.1','U1002.3')
    joined('ELRS_CS','U1003.13','R1008.1','U1002.19')
    joined('GND','R1008.2')
    joined('ELRS_ANT1','U1006.15','C1014.1','L1002.1')
    joined('ELRS_ANT2','U1006.13','C1015.1','L1003.1')
    joined('ELRS_NET_C16_PAD1','L1002.2','C1016.1','J1001.1')
    joined('ELRS_NET_C20_PAD1','L1003.2','C1020.1','J1008.1')
    joined('GPS_RF_IN','U1101.B9','R1102.1')
    joined('GPS_RF_COAX','R1102.2','J1101.1')
    for net in ('GPS_RF_IN','GPS_RF_COAX'):
        require(sum(v == net for v in model['nets'].values()) == 2, net+' unexpected branch')
    require(model['values']['R1102']=='0R GNSS RF serial','Unreviewed GNSS path')


def main(targets, firmware, xml):
    entry = json.loads(verified(targets,TARGETS,'targets.json'))['anyleaf']['rx_2400']['single-radio']
    layout = json.loads(verified(targets,TARGETS,LAYOUT))
    rx = verified(firmware,ELRS,'src/targets/esp8285-rx.ini')
    common = verified(firmware,ELRS,'src/targets/common.ini')
    require(f'[env:{ENV}]'.encode() in rx and b'espressif8266@4.2.1' in common,
            'ELRS 4.1.0 build environment differs')
    validate_export(ET.parse(xml).getroot())
    report = check(ROOT,xml)
    model = native_model(xml)
    verify_supply(model)
    verify_radio(model)
    return {'target_commit':TARGETS, 'elrs_commit':ELRS, 'sha256':FILES,
            'upstream':'anyleaf.rx_2400.single-radio', 'build_environment':ENV,
            'candidate_mcu':'ESP8285', 'exact_variant_confirmed':False, 'hardware':resolve(entry, layout),
            'hardware_verified':False, 'pa_calibrated':False, 'flash_allowed':False,
            'connectivity':report}


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    for arg in ['targets','firmware','xml']:
        cli.add_argument(arg, type=Path)
    print(json.dumps(main(**vars(cli.parse_args())), indent=2))
