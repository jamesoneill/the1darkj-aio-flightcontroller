"""Rewrite historical rear footprints using KiCad's Y reflection; never change world geometry."""
import re
from revb0.erc_boundary_overlay import blocks
from sexpr_audit import children, one, parse

COORDINATES = re.compile(r'\((at|start|end|center|mid|xy)\s+(-?[\d.]+)\s+(-?[\d.]+)(?:\s+(-?[\d.]+))?\)')


def canonical_rear(source):
    count = 0
    for fp in blocks(source):
        if not fp.startswith('(footprint ') or '(layer "B.Cu")' not in fp:
            continue
        node = parse(fp)
        if one(node, 'layer')[1] != 'B.Cu':
            continue
        if any(not (p[2] == 'smd' and p[3] in ('rect', 'roundrect', 'circle'))
               for p in children(node, 'pad')):
            raise ValueError('Unexpected rear pad geometry')
        pose = one(node, 'at')
        if float((pose[3:] or [0])[0]) not in (0,180):
            raise ValueError('Review new placement angle')
        old_pose = '(at ' + ' '.join(pose[1:]) + ')'
        prefix, body = fp.split(old_pose, 1)
        def transform(m):
            key, x, y, a = m.groups()
            # Position is footprint-local; pad/text orientation is board-absolute.
            angle = ' ' + a if a is not None else ''
            return f'({key} {-float(x):.9g} {-float(y):.9g}{angle})'
        new = COORDINATES.sub(transform, body)
        def pad_rotation(m):
            head, x, y, old = m.groups()
            return f'{head}(at {x} {y} {(float(old or 0) + 180) % 360:g})'
        new, n = re.subn(r'(\(pad "[^"]*" smd \w+\s+)\(at (\S+) ([-\d.]+)(?: ([-\d.]+))?\)', pad_rotation, new)
        if n != len(children(node, 'pad')):
            raise ValueError('Check all rear pad angles')
        new_pose = f'(at {pose[1]} {pose[2]} {(float((pose[3:] or [0])[0]) + 180) % 360:g})'
        source = source.replace(fp, prefix + new_pose + new, 1)
        count += 1
    if count != 77:
        raise ValueError(f'Review changed rear component population {count}')
    return source
