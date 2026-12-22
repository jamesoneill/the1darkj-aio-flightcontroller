"""Pose the LP5907, bypasses and enable pull-down in the local routing study."""
import re

# Reference, source centre, target centre, final front-side angle in degrees.
POSES = (
    ('U1701', (112.5, 129.75), (112.75, 131.25), 180),
    ('C1701', (112.5, 132.5), (113.90, 134.90), -90),
    ('C1702', (108.75, 128.75), (111.60, 134.90), -90),
    ('R1701', (109.25, 127.25), (112.75, 128.60), 180),
)


# A changed package, pinout or node assignment needs a fresh placement review.
PARTS = {
    'U1701': ('the1darkj-B0-AON:TI_DBV0005A_LP5907_DRAFT', 'LP5907MFX-1.8/NOPB',
              {'1':'AI_PRIMARY_VIN', '2':'GND', '3':'AI_AON_EN',
               '4':'unconnected-(U1701-NC-Pad4)', '5':'1V8_AI_AON'}),
    'C1701': ('Capacitor_SMD:C_0603_1608Metric', '1uF 10V X7R', {'1':'AI_PRIMARY_VIN', '2':'GND'}),
    'C1702': ('Capacitor_SMD:C_0603_1608Metric', '1uF 10V X7R', {'1':'1V8_AI_AON', '2':'GND'}),
    'R1701': ('Resistor_SMD:R_0402_1005Metric', '100k 1%', {'1':'AI_AON_EN', '2':'GND'}),
}


def apply(source):
    from sexpr_audit import children, one, parse

    for ref, origin, target, angle in POSES:
        # The parent generator emits exactly one footprint per top-level line block.
        reference = f'(property "Reference" "{ref}"'
        if source.count(reference) != 1:
            raise ValueError('Missing or duplicate ' + ref)
        mark = source.index(reference)
        start = source.rindex('\n(footprint ', 0, mark) + 1
        end = source.find('\n(footprint ', mark)
        if end < 0:
            raise ValueError('Review footprint boundary at ' + ref)
        fp = source[start:end]
        instance = parse(fp)
        lib, value, pins = PARTS[ref]
        fields = {field[1]: field[2] for field in children(instance, 'property')}
        pads = [(pad[1], one(pad, 'net')[2]) for pad in children(instance, 'pad')]
        if (instance[:2] != ['footprint', lib] or fields.get('Value') != value or
                len(pads) != len(pins) or dict(pads) != pins):
            raise ValueError('Review package or electrical connections at ' + ref)
        anchor = f'(layer "F.Cu") (at {origin[0]:g} {origin[1]:g})'
        if fp.count(anchor) != 1:
            raise ValueError('Review initial front-side pose at ' + ref)
        head, body = fp.split(anchor)
        head += f'(layer "F.Cu") (at {target[0]:g} {target[1]:g} {angle})'
        # KiCad stores pad, text and property *angles* in board coordinates.
        # Their local centres and the local courtyard/body drawings stay intact.
        def rotate(item):
            x, y, old = item.groups()
            new_angle = (float(old or 0) + angle + 180) % 360 - 180
            return f'(at {x} {y} {new_angle:g})'
        body = re.sub(r'\(at ([-\d.]+) ([-\d.]+)(?: ([-\d.]+))?\)', rotate, body)
        if ref in ('C1702', 'R1701'):
            # Both are visible top silkscreen references. Place the upright
            # text on free board area while retaining the component marking.
            dx, dy = (2.3, .3) if ref == 'C1702' else (5.25, 0)
            match = re.compile(r'(\(property "Reference" "' + ref + r'"\s+)\(at [^()]+\)(?=\s+\(layer "F.SilkS"\))')
            body, changes = match.subn(lambda m: m[1] + f'(at {dx:g} {dy:g} 0)', body)
            if changes != 1:
                raise ValueError('Review visible reference at ' + ref)
        if ref == 'R1701':
            # The standard 0402 body lines sit 0.100 mm from their own lands.
            # Keep that geometry for assembly and the designator on top silk.
            drawings = body.split('\n(')
            heights = []
            for index, drawing in enumerate(drawings):
                if not drawing.startswith('fp_line'):
                    continue
                line = parse('(' + drawing)
                y = one(line, 'start')[2]
                if (one(line, 'start')[1] != '-0.153641' or
                        one(line, 'end')[1:] != ['0.153641', y] or
                        one(line, 'stroke') != ['stroke', ['width', '0.12'], ['type', 'solid']] or
                        one(line, 'layer') != ['layer', 'F.SilkS']):
                    raise ValueError('Review R1701 body lines against the silk-to-pad minimum')
                heights.append(y)
                drawings[index] = drawing.replace('(layer "F.SilkS")', '(layer "F.Fab")')
            if sorted(heights) != ['-0.38', '0.38']:
                raise ValueError('Expected both reviewed R1701 body lines')
            body = '\n('.join(drawings)
        source = source[:start] + head + body + source[end:]
    return source
