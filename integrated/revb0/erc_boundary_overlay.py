"""Remove standalone subsection driver assumptions from the assembled Rev B0.

Legacy subsection sources are preserved. A nonphysical HOST_BOUNDARY cannot
supply a rail or drive a signal in the complete design. The duplicate FC flags
were legitimate in an isolated subsection; U610 supplies +3V3_FC and the
battery-entry #FLG602 already declares the external ground return.
This overlay adds no flags, drivers, net connections, or ERC exclusions.
"""
import re

from sexpr_audit import children, one, parse

TOK = re.compile(r'"(?:\\.|[^"\\])*"|\(|\)|[^()\s]+')


def blocks(raw):
    depth = 0
    start = None
    for token in TOK.finditer(raw):
        if token.group() == '(':
            depth += 1
            if depth == 2:
                start = token.start()
        elif token.group() == ')':
            if depth == 2:
                yield raw[start:token.end()]
            depth -= 1
    if depth:
        raise ValueError('unbalanced schematic')


def passive_host_boundary(raw):
    instance = [s for s in children(parse(raw), 'symbol')
                if one(s, 'lib_id')[1] == 'Whoop_Sensors:HOST_BOUNDARY']
    assert len(instance) == 1
    assert one(instance[0], 'on_board') == ['on_board', 'no']
    assert one(instance[0], 'in_bom') == ['in_bom', 'no']
    library = next(b for b in blocks(raw) if b.startswith('(lib_symbols'))
    candidates = [b for b in blocks(library)
                  if parse(b)[1] == 'Whoop_Sensors:HOST_BOUNDARY']
    assert len(candidates) == 1, 'unexpected sensor boundary symbol'
    old = candidates[0]
    new, count = re.subn(r'\(pin [a-z_]+ line', '(pin passive line', old)
    assert count == 12, 'unexpected sensor boundary pin count'
    raw = raw.replace(old, new, 1)
    # Use the corrected local definition rather than the standalone legacy
    # library, which intentionally models the boundary as external drivers.
    return raw.replace('Whoop_Sensors:HOST_BOUNDARY', 'B0_Interfaces:HOST_BOUNDARY')


def remove_external_fc_flag(raw, reference, net):
    """Remove one redundant flag and its isolated stub; retain real drivers."""
    parsed = [(block, parse(block)) for block in blocks(raw)]
    symbols = [(block, node) for block, node in parsed
               if node[0] == 'symbol' and
               ['property', 'Reference', reference] ==
               next((p[:3] for p in children(node, 'property')
                     if p[1] == 'Reference'), None)]
    assert len(symbols) == 1, 'unexpected external FC power flag'
    symbol, node = symbols[0]
    assert one(node, 'lib_id')[1] == 'power:PWR_FLAG'
    at = tuple(float(v) for v in one(node, 'at')[1:3])
    wires = []
    for block, item in parsed:
        if item[0] != 'wire':
            continue
        ends = [tuple(float(v) for v in p[1:3])
                for p in children(one(item, 'pts'), 'xy')]
        if at in ends:
            wires.append((block, ends))
    assert len(wires) == 1, 'FC flag stub is no longer isolated'
    wire, ends = wires[0]
    far = next(p for p in ends if p != at)
    for other, item in parsed:
        if item[0] == 'wire' and other != wire:
            other_ends = [tuple(float(v) for v in p[1:3])
                          for p in children(one(item, 'pts'), 'xy')]
            assert far not in other_ends, 'FC flag stub joins another wire'
    labels = [(block, item) for block, item in parsed
              if item[0] == 'global_label' and
              tuple(float(v) for v in one(item, 'at')[1:3]) == far]
    assert len(labels) == 1 and labels[0][1][1] == net
    for block in (symbol, wire, labels[0][0]):
        raw = raw.replace(block, '', 1)
    return raw


def apply(raw, name):
    if name == '04-flow-tof.kicad_sch':
        raw = passive_host_boundary(raw)
    elif name == '03-flight-imu.kicad_sch':
        raw = remove_external_fc_flag(raw, '#FLG01', '+3V3_FC')
        raw = remove_external_fc_flag(raw, '#FLG04', 'GND')
    return raw
