"""Derive the child project's supplier-specific legend from the original footprint libraries."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import re

from revb0.erc_boundary_overlay import blocks
from sexpr_audit import children, one, parse

# Source hashes are over UTF-8 with LF endings, so Windows checkouts reproduce the variants.
SOURCES = {
    'Capacitor_SMD:C_0402_1005Metric': '0403382fc4583ed510b461b1fa4a36dfaec6f4c0d9b1a67e6b0027837a54e1b5',
    'Resistor_SMD:R_0402_1005Metric': 'e05c7605248c220836f642ed1f526133edf0374acdfd5bb2631e58b4e377acfb',
    'TestPoint:TestPoint_Pad_D1.0mm': '6d602c576b4ab0de29fa4cc096f419a62e828ba45ceee30c1263d86b420b2b12',
    'The1DarkJ_B0_Discharge035:SOT23_DMN3200U_DRAFT': 'ac994d1f98b245886a4718e40e8246b5bb1efef969d2f251b5f31318271eeb51',
    'the1darkj-B0-Power010:TI_DMQ0006A_DRAFT': 'b59e6b246769d589677837f074f3476744e73293941a77a480b7f37be56cae68',
}
# Positions in the library's component-side coordinate system. Board instances
# placed on B.Cu use a mirrored X. The MOSFET and regulator keep the pin-1 corner.
CIRCLES = {
    'TestPoint_Pad_D1.0mm': ((0, 0), (0, .7), (0, 0), (0, .80)),
    'SOT23_DMN3200U_DRAFT': ((-1.5, 1.5), (-1.4, 1.5), (-1.70, 1.55), (-1.60, 1.55)),
    'TI_DMQ0006A_DRAFT': ((-1.15, -.7), (-1.05, -.7), (-1.33, -.73), (-1.23, -.73)),
}
# Half-length and pad-normal offset of both reviewed nonpolar body strokes.
LINES = {'R_0402_1005Metric': (.153641, .38), 'C_0402_1005Metric': (.107836, .36)}
SITES = {'R_0402_1005Metric': 39, 'C_0402_1005Metric': 43,
         'TestPoint_Pad_D1.0mm': 2, 'SOT23_DMN3200U_DRAFT': 2, 'TI_DMQ0006A_DRAFT': 1}


def artwork(raw, name, side, previously_moved=False):
    """Edit verified shape records only. All pad, field and package records stay byte-identical."""
    sign = 1 if side == 'F' else -1
    found = []
    for shape in blocks(raw):
        if not shape.startswith(('(fp_line', '(fp_circle')):
            continue
        node = parse(shape)
        mark_layer = side + ('.Fab' if previously_moved else '.SilkS')
        if one(node, 'layer')[1] != mark_layer:
            continue
        width = float(one(one(node, 'stroke'), 'width')[1])
        def xy(key):
            x, y = map(float, one(node, key)[1:3])
            return sign * x, y
        if name in LINES:
            half, offset = LINES[name]
            if node[0] != 'fp_line':
                raise ValueError(f'Review {name} body artwork')
            a, b = xy('start'), xy('end')
            if not (width == .12 and a == (-half, b[1]) and b == (half, a[1]) and abs(a[1]) == offset):
                raise ValueError(f'Review {name} body stroke')
            found.append(a[1])
            if not previously_moved:
                raw = raw.replace(shape, shape.replace(mark_layer, side + '.Fab'), 1)
        else:
            start, end, new_start, new_end = CIRCLES[name]
            if (node[0] != 'fp_circle' or xy('center') != start or xy('end') != end or
                    width != (.12 if name == 'TestPoint_Pad_D1.0mm' else .10)):
                raise ValueError(f'Review {name} identifying mark')
            updated = shape
            for key, value in [('center', new_start), ('end', new_end)]:
                xx, yy = value
                updated = re.sub(r'\(' + key + r'\s+[^()]+\)',
                                 f'({key} {sign * xx:g} {yy:g})', updated, count=1)
            updated = re.sub(r'\(width\s+[^()]+\)', '(width 0.15)', updated, count=1)
            raw = raw.replace(shape, updated, 1)
            found.append(0)
    expected = [-LINES[name][1], LINES[name][1]] if name in LINES else [0]
    if sorted(found) != expected:
        raise ValueError(f'Unexpected number or location of graphics in {name}')
    return raw


def board_artwork(source):
    sites = Counter()
    for footprint in blocks(source):
        if not footprint.startswith('(footprint'):
            continue
        node = parse(footprint)
        if node[1] not in SOURCES:
            continue
        name = node[1].split(':')[1]
        side = one(node, 'layer')[1][0]
        ref, = (p[2] for p in children(node, 'property') if p[1] == 'Reference')
        updated = artwork(footprint, name, side, ref == 'R1701')
        if ref == 'R1803':
            # Keep the printed identifier legible from the rear and clear the TP1501 ring.
            field, = (part for part in blocks(updated) if part.startswith('(property "Reference"'))
            expected = ['property', 'Reference', 'R1803', ['at', '-0.0', '-1.17', '-0.0'], ['layer', 'B.SilkS'],
                        ['effects', ['font', ['size','1','1'], ['thickness','0.15']]]]
            if parse(field) != expected or one(node, 'at')[1:] != ['109.5', '120.75']:
                raise ValueError('Review changed R1803 placement or identifying text')
            new_field = ('(property "Reference" "R1803" (at -6 -0.4 0) (layer "B.SilkS") '
                         '(effects (font (size 1 0.8) (thickness 0.15)) (justify mirror)))')
            updated = updated.replace(field, new_field, 1)
        source = source.replace(footprint, updated, 1)
        sites[name] += 1
    if sites != SITES:
        raise ValueError(f'Review changed component population: {sites}')
    return source


def library_files(cad, child):
    """Preserve all project nicknames and every sibling module when overriding a library."""
    table = (cad / 'fp-lib-table').read_text(encoding='utf-8')
    new_table = table
    out = {}
    selected = set()
    prefix = '${KIPRJMOD}/'
    for lib in blocks(table):
        if not lib.startswith('(lib '):
            continue
        node = parse(lib)
        nickname = one(node, 'name')[1]
        uri = one(node, 'uri')[1]
        if not uri.startswith(prefix):
            raise ValueError(f'Review footprint library path {uri}')
        library = cad / uri.removeprefix(prefix)
        new_uri = prefix + '../' + uri.removeprefix(prefix)
        if any(fp.startswith(nickname + ':') for fp in SOURCES):
            relative = Path('footprints') / (nickname + '.pretty')
            new_uri = prefix + relative.as_posix()
            for module in sorted(library.glob('*.kicad_mod')):
                source = module.read_text(encoding='utf-8')
                fpid = nickname + ':' + module.stem
                if fpid in SOURCES:
                    if sha256(source.encode()).hexdigest() != SOURCES[fpid]:
                        raise ValueError(f'Review changed original library module {fpid}')
                    source = artwork(source, module.stem, 'F')
                    selected.add(fpid)
                out[child / relative / module.name] = source
        new_table = new_table.replace(lib, lib.replace(f'"{uri}"', f'"{new_uri}"'), 1)
    if selected != SOURCES.keys():
        raise ValueError(f'Missing original libraries: {SOURCES.keys() - selected}')
    mount = (' (lib (name "MountingHole") (type "KiCad") '
             '(uri "${KIPRJMOD}/footprints/MountingHole.pretty") (options "") (descr "KiCad NPTH"))')
    out[child / 'fp-lib-table'] = new_table.rstrip()[:-1] + mount + '\n)\n'
    symbols = (cad / 'sym-lib-table').read_text(encoding='utf-8')
    out[child / 'sym-lib-table'] = symbols.replace(prefix, prefix + '../')
    return out
