"""Compare KiCad XML from the #66 baseline and the B0 GNSS revision."""
import argparse
import xml.etree.ElementTree as ET


def read(path):
    root = ET.parse(path)
    parts, pins = {}, {}
    for part in root.findall('./components/comp'):
        ref = part.attrib['ref']
        if ref in parts:
            raise ValueError('Duplicate component ' + ref)
        parts[ref] = (part.findtext('value'), part.findtext('footprint'),
                      tuple(sorted((f.attrib['name'], f.text or '') for f in part.findall('fields/field'))),
                      tuple(sorted(p.attrib['name'] for p in part.findall('property')
                                   if p.attrib['name'] in ('dnp', 'exclude_from_board', 'exclude_from_bom'))))
    for net in root.findall('./nets/net'):
        for node in net.findall('node'):
            key = (node.attrib['ref'], node.attrib['pin'])
            if key in pins:
                raise ValueError('Duplicate terminal ' + str(key))
            pins[key] = (net.attrib['name'], dict(node.attrib))
    return parts, pins


def check(old, new):
    a, before = read(old)
    b, after = read(new)
    links = {'R1103', 'R1104'}
    if len(a) != 534 or set(b) != set(a) | links or set(a) & links:
        raise ValueError('Wrong component delta')
    for ref in a:
        if ref == 'U1101':
            fields = (('MPN', 'MIA-M10Q-00B'), ('Candidate type', 'MIA-M10Q-00B-02'))
            value, land, existing, flags = a[ref]
            a[ref] = value, land, tuple(sorted(existing + fields)), flags
        if a[ref] != b[ref]:
            raise ValueError('Unexpected component changes at ' + ref)
    expected = {'D2': 'GPS_RESERVED_D2_E2', 'E2': 'GPS_RESERVED_D2_E2',
                'F9': 'GPS_F9_LINK', 'G7': 'GPS_G7_LINK'}
    prefix = '/11-GNSS/'
    additions = {('R1103', '1'): prefix + expected['F9'], ('R1104', '1'): prefix + expected['G7'],
                 ('R1103', '2'): 'GND', ('R1104', '2'): 'GND'}
    if len(before) != 1695 or set(after) != set(before) | set(additions) or set(before) & set(additions):
        raise ValueError('Wrong terminal delta')
    for key, (name, attrs) in before.items():
        ref, pad = key
        if ref == 'U1101' and pad in expected:
            if (name != f'unconnected-(U1101-Reserved-Pad{pad})' or
                    attrs['pintype'] != 'bidirectional+no_connect'):
                raise ValueError('Wrong original pin ' + pad)
            name = prefix + expected[pad]
            attrs = dict(attrs, pintype='bidirectional')
        if after[key] != (name, attrs):
            raise ValueError('Unexpected terminal change ' + str(key))
    for key, name in additions.items():
        if after[key][0] != name or after[key][1]['pintype'] != 'passive':
            raise ValueError('Unexpected jumper pin ' + str(key))
    for name in set(expected.values()):
        if sum(net == prefix + name for net, _ in after.values()) != 2:
            raise ValueError('Unexpected third party on ' + name)
    print('1691 original terminals unchanged, four reserved terminals corrected, four jumper terminals added.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('baseline')
    parser.add_argument('candidate')
    args = parser.parse_args()
    check(args.baseline, args.candidate)
