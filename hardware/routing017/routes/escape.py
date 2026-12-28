"""Read-only geometric obstruction check for the Nuron U1301 placement, KiCad 10."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from math import hypot, sqrt
from pathlib import Path

import pcbnew as k


# The exact two coordinate-scoped CAM_PCLK rules inherited from control-routing.
P13_RULES = 'c4922bb21220e89aea8c87c9ce01848d45a19ad2d7e2b77d0f9083837946307f'
PITCH = 500000   # nm
RADIUS = 125000


def check(ok, why):
    if not ok:
        raise ValueError(why)


def report(path):
    project = json.loads(path.with_suffix('.kicad_pro').read_text())
    settings = project['board']['design_settings']
    rules = settings['rules']
    netclasses = project['net_settings']['classes']
    check(len(netclasses) == 1 and netclasses[0]['name'] == 'Default', 'Review net classes')
    digest = sha256(path.with_suffix('.kicad_dru').read_bytes().replace(b'\r\n', b'\n')).hexdigest()
    check(digest == P13_RULES and not settings['drc_exclusions'], 'Review rules and exclusions')
    b = k.LoadBoard(str(path.resolve(strict=True)))
    b.BuildConnectivity()
    cn = b.GetConnectivity()
    f = b.FindFootprintByReference('U1301')
    check(f and f.GetLayer() == k.F_Cu and len(list(f.Pads())) == 142, 'Review BGA')
    check(f.GetLocalClearance() is None, 'Review BGA clearance override')
    width = k.FromMM(rules['min_track_width'])
    space = k.FromMM(netclasses[0]['clearance'])
    via = k.FromMM(min(rules['min_microvia_diameter'], rules['min_via_diameter']))
    check((width, space, via) == (200000, 200000, 300000), 'Recalculate for new rules')
    grid = {}
    for p in f.Pads():
        check(p.GetShape() == k.PAD_SHAPE_CIRCLE and tuple(p.GetSize()) == (2*RADIUS,)*2
              and tuple(p.GetOffset()) == (0, 0) and p.GetAttribute() == k.PAD_ATTRIB_SMD
              and list(p.GetLayerSet().CuStack()) == [k.F_Cu] and p.GetLocalClearance() is None
              and p.GetOwnClearance(k.F_Cu) == space, 'Review land ' + p.GetNumber())
        grid[tuple(p.GetPosition())] = p
    check(len(grid) == 142, 'Overlapping BGA centres')
    small = [(t.GetNetname(), tuple(t.GetStart()), tuple(t.GetEnd()), t.GetWidth(), t.GetLayer())
             for t in b.GetTracks() if t.GetClass() != 'PCB_VIA' and t.GetWidth() < width]
    check(small == [('CAM_PCLK', (115750000, 121000000), (115250000, 120500000), 120000,
                     k.F_Cu)], 'Review the P13 exception')
    limit = RADIUS + space
    half_side = PITCH / sqrt(2)
    trace_radius = width / 2
    crossing = hypot(half_side, trace_radius)
    farthest = sqrt(max(PITCH**2 + r*r - sqrt(2)*PITCH*r for r in (RADIUS, PITCH)))
    check(crossing < limit+trace_radius and farthest < limit+via/2, 'Obstruction test failed')
    net_sizes = Counter(p.GetNetname() for fp in b.GetFootprints() for p in fp.Pads() if p.GetNumber())
    offsets = [(0, -PITCH), (PITCH, 0), (0, PITCH), (-PITCH, 0)]
    trapped, same, exempt = {}, {}, []
    for (x, y), p in sorted(grid.items(), key=lambda item: item[1].GetNumber()):
        name, number = p.GetNetname(), p.GetNumber()
        if net_sizes[name] < 2:
            continue
        ring = [grid.get((x+dx, y+dy)) for dx, dy in offsets]
        if None in ring:
            continue
        own = [q.GetNumber() for q in ring if q.GetNetname() == name]
        if own:
            same[number] = own
            continue
        if name == 'CAM_PCLK':
            check(number == 'P13', 'Review extra clock ball')
            exempt.append(number)
            continue
        check(len(cn.GetConnectedItems(p)) == 1, 'Review copper already on ' + number)
        trapped[number] = dict(net=name, lands=net_sizes[name], position_nm=[x, y],
                               north_east_south_west={q.GetNumber(): q.GetNetname() for q in ring})
    check(exempt == ['P13'] and set(trapped) == {'B2','B14','C14','N14','P2','P3'},
          'Review changed ring population')
    return dict(trapped=trapped, same_net_neighbours=same, named_exception=exempt,
                track_crossing_bound_mm=crossing/1e6, track_required_mm=(limit+trace_radius)/1e6,
                via_off_pad_bound_mm=farthest/1e6, via_required_mm=(limit+via/2)/1e6,
                scope='Round tracks and off-pad circular vias, ordinary rules. No top-side pours.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('board', type=Path)
    print(json.dumps(report(parser.parse_args().board), indent=2))
