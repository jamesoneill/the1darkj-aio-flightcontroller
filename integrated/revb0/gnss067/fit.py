"""Discrete courtyard screen for U1101 and the passive GNSS antenna socket. No board writer."""
import csv
import hashlib
import json
from pathlib import Path

import pcbnew as k

ROOT = Path(__file__).resolve().parents[3]
BOARD = ROOT / 'hardware/rev-b0/control-routing/DRAFT-control-routing-NOT-FOR-FABRICATION.kicad_pcb'


def xy(point):
    return tuple(round(value / 1e6, 6) for value in point)


def bounds(part):
    box = part.GetCourtyard(part.GetLayer()).BBox()
    if not box.GetWidth():
        box = part.GetBoundingBox(False, False)
    if not box.GetWidth() or not box.GetHeight():
        raise ValueError('Missing extent for ' + part.GetReference())
    return xy(box.GetOrigin()) + xy(box.GetEnd())


def disjoint(a, b, gap=.15):
    return (a[2] + gap <= b[0] or b[2] + gap <= a[0] or
            a[3] + gap <= b[1] or b[3] + gap <= a[1])


def inside(a):
    # Same study envelope as hardware/place_rev_b0_study.py, including corner cuts.
    return (min(a[:2]) >= 101 and max(a[2:]) <= 139 and a[0] + a[1] >= 202.5 and
            a[2] + a[3] <= 277.5 and a[2] - a[1] <= 37.5 and a[3] - a[0] <= 37.5)


def offsets(box, rear, turn):
    left, top, right, bottom = box
    if rear:
        top, bottom = -bottom, -top
    for _ in range(turn):
        left, top, right, bottom = top, -right, bottom, -left
    return left, top, right, bottom


def candidates(box, obstacles):
    for i in range(404, 557):
        x = i / 4
        left, right = x + box[0], x + box[2]
        if left < 101 or right > 139:
            continue
        for j in range(404, 557):
            y = j / 4
            a = left, y + box[1], right, y + box[3]
            if inside(a) and all(disjoint(a, o) for o in obstacles.values()):
                yield x, y, a


def scan():
    board_hash = hashlib.sha256(BOARD.read_bytes()).hexdigest()
    if board_hash != '00dea2fc4904c7316f1662116070df6b7ae6005dc72445751ffd798ec75c2dd8':
        raise ValueError('Review the outline, assignments and occupied regions for this revision')
    board = k.LoadBoard(str(BOARD))
    sides = {'front': {}, 'rear': {}}
    for part in board.GetFootprints():
        ref = part.GetReference()
        if ref in ('H1', 'H2', 'H3', 'H4'):
            x, y = xy(part.GetPosition())
            for side in sides.values():
                side[ref] = (x-3, y-3, x+3, y+3)
        else:
            sides['front' if part.GetLayer() == k.F_Cu else 'rear'][ref] = bounds(part)
    with (ROOT / 'manufacturing/b0-component-inventory-DRAFT.csv').open(newline='') as f:
        rows = {row['reference']: row for row in csv.DictReader(f)}
    boxes = {}
    for ref in ('U1101', 'J1101'):
        file = (ROOT / rows[ref]['footprint_path']).resolve()
        module = k.FootprintLoad(str(file.parent), file.stem)
        if not module or any(ref in side for side in sides.values()):
            raise ValueError('Review existing site ' + ref)
        board.Add(module)
        boxes[ref] = bounds(module)
    if len({offsets(boxes['U1101'], False, t) for t in range(4)}) != 1:
        raise ValueError('Receiver is no longer square')
    report = {'board_sha256': board_hash, 'envelopes_mm': boxes, 'grid_mm': .25,
              'courtyard_gap_mm': .15, 'proves_fit': False}
    for side, occupied in sides.items():
        other = sides['rear' if side == 'front' else 'front']
        modules = list(candidates(boxes['U1101'], occupied))
        sockets = [site for turn in range(4)
                   for site in candidates(offsets(boxes['J1101'], side == 'rear', turn), occupied)]
        best = None
        clear = []
        histogram = {}
        for x, y, a in modules:
            body = x-2.25, y-2.25, x+2.25, y+2.25
            overlap = tuple(sorted(r for r, box in other.items() if not disjoint(body, box, 0)))
            for ref in overlap:
                histogram[ref] = histogram.get(ref, 0) + 1
            if not overlap:
                clear.append([x, y])
            for sx, sy, b in sockets:
                if disjoint(a, b):
                    d2 = (x-sx)**2 + (y-sy)**2
                    if best is None or d2 < best:
                        best = d2
        report[side] = {
            'module_centres': len(modules), 'socket_poses': len(sockets),
            'minimum_same_side_centre_distance_mm': None if best is None else round(best**.5, 4),
            'opposite_envelope_hits_by_ref': dict(sorted(histogram.items())),
            'module_centres_without_opposite_hits': clear,
        }
    return report


if __name__ == '__main__':
    print(json.dumps(scan(), indent=2))
