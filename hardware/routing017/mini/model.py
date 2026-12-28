"""#17 B0 board fit study. Only the trial board is modified in memory."""
import csv
from collections import defaultdict
from pathlib import Path
import xml.etree.ElementTree as ET

import pcbnew as k

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
CAD = ROOT / 'hardware/rev-b0/control-routing'
BASE = CAD / 'DRAFT-control-routing-NOT-FOR-FABRICATION.kicad_pcb'
INVENTORY = ROOT / 'manufacturing/b0-component-inventory-DRAFT.csv'
LIB = HERE / 'Mini017.pretty'
MOTORS = {f'TP{x}{y}0' for x in range(1, 5) for y in range(3)}
MOUNTS = {'H1', 'H2', 'H3', 'H4'}
ANCHORS = MOTORS | {'U503', 'U504', 'U102', 'C201', 'C202', 'C203', 'J601'}
GAP = 150  # micrometres


def check(test, msg):
    if not test:
        raise ValueError(msg)


def rows(path):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        yield from csv.DictReader(stream)


def native_box(fp):
    # Use contour vertices throughout. KiCad's polygon BBox adds a display margin.
    court = fp.GetCourtyard(fp.GetLayer())
    check(court.OutlineCount() == 1 and not court.HasHoles(), 'Courtyard ' + fp.GetReference())
    points = [court.CVertex(i) for i in range(court.VertexCount())]
    return (min(p.x for p in points), min(p.y for p in points),
            max(p.x for p in points), max(p.y for p in points))


def size(fp):
    x, y, r, b = native_box(fp)
    return ((r-x+999)//1000, (b-y+999)//1000)


def move(fp, x, y, face, turn):
    if face:
        fp.Flip(fp.GetPosition(), k.FLIP_DIRECTION_TOP_BOTTOM)
    fp.SetOrientationDegrees(90 * turn)
    a, b, _, _ = native_box(fp)
    pt = fp.GetPosition()
    fp.SetPosition(k.VECTOR2I(pt.x + x*1000-a, pt.y + y*1000-b))


def read_map():
    items = {r['reference']: r for r in rows(INVENTORY) if r['on_board'] == '1'}
    changes, fets = {}, {}
    for name in ('passives', 'access', 'fets'):
        for r in rows(HERE / (name + '.csv')):
            ref = r['reference']
            check(ref in items and ref not in changes, 'Unknown or repeated site ' + ref)
            if not r['file']:
                continue
            if name == 'fets':
                fets[ref] = r
            path = LIB / r['file']
            check(path.is_file() and path.resolve().parent == LIB, 'Missing trial land ' + str(path))
            changes[ref] = path
    # Keep the original load capacitor lands and C1012. Retain the larger
    # nominal cases for all six 10 uF application holds and the C325 X7R.
    for ref in ('C318','C319','C1012'):
        del changes[ref]
    for ref in ('C1318','C1319','C1322','C1323','C315','C903','C325'):
        changes[ref] = LIB / 'C0603.kicad_mod'
    check(len(items) == 535 and len(fets) == 24, 'Review population')
    return items, changes, fets


def read_xml(path, items, fets):
    result = defaultdict(dict)
    count = 0
    data = ET.parse(path)
    for net in data.findall('nets/net'):
        name = net.attrib['name']
        for node in net.findall('node'):
            ref, pin = node.attrib['ref'], node.attrib['pin']
            if ref == 'IF1':
                continue
            check(ref in items, 'Unknown terminal ' + ref)
            if ref in fets:
                change = fets[ref]
                check(name == change[{'1':'gate_net','2':'source_net','3':'drain_net'}[pin]], ref)
                ref, pin = change['merged_into'] or ref, change['old_' + pin + '_to']
            if ref == 'U1301' and pin == 'M15':
                name = name.replace('JTDO/TRACESWO', 'JTDO{slash}TRACESWO')
            check(pin not in result[ref], 'Aliased terminal ' + ref + '.' + pin)
            result[ref][pin] = name
            count += 1
    check(len(result) == 523 and count == 1687, 'Wrong netlist')
    return result


def setup():
    items, changes, fets = read_map()
    board = k.LoadBoard(str(BASE))
    old = {fp.GetReference(): fp for fp in board.GetFootprints()}
    cn = board.GetConnectivity()
    fixed = {r for r, fp in old.items() if any(cn.GetConnectedTracks(p) for p in fp.Pads())}
    check(len(fixed) == 65 and not changes.keys() & fixed, 'Review routed components')
    check(len(board.GetTracks()) == 259 and len(old) == 169, 'Review parent board')
    trial = {}
    for ref, item in sorted(items.items()):
        if ref in fets and fets[ref]['merged_into']:
            continue
        if ref in old and ref not in changes and ref in fixed | ANCHORS | {'Y101','C601','L1501'}:
            trial[ref] = old[ref]
            continue
        file = changes.get(ref, (ROOT / item['footprint_path']).resolve())
        if ref not in changes and file.stem in ('C_0402_1005Metric', 'R_0402_1005Metric'):
            # Same copper as the standard part, with the two body strokes on Fab.
            file = CAD / 'footprints' / file.parent.name / file.name
        check(file.is_file() and ROOT in file.parents, ref + ' needs geometry')
        fp = k.FootprintLoad(str(file.parent), file.stem)
        check(fp is not None, str(file))
        fp.SetReference(ref)
        fp.SetValue(fets[ref]['mpn'] if ref in fets else item['value'])
        fp.SetFPID(k.LIB_ID('Mini017' if ref in changes else item['footprint'].split(':')[0], file.stem))
        fp.SetDNP(item['dnp'] == '1')
        if item['fitted_per_board'] == '0' and item['dnp'] != '1':
            fp.SetAttributes(fp.GetAttributes() | k.FP_EXCLUDE_FROM_BOM | k.FP_EXCLUDE_FROM_POS_FILES)
        board.Add(fp)
        if ref in ANCHORS:
            check(ref in old and old[ref].GetLayer() == k.F_Cu, 'Unexpected anchor ' + ref)
            fp.SetPosition(old[ref].GetPosition())
            fp.SetOrientationDegrees(old[ref].GetOrientationDegrees())
        trial[ref] = fp
    for ref, fp in old.items():
        if ref not in MOUNTS and (ref not in trial or trial[ref] is not fp):
            board.Delete(fp)
    check(len(trial) == 523, 'Trial population')
    # Same local SOT765 lands as the parent. Shift pin-one ink only, towards pin 1.
    flip = trial['U2402']
    check(flip.GetLayer() == k.B_Cu and flip.GetOrientationDegrees() == 180, 'U2402 pose')
    mark, = [g for g in flip.GraphicalItems() if g.GetLayer() == k.B_SilkS]
    check(tuple(mark.GetCenter()) == (123025000,106062500), 'U2402 mark')
    mark.SetCenter(k.VECTOR2I_MM(123.07,106.335))
    mark.SetEnd(k.VECTOR2I_MM(122.995,106.335))
    mark.SetWidth(k.FromMM(.15))
    flip.SetFPID(k.LIB_ID('Mini017','Nexperia_SOT765-1_DRAFT'))
    return board, trial, fixed, items, changes, fets
