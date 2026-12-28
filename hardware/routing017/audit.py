"""Verify each added control connection against native KiCad copper and schematic pins."""
import argparse
import csv
from collections import Counter, defaultdict
from pathlib import Path
import xml.etree.ElementTree as ET

import pcbnew as k
from route_controls import BOARD, PARENT, ROOT, paths
from u1701_cluster import POSES
from gyro_cluster import CAPS, MOVES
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


def check_population(board, xml):
    # KiCad truncates reports of missing footprints. Count actual refs separately.
    with (ROOT / 'manufacturing/b0-component-inventory-DRAFT.csv').open(newline='', encoding='utf-8') as src:
        rows = [r for r in csv.DictReader(src) if r['on_board'] == '1']
    inventory = {r['reference']: r for r in rows}
    fitted = {r for r, row in inventory.items() if row['fitted_per_board'] == '1'}
    placed = {f.GetReference(): f for f in board.GetFootprints()}
    require(len(placed) == len(board.GetFootprints()) and len(rows) == len(inventory), 'Duplicate reference')
    require(placed.keys() - inventory.keys() == {'H1', 'H2', 'H3', 'H4'}, 'Unexpected mechanical reference')
    native = {c.get('ref'): c for c in xml.findall('components/comp')}
    for ref in placed.keys() & inventory.keys():
        require(placed[ref].GetFPIDAsString() == inventory[ref]['footprint'] == native[ref].findtext('footprint'),
                'Review footprint assignment at ' + ref)
    for ref, (pos, angle, module, mpn) in CAPS.items():
        fp = placed[ref]
        require(ref in fitted and inventory[ref]['production_approved'] == 'NO' and
                inventory[ref]['candidate_mpn'] == native[ref].findtext("fields/field[@name='MPN']") ==
                {f.GetName(): f.GetText() for f in fp.GetFields()}.get('MPN') == mpn, 'Review candidate identity at ' + ref)
        require(fp.GetLayer() == k.F_Cu and tuple(fp.GetPosition()) == tuple(round(t * 1e6) for t in pos)
                and (fp.GetOrientationDegrees() - angle) % 360 == 0, 'Review capacitor pose at ' + ref)
        require(fp.GetValue() == native[ref].findtext('value') == inventory[ref]['value'], 'Wrong value at ' + ref)
        w, h, dx = (700000, 700000, 700000) if ref == 'C202' else (400000, 500000, 400000)
        for number, sign in [('1', -1), ('2', 1)]:
            pad = fp.FindPadByNumber(number)
            require(pad.GetShape() == k.PAD_SHAPE_RECT and tuple(pad.GetSize()) == (w, h)
                    and tuple(pad.GetFPRelativePosition()) == (sign * dx, 0), 'Recheck supplier lands at ' + ref)
    print(f'Placed {len(placed.keys() & inventory.keys())}/{len(inventory)} board sites, '
          f'{len(placed.keys() & fitted)}/{len(fitted)} fitted. Missing {len(fitted - placed.keys())} fitted.')


def audit(native_xml, original, candidate):
    parent, board = [k.LoadBoard(str(p.resolve(strict=True))) for p in (original, candidate)]
    xml = ET.parse(native_xml)
    check_population(board, xml)
    native_nets = {n.get('name'): {f"{p.get('ref')}.{p.get('pin')}" for p in n.findall('node')
                                   if not p.get('ref').startswith('#')}
                   for n in xml.findall('nets/net')}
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
            expected[net, layer, round(float(row['width_mm']) * 1e6), *sorted((start, end))] = 1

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
    added = {f'{ref}.{pin}' for ref in CAPS for pin in ('1', '2')}
    require(pads.keys() == parent_pads.keys() | added and added.isdisjoint(parent_pads),
            'Expected just six new bypass lands')
    moved = {ref for ref, _, _, _ in POSES + MOVES}
    for ref, q in parent_pads.items():
        p = pads[ref]
        def geometry(item):
            return (item.GetNetname(), item.GetShape(), tuple(item.GetSize()),
                    tuple(item.GetLayerSet().Seq()), tuple(item.GetDrillSize()))
        require(geometry(p) == geometry(q), f'Pad definition changed at {ref}')
        if p.GetParentFootprint().GetReference() not in moved:
            require(tuple(p.GetPosition()) == tuple(q.GetPosition()) and
                    (p.GetOrientationDegrees() - q.GetOrientationDegrees() -
                     (180 if p.GetParentFootprint().GetLayer() == k.B_Cu else 0)) % 360 == 0, f'Pad moved at {ref}')
    for ref, _, pos, angle in POSES + MOVES:
        fp = board.FindFootprintByReference(ref)
        if fp.GetLayer() == k.B_Cu:
            angle += 180
        require(tuple(fp.GetPosition()) == tuple(round(t*1e6) for t in pos) and
                (fp.GetOrientationDegrees() - angle) % 360 == 0, f'Incorrect pose at {ref}')
    # Each row must merge two previously separate islands. Verify every pad
    # group, including external loads on the partially routed supply nets.
    groups = {ref: {ref} for ref in added}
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
        if net in ('GND', 'AI_PRIMARY_VIN', '1V8_AI_AON', '+3V3_FC', '1V8_AI_AUX', 'AI_AUX_ENABLE_FROM_SEQUENCER'):
            require(refs <= native_nets[net], f'Invalid local supply terminals on {net}')
        else:
            require(refs == native_nets[net], f'{net} differs from the native schematic')
    for ref, group in groups.items():
        if ref == min(group):
            require(linked(board, pads[ref]) == group,
                    f'Copper island at {ref} differs from the planned connections')
    # Independent of edited route CSVs. Require the actual local paths.
    for anchor, loads in {
        'U102.8': {'C201.1', 'C202.1', 'C203.1', 'U102.5', 'U101.1', 'U101.48'},
        'U102.6': {'C201.2', 'C202.2', 'C203.2', 'U102.7'},
        'U320.5': {'U320.3', 'C320.2', 'C321.2', 'C322.2', 'R321.2', 'R323.2'},
        'U320.6': {'L320.1'}, 'U320.7': {'C320.1'}, 'U320.8': {'R322.1'},
        'U320.2': {'R320.2', 'R321.1', 'C323.2'}, 'U320.1': {'R323.1'},
        'L320.2': {'C321.1', 'C322.1', 'C323.1', 'R320.1'},
    }.items():
        require(loads <= linked(board, pads[anchor]), 'Missing local copper from ' + anchor)
    require('U610.6' in native_nets['+3V3_FC'], 'Review FC rail source')
    if 'U610.6' not in linked(board, pads['U102.8']):
        print('HOLD: local FC supply has no board path to regulator U610.6.')
    before, after = [b.GetConnectivity().GetUnconnectedCount(False) for b in (parent, board)]
    require(before + len(added) - after == len(plan), f'Open count mismatch {before} to {after}')
    print(f'KiCad {k.GetBuildVersion()}: {len(names)} schematic nets, {len(plan)} connections, '
          f'{sum(expected.values())} added tracks. Native opens {before} + {len(added)} new pads -> {after}.')
    return report_gyro(board)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('native_xml', type=Path)
    parser.add_argument('--parent', type=Path, default=PARENT)
    parser.add_argument('--board', type=Path, default=BOARD)
    parser.add_argument('--require-gyro-clear', action='store_true',
                        help='retained for compatibility, gyro clearance is now required by default')
    args = parser.parse_args()
    if audit(args.native_xml, args.parent, args.board):
        raise SystemExit(2)
