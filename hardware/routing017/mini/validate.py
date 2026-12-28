"""Read-only trial checks using a fresh KiCad XML export. Routing and release remain open."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

import pcbnew as k

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1] / 'rev-b0/control-routing/DRAFT-control-routing-NOT-FOR-FABRICATION.kicad_pcb'
sys.path.insert(0, str(HERE.parent))
from gyro_projection import projection

PHASES = {f'{motor}{phase}': f'E{motor}_PHASE_{letter}'
          for motor in range(1, 5) for phase, letter in enumerate('ABC')}
MOUNTS = {'H1', 'H2', 'H3', 'H4'}
ANCHORS = MOUNTS | {'TP' + p + '0' for p in PHASES} | {
    'U503', 'U504', 'U102', 'C201', 'C202', 'C203', 'J601'}


def require(test, reason):
    if not test:
        raise ValueError(reason)


def terminals(xml):
    doc = ET.parse(xml)
    parts = doc.findall('components/comp')
    population = {p.attrib['ref']: p for p in parts}
    excluded = {r for r, p in population.items() if p.find("property[@name='exclude_from_board']") is not None}
    require(len(parts) == len(population) == 536 and excluded == {'IF1'}, 'Review schematic population')
    source = {}
    for net in doc.findall('nets/net'):
        for node in net.findall('node'):
            key = node.attrib['ref'], node.attrib['pin']
            require(key not in source and key[0] in population, f'Invalid XML terminal {key}')
            if key[0] != 'IF1':
                source[key] = net.attrib['name']
    require(len(source) == 1687 and {r for r, p in source} == population.keys() - excluded,
            'Incomplete on-board XML pins')
    with (HERE / 'fets.csv').open(newline='', encoding='utf-8-sig') as stream:
        rows = list(csv.DictReader(stream))
    crosswalk = {r['reference']: r for r in rows}
    require(len(rows) == len(crosswalk) == 24, 'Duplicate or missing FET')
    # Independent check of Vishay 62934. Both exposed lands repeat their respective drain.
    mapping = {}
    for phase, drain in PHASES.items():
        keep = 'Q' + phase + '1'
        for suffix, new, source_net, gate in [('1', '543', 'VBAT', 'H'), ('2', '216', 'GND', 'L')]:
            ref = 'Q' + phase + suffix
            row = crosswalk[ref]
            require(row['merged_into'] == ('' if ref == keep else keep), 'FET pair ' + ref)
            nets = (drain.replace('PHASE', 'GATE') + '_' + gate, source_net, drain)
            for pin, dest, name, field in zip('123', new, nets, ('gate_net', 'source_net', 'drain_net')):
                require(row['old_' + pin + '_to'] == dest and row[field] == source[ref, pin] == name,
                        f'FET assignment {ref}.{pin}')
                mapping[ref, pin] = (keep, dest)
    expected = {mapping.get(key, key): name for key, name in source.items()}
    require(len(expected) == len(source), 'Terminal collision')
    dnp = {r for r, p in population.items() if p.find("property[@name='dnp']") is not None}
    return expected, dnp


def outline(board):
    edges = [i for i in board.GetDrawings() if i.GetLayer() == k.Edge_Cuts]
    require(len(edges) == 8 and all(i.GetClass() == 'PCB_SHAPE' and i.GetShape() == k.SHAPE_T_SEGMENT
                                    for i in edges), 'Review chamfered outline')
    require(not any(i.GetLayer() == k.Edge_Cuts for f in board.GetFootprints() for i in f.GraphicalItems()),
            'Additional footprint cutout')
    pts = [tuple(p) for e in edges for p in (e.GetStart(), e.GetEnd())]
    require(all(max(c) - min(c) == 40_000_000 for c in zip(*pts)), 'Board span is not 40 mm square')
    return Counter(tuple(sorted((tuple(e.GetStart()), tuple(e.GetEnd())))) for e in edges)


def copper(board):
    tracks, vias = Counter(), Counter()
    for t in board.GetTracks():
        if t.GetClass() == 'PCB_VIA':
            vias[t.GetNetname(), tuple(t.GetPosition()), t.TopLayer(), t.BottomLayer(),
                 t.GetViaType(), t.GetDrillValue(), t.GetWidth(t.TopLayer())] += 1
        else:
            require(t.GetClass() == 'PCB_TRACK', 'Review copper primitive')
            tracks[t.GetNetname(), t.GetLayer(), t.GetWidth(),
                   *sorted((tuple(t.GetStart()), tuple(t.GetEnd())))] += 1
    return tracks, vias


def check_pair(fp):
    # Front view, nm. Check both exposed drain aliases even on a flipped package.
    pads = Counter()
    for pad in fp.Pads():
        x, y = pad.GetFPRelativePosition()
        pads[pad.GetNumber(), x, -y if fp.IsFlipped() else y] += 1
    perimeter = [(n, x, y) for row, y in [('123', 912500), ('654', -912500)]
                 for n, x in zip(row, (-650000, 0, 650000))]
    require(pads == Counter(perimeter + [('6', -466500, 0), ('3', 466500, 0)]),
            'Review Vishay pin placement on ' + fp.GetReference())


def mounting(fp):
    court = fp.GetCourtyard(k.F_Cu)
    return ([(tuple(p.GetPosition()), tuple(p.GetDrillSize()), p.GetAttribute()) for p in fp.Pads()],
            sorted(tuple(court.CVertex(i)) for i in range(court.VertexCount())))


def validate(candidate, xml):
    expected, dnp = terminals(xml)
    base, board = (k.LoadBoard(str(p.resolve(strict=True))) for p in (BASE, candidate))
    require(board.GetCopperLayerCount() == base.GetCopperLayerCount() == 6, 'Review layer stack')
    require(outline(board) == outline(base), 'Changed board outline')
    parts = {f.GetReference(): f for f in board.GetFootprints()}
    refs = {r for r, p in expected}
    require(len(parts) == len(board.GetFootprints()), 'Duplicate PCB reference')
    require(len(refs) == 523 and parts.keys() == refs | MOUNTS,
            f'Missing {sorted(refs - parts.keys())}, extra {sorted(parts.keys() - refs - MOUNTS)}')
    require({r for r, f in parts.items() if f.IsDNP()} == dnp, 'Changed DNP population')
    for ref in sorted(ANCHORS):
        old, new = base.FindFootprintByReference(ref), parts[ref]
        require(tuple(old.GetPosition()) == tuple(new.GetPosition()) and old.GetLayer() == new.GetLayer()
                and (old.GetOrientationDegrees() - new.GetOrientationDegrees()) % 360 == 0, 'Moved anchor ' + ref)
        if ref in MOUNTS:
            require(mounting(old) == mounting(new), 'Changed mount drill or courtyard ' + ref)
    counts = Counter()
    for ref, fp in parts.items():
        for p in fp.Pads():
            pin, net = p.GetNumber(), p.GetNetname()
            if not pin:
                require(not net, 'Unnamed pad with net on ' + ref)
                continue
            key = ref, pin
            require(p.IsOnLayer(fp.GetLayer()), f'No copper on component face at {ref}.{pin}')
            if key == ('U1301', 'M15'):
                net = net.replace('JTDO{slash}TRACESWO', 'JTDO/TRACESWO')
            require(net and expected.get(key) == net, f'{ref}.{pin} expected {expected.get(key)}, found {net}')
            counts[key] += 1
    require(counts.keys() == expected.keys(), f'Missing pins {sorted(expected.keys() - counts.keys())}')
    for phase in PHASES:
        check_pair(parts['Q' + phase + '1'])
    result = dict(on_board=535, trial_electrical=len(refs), mounts=len(MOUNTS), fixed=len(ANCHORS),
                  pins=len(counts), numbered_lands=sum(counts.values()), dnp=len(dnp), board_mm=[40, 40])
    for kind, old, new in zip(('tracks', 'vias'), copper(base), copper(board)):
        result[kind] = dict(original=sum(old.values()), retained=sum((old & new).values()), trial=sum(new.values()))
        require(old == new, 'Unexpected copper geometry change in ' + kind)
    board.BuildConnectivity()
    result['unconnected'] = board.GetConnectivity().GetUnconnectedCount(False)
    # The stock front mounting courtyard extends beyond the original 6 mm reservation.
    result['front_mount_gaps_under_0.15_mm'] = sorted(
        (h, r) for h in MOUNTS for r in refs if parts[r].GetLayer() == k.F_Cu
        and parts[h].GetCourtyard(k.F_Cu).Collide(parts[r].GetCourtyard(k.F_Cu), 150000))
    overlap, hits, missing = projection(board)
    result['gyro'] = dict(buck_overlap_mm2=overlap, foreign_copper_hits=len(hits), missing_bypasses=missing)
    require(overlap == 0 and not hits and not missing, 'Gyro projection failed')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('candidate', type=Path)
    parser.add_argument('xml', type=Path)
    args = parser.parse_args()
    print(json.dumps(validate(args.candidate, args.xml), indent=2))
