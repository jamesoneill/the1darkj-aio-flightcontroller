"""Verify each added control connection against native KiCad copper and schematic pins."""
import argparse
from collections import Counter, defaultdict
from pathlib import Path
import xml.etree.ElementTree as ET

import pcbnew as k
from route_controls import BOARD, PARENT, paths
from u1701_cluster import POSES
from gyro_projection import report as report_gyro


def require(condition, message):
    if not condition:
        raise ValueError(message)


def terminal(pad):
    return f'{pad.GetParentFootprint().GetReference()}.{pad.GetNumber()}'


def linked(board, pad):
    items = list(board.GetConnectivity().GetConnectedItems(pad))
    require(all(i.GetNetname() == pad.GetNetname() for i in items),
            f'Wrong net on copper from {terminal(pad)}')
    return {terminal(i) for i in items if i.GetClass() == 'PAD'}


def audit(native_xml, original, candidate):
    parent, board = [k.LoadBoard(str(p.resolve(strict=True))) for p in (original, candidate)]
    native_nets = {n.get('name'): {f"{p.get('ref')}.{p.get('pin')}" for p in n.findall('node')
                                   if not p.get('ref').startswith('#')}
                   for n in ET.parse(native_xml).findall('nets/net')}
    pads = {terminal(p): p for p in board.GetPads()}
    plan = paths()
    names = defaultdict(set)
    expected = Counter()
    for row in plan:
        net = row['net']
        layer = board.GetLayerID(row['layer'])
        points = [tuple(round(float(v) * 1e6) for v in xy.split())
                  for xy in row['path_mm'].split(' / ')]
        for ref, point in ((row['from_pad'], points[0]), (row['to_pad'], points[-1])):
            pad = pads[ref]
            require(pad.GetNetname() == net and pad.IsOnLayer(layer) and
                    tuple(pad.GetPosition()) == point, f'{net} does not land on {ref}')
            names[net].add(ref)
        for start, end in zip(points, points[1:]):
            expected[net, layer, round(float(row['width_mm']) * 1e6), *sorted((start, end))] += 1

    def copper(b):
        return Counter((t.GetNetname(), t.GetLayer(), t.GetWidth(),
                        *sorted((tuple(t.GetStart()), tuple(t.GetEnd()))))
                       for t in b.GetTracks() if t.GetClass() == 'PCB_TRACK')

    def vias(b):
        return Counter((t.GetNetname(), tuple(t.GetPosition()), t.TopLayer(), t.BottomLayer(),
                        t.GetViaType(), t.GetDrillValue(), t.GetWidth(t.TopLayer()))
                       for t in b.GetTracks() if t.GetClass() == 'PCB_VIA')

    for b in (parent, board):
        require(b.GetCopperLayerCount() == 6 and not b.Zones(), 'Layer/zone configuration changed')
        require(all(t.GetClass() in ('PCB_TRACK', 'PCB_VIA') for t in b.GetTracks()),
                'Unexpected copper primitive')
    require(copper(board) == copper(parent) + expected, 'Copper delta differs from routing plan')
    require(vias(board) == vias(parent), 'Via geometry changed')
    parent_pads = {terminal(p): p for p in parent.GetPads()}
    require(pads.keys() == parent_pads.keys(), 'Component pads changed')
    moved = {ref for ref, _, _, _ in POSES}
    for ref, p in pads.items():
        q = parent_pads[ref]
        def geometry(item):
            return (item.GetNetname(), item.GetShape(), tuple(item.GetSize()),
                    tuple(item.GetLayerSet().Seq()), tuple(item.GetDrillSize()))
        require(geometry(p) == geometry(q), f'Pad definition changed at {ref}')
        if p.GetParentFootprint().GetReference() not in moved:
            require(tuple(p.GetPosition()) == tuple(q.GetPosition()) and
                    p.GetOrientationDegrees() == q.GetOrientationDegrees(), f'Pad moved at {ref}')
    for ref, _, pos, angle in POSES:
        fp = board.FindFootprintByReference(ref)
        require(tuple(fp.GetPosition()) == tuple(round(t*1e6) for t in pos) and
                (fp.GetOrientationDegrees() - angle) % 360 == 0, f'Incorrect pose at {ref}')
    # Each row must merge two previously separate islands. Verify every pad
    # group, including external loads on the partially routed supply nets.
    groups = {}
    for ref, p in parent_pads.items():
        if p.GetNetname() and ref not in groups:
            group = linked(parent, p)
            require(ref in group, f'Invalid parent island at {ref}')
            groups.update(dict.fromkeys(group, group))
    for row in plan:
        left, right = (groups[row[key]] for key in ('from_pad', 'to_pad'))
        require(left.isdisjoint(right), f"Redundant connection at {row['from_pad']}")
        merged = left | right
        groups.update(dict.fromkeys(merged, merged))
    for net, refs in names.items():
        if net in ('GND', 'AI_PRIMARY_VIN', '1V8_AI_AON'):
            require(refs <= native_nets[net], f'Invalid local supply terminals on {net}')
        else:
            require(refs == native_nets[net], f'{net} differs from the native schematic')
    for ref, group in groups.items():
        if ref == min(group):
            require(linked(board, pads[ref]) == group,
                    f'Copper island at {ref} differs from the planned connections')
    before, after = [b.GetConnectivity().GetUnconnectedCount(False) for b in (parent, board)]
    require(before - after == len(plan), f'Open count mismatch {before} to {after}')
    print(f'KiCad {k.GetBuildVersion()}: {len(names)} schematic nets, {len(plan)} connections, '
          f'{sum(expected.values())} added tracks. Native opens {before} -> {after}.')
    return report_gyro(board)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('native_xml', type=Path)
    parser.add_argument('--parent', type=Path, default=PARENT)
    parser.add_argument('--board', type=Path, default=BOARD)
    parser.add_argument('--require-gyro-clear', action='store_true',
                        help='exit 2 for a gyro projection conflict or missing bypass capacitor')
    args = parser.parse_args()
    if audit(args.native_xml, args.parent, args.board) and args.require_gyro_clear:
        raise SystemExit(2)
