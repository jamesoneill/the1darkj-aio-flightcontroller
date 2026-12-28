"""Child study only. Fit the legend around the populated areas. All coordinates in mm."""
import re
from pathlib import Path
from hashlib import sha256
from revb0.erc_boundary_overlay import blocks
from sexpr_audit import children, one, parse

# Both layers use top-view coordinates. Nose is H1, diagonally above and left.
OLD_ARROW = '(pts (xy 120 105.8) (xy 122.6 109.4) (xy 121.1 109.4) (xy 121.1 112.8) (xy 118.9 112.8) (xy 118.9 109.4) (xy 117.4 109.4))'
ARROW = '(pts (xy 102 102) (xy 104.3 102.5) (xy 103.7 103.1) (xy 105 104.4) (xy 104.4 105) (xy 103.1 103.7) (xy 102.5 104.3))'
# Board identifiers in clear areas, outside the gyro, optics and converter.
LABELS = {
    'the1darkj': (110.75, 101.35, 1.25, 1.1),
    'FRONT': (107.8, 103.1, 1, .9),
    'M4': (103, 109.5, 1, .9), 'M2': (137, 109.5, 1, .9),
    'M3': (103, 129.25, 1, .9), 'M1': (137, 129.25, 1, .9),
    'DOWN FLOW + ToF': (120, 137, 1, .85),
}


def label(raw, x, y, height, width, angle=0, stroke=.15):
    for key, value in [('at', f'{x:g} {y:g} {angle:g}'), ('size', f'{height:g} {width:g}'),
                       ('thickness', f'{stroke:g}')]:
        raw, count = re.subn(r'\(' + key + r'\s+[^()]+\)', f'({key} {value})', raw)
        if count != 1:
            raise ValueError('Review text geometry ' + raw[:55])
    return raw


def mirrored(raw):
    effects, = (s for s in blocks(raw) if s.startswith('(effects'))
    justify = one(parse(effects), 'justify')
    if justify:
        if 'mirror' not in justify:
            raise ValueError('Check non-centred back-side text')
        return raw
    return raw.replace(effects, effects[:-1] + ' (justify mirror))', 1)


def reference(raw, ref, side, fp):
    if ref in ('R1701', 'R1803', 'C1702'):
        return raw
    if ref in ('H1', 'H2', 'H3', 'H4'):
        return label(raw, 1.4 if ref == 'H4' else 0, -2.8, 1, .85)
    if ref == 'TP1501':
        return label(raw, -4.4, -3, 1, .75, 90)
    if ref == 'TP1601':
        return label(raw, 0, 2.25, 1, .75)
    if re.fullmatch(r'TP[1-4][012]0', ref):
        # Along the outer edge beside the corresponding phase pad.
        return label(raw, -1.65 if ref[2] in '34' else 1.65,
                     (int(ref[3]) - 1) * .83, .9, .65, 90)
    if not re.fullmatch(r'(?:C|R|U|Q|L|Y)\d+', ref):
        raise ValueError('Review silkscreen designator ' + ref)
    raw = raw.replace(side + '.SilkS', side + '.Fab')
    # Parts with an existing centre reference already print the same field
    # on the assembly drawing. Avoid overprinting a second copy.
    if any(row[2] == '${REFERENCE}' and one(row, 'layer')[1] == side + '.Fab' and
           not one(row, 'hide') for row in children(fp, 'fp_text')):
        return raw.replace('(effects', '(hide yes) (effects', 1)
    return label(raw, 0, -1 if ref == 'U1301' else 0, .36, .29, stroke=.05)


def mounting_artwork():
    # Restore the supplier-independent 3 mm NPTH module's documentation and courtyard.
    module = Path(__file__).resolve().parents[1] / 'rev-b0/control-routing/footprints/MountingHole.pretty/MountingHole_3mm.kicad_mod'
    data = module.read_text(encoding='utf-8')
    if sha256(data.encode()).hexdigest() != 'b22843642089523cb37c1bc83375129fd9986250a9ea30142a290498304932e2':
        raise ValueError('Review changed KiCad mounting-hole geometry')
    return '\n'.join(x for x in blocks(data) if x.startswith(('(fp_circle', '(fp_text')))


def finish(source):
    arrows, legends = set(), set()
    drawing = mounting_artwork()
    for raw in blocks(source):
        if not raw.startswith(('(footprint ', '(gr_poly ', '(gr_text ')):
            continue
        data = parse(raw)
        layer = one(data, 'layer')[1]
        if data[0] == 'gr_poly' and layer.endswith('.SilkS'):
            if OLD_ARROW not in raw or layer in arrows:
                raise ValueError('Check arrow artwork')
            arrows.add(layer)
            new = raw.replace(OLD_ARROW, ARROW)
        elif data[0] == 'gr_text' and data[1] in LABELS:
            legends.add(data[1])
            new = label(raw, *LABELS[data[1]])
            if layer == 'B.SilkS':
                new = mirrored(new)
        elif data[0] == 'footprint':
            new = raw
            if data[1] == 'MountingHole:MountingHole_3mm':
                new = raw[:-1] + '\n' + drawing + ')'
            ref, = [s[2] for s in children(data, 'property') if s[1] == 'Reference']
            if re.fullmatch(r'TP(?:[1-4][012]0|1501|1601)', ref):
                # These are bare PCB pads, listed in the engineering inventory
                # by their symbols. They are never placement-machine parts.
                attr, = [s for s in blocks(raw) if s.startswith('(attr ')]
                if 'exclude_from_pos_files' not in attr or 'exclude_from_bom' not in attr:
                    raise ValueError('Review bare pad attributes at ' + ref)
                new = new.replace(attr, attr.replace(' exclude_from_bom', ''), 1)
            for term in blocks(raw):
                if not term.startswith(('(property ', '(fp_text ')):
                    continue
                item = parse(term)
                face = one(item, 'layer')[1]
                changed = term
                if item[:2] == ['property', 'Reference'] and face.endswith('.SilkS'):
                    changed = reference(term, item[2], layer[0], data)
                elif (item[:2] == ['property', 'Reference'] and face == 'F.Fab' and
                      item[2] in ('U101', 'U102', 'U304', 'C201', 'C202', 'C203')):
                    # These six had no visible designator on either layer.
                    small = item[2].startswith('C')
                    changed = label(term.replace('(hide yes)', ''), 0, 0,
                                    .22 if small else .32, .18 if small else .27,
                                    float((one(data, 'at')[3:] or [0])[0]),
                                    .034 if small else .05)
                if face in ('B.SilkS', 'B.Fab'):
                    changed = mirrored(changed)
                new = new.replace(term, changed, 1)
        else:
            continue
        source = source.replace(raw, new, 1)
    if arrows != {'F.SilkS', 'B.SilkS'} or legends != LABELS.keys():
        raise ValueError('Review board artwork')
    return source
