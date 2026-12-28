"""Independent KiCad 10 audit of a routed study against its exact placement parent."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys

import pcbnew as k

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from gyro_projection import projection

OUTER = ((k.F_Cu, k.F_Mask), (k.B_Cu, k.B_Mask))
PLANES = {k.In1_Cu, k.In2_Cu, k.In4_Cu}
GAP = 90000  # nm, via annulus to expanded mask or pad edge


def require(ok, message):
    if not ok:
        raise ValueError(message)


def stack(board):
    return tuple((layer, board.GetLayerName(layer), board.GetLayerType(layer))
                 for layer in board.GetEnabledLayers().CuStack())


def edges(board):
    result = Counter()
    for item in board.GetDrawings():
        if item.GetLayer() == k.Edge_Cuts:
            require(item.GetShape() == k.SHAPE_T_SEGMENT, 'Review non-segment outline')
            result[tuple(sorted((tuple(item.GetStart()), tuple(item.GetEnd()))))] += 1
    return result


def parts(board):
    result = {}
    for f in board.GetFootprints():
        r = f.GetReference()
        require(r not in result, 'Duplicate reference ' + r)
        pads = Counter()
        for p in f.Pads():
            require(p.GetShape() in (k.PAD_SHAPE_RECT, k.PAD_SHAPE_ROUNDRECT, k.PAD_SHAPE_CIRCLE),
                    'Review new pad shape on ' + r)
            require(bool(p.GetNumber()) == bool(p.GetNetname()), 'Missing or unexpected pad net on ' + r)
            pads[p.GetNumber(), p.GetNetname(), tuple(p.GetPosition()), p.GetOrientationDegrees(),
                 tuple(p.GetLayerSet().Seq()), tuple(p.GetSize()), tuple(p.GetOffset()),
                 p.GetAttribute(), p.GetShape(), p.GetRoundRectCornerRadius(),
                 p.GetDrillShape(), tuple(p.GetDrillSize()),
                 tuple(p.GetSolderMaskExpansion(m) for _, m in OUTER)] += 1
        result[r] = (f.GetFPIDAsString(), f.GetValue(), f.GetLayer(), tuple(f.GetPosition()),
                     f.GetOrientationDegrees(), f.GetAttributes(), f.IsDNP(), pads)
    return result


def copper(item):
    net = item.GetNetname()
    require(net and item.GetNetCode() > 0, 'Orphan copper without assigned net')
    if item.GetClass() == 'PCB_VIA':
        first, last = item.TopLayer(), item.BottomLayer()
        return ('via', net, tuple(item.GetPosition()), first, last, item.GetViaType(),
                item.GetDrillValue(), item.GetWidth(first), item.GetWidth(last))
    require(item.GetClass() == 'PCB_TRACK', 'Review unsupported copper')
    return ('track', net, item.GetLayer(), item.GetWidth(),
            *sorted((tuple(item.GetStart()), tuple(item.GetEnd()))))


def planes(board):
    rows = {}
    for z in board.Zones():
        if z.GetIsRuleArea():
            continue
        require(z.GetNetname() == 'GND' and z.IsFilled() and not z.NeedRefill(), 'Review ground zone fill')
        require(len(list(z.GetLayerSet().CuStack())) == 1, 'Review combined plane layers')
        for layer in z.GetLayerSet().CuStack():
            require(layer in PLANES and layer not in rows, 'Review plane stack or overlapping zones')
            require(z.HasFilledPolysForLayer(layer), 'Missing zone polygons')
            poly = z.GetFilledPolysList(layer)
            count = poly.OutlineCount()
            require(count and poly.Area() > 0, 'Empty ground plane')
            isolated = sum(z.IsIsland(layer, i) for i in range(count))
            rows[layer] = (count, isolated, poly.Area())
    return {board.GetLayerName(layer): dict(regions=count, isolated=isolated, mm2=round(area/1e12, 6))
            for layer, (count, isolated, area) in rows.items()}


def connectivity(board):
    board.BuildConnectivity()
    c = board.GetConnectivity()
    labels = {p.m_Uuid.AsString(): f.GetReference()+'.'+p.GetNumber()
              for f in board.GetFootprints() for p in f.Pads() if p.GetNumber()}
    zone_layers = {z.m_Uuid.AsString(): board.GetLayerName(next(iter(z.GetLayerSet().CuStack())))
                   for z in board.Zones() if not z.GetIsRuleArea()}
    ground = []
    items = {}
    for p in [p for f in board.GetFootprints() for p in f.Pads() if p.GetNumber()] + list(board.GetTracks()):
        uid = p.m_Uuid.AsString()
        require(uid not in items, 'Repeated board item UUID')
        items[uid] = p
    unseen = set(items)
    sizes = defaultdict(list)
    for uid, item in items.items():
        if uid not in unseen:
            continue
        name = item.GetNetname()
        # KiCad traverses the filled regions. Never merge disconnected regions
        # by the shared UUID of the zone object that owns them.
        component = set()
        touched = Counter()
        for obj in c.GetConnectedItems(item):
            require(obj.GetNetname() == name, 'Mixed nets in ' + name)
            if obj.GetClass() == 'ZONE':
                touched[zone_layers[obj.m_Uuid.AsString()]] += 1
            else:
                component.add(obj.m_Uuid.AsString())
        require(uid in component and component <= unseen, 'Inconsistent island on ' + name)
        unseen.difference_update(component)
        names = sorted(labels[i] for i in component if i in labels)
        sizes[name].append(len(names))
        if name == 'GND':
            ground.append((len(names), names, dict(touched)))
    require(not unseen, 'Missed copper')
    native = c.GetUnconnectedCount(False)
    require(sum(len(v)-1 for v in sizes.values()) == native, 'Island totals disagree with KiCad')
    ground.sort(key=lambda row: (-row[0], row[1], sorted(row[2].items())))
    return {name: sorted(a, reverse=True) for name, a in sizes.items()}, native, ground


def summary(sizes, native, ground):
    return dict(native_opens=native, physical_lands=sum(map(sum, sizes.values())),
                nets=len(sizes), single_land=sum(sum(a) == 1 for a in sizes.values()),
                closed_multiple_land=sum(len(a) == 1 and sum(a) > 1 for a in sizes.values()),
                open_nets=sum(len(a) > 1 for a in sizes.values()),
                copper_groups_without_lands=sum(a.count(0) for a in sizes.values()),
                ground=dict(lands=sum(sizes['GND']), islands=len(sizes['GND']),
                            largest_lands=ground[0][0], largest_zone_contacts=ground[0][2],
                            other_islands_touching_zones=sum(bool(g[2]) for g in ground[1:]),
                            island_land_counts=sorted(Counter(sizes['GND']).items())))


def mask_clearance(board, vias):
    # Check every exposed face of each new via. Include unnumbered lands,
    # nonplated drills and graphics on mask. Paste-only apertures are excluded.
    surfaces = defaultdict(list)
    def target(obj, name, layer, margin):
        box = obj.GetBoundingBox()
        return (box.GetLeft()-margin, box.GetRight()+margin,
                box.GetTop()-margin, box.GetBottom()+margin,
                name, obj.GetEffectiveShape(layer), margin)
    for cu, mask in OUTER:
        for f in board.GetFootprints():
            r = f.GetReference()
            for p in f.Pads():
                if p.IsOnLayer(cu) or p.IsOnLayer(mask):
                    margin = max(0, p.GetSolderMaskExpansion(mask)) if p.IsOnLayer(mask) else 0
                    surfaces[cu].append(target(p, r+'.'+(p.GetNumber() or '-'), cu, margin))
            for d in f.GraphicalItems():
                if d.GetLayer() == mask:
                    surfaces[cu].append(target(d, r+'.mask', mask, 0))
        for d in board.GetDrawings():
            if d.GetLayer() == mask:
                surfaces[cu].append(target(d, 'board.mask', mask, 0))
    tightest = None
    conflicts = []
    for via in vias:
        pos = via.GetPosition()
        for cu, _ in OUTER:
            if not via.IsOnLayer(cu):
                continue
            radius = via.GetWidth(cu)//2
            x, y = pos
            for l, r, t, b, name, shape, margin in surfaces[cu]:
                if tightest and max(l-x, x-r, t-y, y-b) > radius + max(tightest[0], GAP):
                    continue
                dist = shape.Distance(pos) - margin - radius
                if (tightest is not None and dist >= tightest[0]) and dist >= GAP:
                    continue
                detail = (dist, name, board.GetLayerName(cu), via.GetNetname(), tuple(pos))
                if tightest is None or detail < tightest:
                    tightest = detail
                if dist < GAP:
                    conflicts.append(detail)
    return dict(vias_checked=len(vias), minimum_nm=None if tightest is None else tightest[0],
                limit_nm=GAP, conflicts=sorted(conflicts))


def audit(before, after):
    require(len(stack(before)) == 6 and stack(before) == stack(after), 'Copper stack mismatch')
    require(sum(edges(before).values()) == 8 and edges(before) == edges(after), 'Changed outline')
    a, b = parts(before), parts(after)
    require(a.keys() == b.keys(), 'Footprint population changed')
    for name in sorted(a):
        require(a[name] == b[name], 'Changed pose, geometry, pin, net or attributes on ' + name)
    old = Counter(copper(t) for t in before.GetTracks())
    inherited = Counter(t.GetClass() for t in before.GetTracks())
    added = Counter()
    vias = []
    for t in after.GetTracks():
        key = copper(t)
        if old[key]:
            old[key] -= 1
        else:
            added[key[0]] += 1
            if key[0] == 'via':
                vias.append(t)
    require(not +old, 'Missing inherited tracks/vias')
    left = connectivity(before)
    right = connectivity(after)
    zones = planes(after)
    if zones:
        require(len(zones) == len(PLANES), 'Expected In1, In2, In4 ground')
        require(k.ZONE_FILLER(after).Fill(after.Zones()), 'Zone refill failed')
        refreshed = connectivity(after)
        require(zones == planes(after) and right == refreshed, 'Saved zones changed after native refill')
    overlap, hits, missing = projection(after)
    prior, now = left[0], right[0]
    require(now.keys() == prior.keys(), 'Changed active nets')
    rows = {}
    for name in sorted(now):
        require(sum(prior[name]) == sum(now[name]), 'Changed land count on ' + name)
        if sum(now[name]) > 1 or len(now[name]) != 1:
            rows[name] = [sum(now[name]), len(prior[name])-1, len(now[name])-1]
    check = mask_clearance(after, vias)
    detached = [dict(lands=n, contacts=contact, pads=names) for n, names, contact in right[2][1:]]
    return dict(footprints=len(a), layers=len(stack(after)), parent_copper=len(before.GetTracks()),
                inherited=inherited, ground_outside_largest=detached,
                retained_copper=len(before.GetTracks()), added=added, gyro_conflicts=hits, missing_bypasses=missing,
                gyro_buck_overlap_mm2=overlap, ground_planes=zones, before=summary(*left), after=summary(*right),
                via_mask=check, columns=['lands', 'opens_before', 'opens_after'], by_net=rows)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('before', type=Path)
    parser.add_argument('routed', type=Path)
    args = parser.parse_args()
    report = audit(*(k.LoadBoard(str(p.resolve(strict=True))) for p in (args.before, args.routed)))
    print(json.dumps(report, sort_keys=True, indent=2))
    sys.exit(int(any((report['via_mask']['conflicts'], report['gyro_conflicts'], report['missing_bypasses'], report['gyro_buck_overlap_mm2']))))
