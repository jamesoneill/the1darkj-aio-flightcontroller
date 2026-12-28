"""Place the flight gyro and instantiate its three schematic bypasses on the child only."""
from pathlib import Path
import re
import uuid

from sexpr_audit import children, one, parse
from revb0.erc_boundary_overlay import blocks

ROOT = Path(__file__).resolve().parents[2]
LIB = ROOT / 'integrated/revb0/flightland016/The1DarkJ_B0_Flight016.pretty'
# Only previously unrouted sites. Keep U102 top-side and its A1 orientation unchanged.
MOVES = (
    ('U102', (121, 115), (120.85, 112.30), 0),
    ('C1319', (108.75, 112.75), (107.10, 112.75), 0),
    ('C1327', (106, 112.75), (104.50, 112.75), 90),
    ('C1317', (106, 114), (104.50, 114.95), 90),
    ('C1314', (119.25, 112.75), (109.25, 111.20), 0),
    ('C1332', (120, 111.50), (107.15, 111.20), 0),
    ('U320', (120, 116), (120, 116.55), 0),
    ('L320', (116.75, 116.25), (116.75, 116.80), 0),
    ('C320', (119, 113.25), (119.10, 114.35), 180),
    ('C321', (116.75, 118.5), (117.10, 118.85), 180),
    ('C322', (120, 118.25), (120.25, 118.80), 180),
    ('C323', (123.25, 117.5), (123.50, 119.25), 0),
    ('R320', (122.5, 116), (122.60, 116.55), 0),
    ('R323', (120, 119.75), (121.75, 114.58), 0),
    ('R322', (121.75, 112.75), (117.50, 112.35), 0),
    ('R321', (121.75, 114), (122.83, 117.85), 0),
    ('R2101', (125.75, 112.25), (128.5, 108.55), 0),
    ('C2101', (125.75, 113.50), (126.15, 113.05), -90),
)
# Centre, orientation, expected library module, candidate MPN.
CAPS = {
    'C201': ((123.20, 113.45), -90, 'IMU_0402_DRAFT', 'GRM155R71C104KA88D'),
    'C202': ((124.50, 112.70), -90, 'IMU_0603_DRAFT', 'C1608X7R1A225K080AC'),
    'C203': ((120.45, 114.45), 0, 'IMU_0402_DRAFT', 'C1005X7R1E103K050BB'),
}


def rotate(raw, angle):
    if not angle:
        return raw
    def adjust(m):
        x, y, a = m.groups()
        return f'(at {x} {y} {float(a or 0) + angle:g})'
    return re.sub(r'\(at\s+([-\d.]+)\s+([-\d.]+)(?:\s+([-\d.]+))?\)', adjust, raw)


def relocate(source):
    for ref, initial, (x, y), angle in MOVES:
        key = f'(property "Reference" "{ref}"'
        if source.count(key) != 1:
            raise ValueError('Missing or ambiguous ' + ref)
        mark = source.index(key)
        start = source.rindex('\n(footprint ', 0, mark) + 1
        end = source.index('\n(footprint ', mark)
        raw = source[start:end]
        at = one(parse(raw), 'at')
        if tuple(map(float, at[1:])) != initial:
            raise ValueError('Unexpected starting pose at ' + ref)
        prefix, body = raw.split(f'(at {at[1]} {at[2]})', 1)
        source = source[:start] + prefix + f'(at {x:g} {y:g} {angle})' + rotate(body, angle) + source[end:]
    return source


def uid(key):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, 'the1darkj/routing017/gyro/' + key))


def bypass(ref, sheet, nets):
    (x, y), angle, module, mpn = CAPS[ref]
    symbol, = [s for s in children(sheet, 'symbol')
               if ['property', 'Reference', ref] in [p[:3] for p in children(s, 'property')]]
    fields = {p[1]: p[2] for p in children(symbol, 'property')}
    if (fields['Footprint'] != LIB.stem + ':' + module or fields['MPN'] != mpn or
            one(symbol, 'dnp')[1] != 'no' or one(symbol, 'on_board')[1] != 'yes' or
            one(symbol, 'in_bom')[1] != 'yes'):
        raise ValueError('Review the fitted gyro capacitor ' + ref)
    path = one(one(one(symbol, 'instances'), 'project'), 'path')[1] + '/' + one(symbol, 'uuid')[1]
    raw = (LIB / (module + '.kicad_mod')).read_text(encoding='utf-8')
    items = [f'(footprint "{fields["Footprint"]}" (layer "F.Cu") (at {x:g} {y:g} {angle}) '
             f'(uuid {uid(ref)}) (path "{path}")']
    for item in blocks(raw):
        data = parse(item)
        if data[0] in ('version', 'generator', 'layer'):
            continue
        if data[0] == 'property':
            item = item.replace(f'"{data[2]}"', f'"{fields[data[1]]}"', 1)
        if data[0] == 'pad':
            net = {'1': '+3V3_FC', '2': 'GND'}[data[1]]
            item = item[:-1] + f' (net {nets[net]} "{net}"))'
        item = re.sub(r'\(uuid ([^()]+)\)', lambda m: '(uuid ' + uid(ref + '/' + m[1]) + ')', item)
        items.append(rotate(item, angle))
    for key in ('MPN', 'Engineering note', 'Datasheet'):
        items.append(f'(property "{key}" "{fields[key]}" (at 0 0) (layer "F.Fab") (hide yes) '
                     f'(uuid {uid(ref + "/" + key)}) (effects (font (size 0.5 0.5) (thickness 0.1))))')
    return '\n'.join(items) + ')'


def place(source):
    source = relocate(source)
    sheet = parse((ROOT / 'hardware/rev-b0/sheets/03-flight-imu.kicad_sch').read_text(encoding='utf-8'))
    nets = {n[2]: n[1] for n in children(parse(source), 'net')}
    for ref in CAPS:
        if f'(property "Reference" "{ref}"' in source:
            raise ValueError('Already placed ' + ref)
    return source.rstrip()[:-1] + '\n' + '\n'.join(bypass(r, sheet, nets) for r in CAPS) + '\n)'
