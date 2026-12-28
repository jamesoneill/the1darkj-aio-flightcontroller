"""Read-only B0 footprint area bounds. Use KiCad 10.0.8. Does not pack or write a board."""
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path
from math import sqrt

import pcbnew as k

ROOT = Path(__file__).resolve().parents[3]
BOARD = ROOT / 'hardware/rev-b0/control-routing/DRAFT-control-routing-NOT-FOR-FABRICATION.kicad_pcb'
INVENTORY = ROOT / 'manufacturing/b0-component-inventory-DRAFT.csv'
MOUNTS = {'H1': (107.25, 107.25), 'H2': (107.25, 132.75),
          'H3': (132.75, 107.25), 'H4': (132.75, 132.75)}
GAP = .15
SIDE = 38
HOLE = 6
CUT = .5


def require(value, why):
    if not value:
        raise ValueError(why)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def measure(poly, ref):
    # Check the native area against integer shoelace summation. BBox includes padding.
    require(poly.OutlineCount() == 1 and not poly.HasHoles(), 'Inspect contour topology ' + ref)
    points = [(p.x, p.y) for p in (poly.CVertex(i) for i in range(poly.VertexCount()))]
    twice = sum(x*v - y*u for (x, y), (u, v) in zip(points, points[1:] + points[:1]))
    require(twice and abs(abs(twice) - 2*abs(poly.Area())) < 10, 'Area mismatch ' + ref)
    xs, ys = zip(*points)
    w = (max(xs) - min(xs)) / 1e6
    h = (max(ys) - min(ys)) / 1e6
    return abs(twice) / 2e12, (w + GAP) * (h + GAP)


def scan():
    require(k.GetBuildVersion().startswith('10.0.8'), 'Recheck native contour semantics')
    board_hash = digest(BOARD)
    require(board_hash == '00dea2fc4904c7316f1662116070df6b7ae6005dc72445751ffd798ec75c2dd8',
            'Review edge cuts, reservations and placement revision')
    board = k.LoadBoard(str(BOARD))
    placed = {}
    for fp in board.GetFootprints():
        ref = fp.GetReference()
        require(ref not in placed, 'Duplicate board reference ' + ref)
        placed[ref] = fp
    for ref, pos in MOUNTS.items():
        fp = placed.pop(ref)
        require(tuple(fp.GetPosition()) == tuple(round(x * 1e6) for x in pos), 'Moved mount ' + ref)
    counts, areas, spaced, sheets = Counter(), Counter(), Counter(), Counter()
    minimum, patterns, n_patterns = Counter(), Counter(), Counter()
    missing, empty, seen = [], [], set()
    with INVENTORY.open(newline='') as f:
        rows = [r for r in csv.DictReader(f) if r['on_board'] == '1']
    for row in rows:
        ref, fitted = row['reference'], row['fitted_per_board']
        require(ref not in seen and fitted in ('0', '1'), 'Duplicate or invalid entry ' + ref)
        seen.add(ref)
        if ref in placed:
            fp = placed[ref]
            source = 'placed'
        else:
            source = 'pending'
            file = (ROOT / row['footprint_path']).resolve()
            if not file.is_file():
                missing.append(ref)
                continue
            require(ROOT in file.parents and file.stem == row['footprint'].split(':')[-1], ref)
            fp = k.FootprintLoad(str(file.parent), file.stem)
            require(fp is not None, 'Cannot read ' + ref)
            board.Add(fp)  # In memory only. No layout or file output.
        poly = fp.GetCourtyard(fp.GetLayer())
        if not poly.OutlineCount():
            empty.append(ref)
            continue
        area, box = measure(poly, ref)
        groups = ['all_contours']
        if fitted == '1':
            groups += ['fitted', 'fitted_' + source]
            if fp.GetAttributes() & k.FP_EXCLUDE_FROM_POS_FILES:
                groups.append('fitted_excluded_from_positions')
            else:
                groups.append('components')
                if not ref.startswith(('J', 'TP')):
                    groups.append('components_except_J_TP')
            sheets[row['sheet']] += area
            patterns[row['footprint']] += area
            n_patterns[row['footprint']] += 1
        else:
            groups += ['unfitted']
        for group in groups:
            counts[group] += 1
            areas[group] += area
            spaced[group] += box
            # Any enclosing W x H box has WH >= A and W + H >= 2 sqrt(A).
            minimum[group] += (sqrt(area) + GAP)**2
    require(placed.keys() <= seen and len(placed) == 165 and len(seen) == 535, 'Review population')
    require(sorted(missing) == ['FB1301', 'FB1302', 'J1201', 'J1202', 'J902', 'L1301', 'Y301']
            and sorted(empty) == ['J501', 'J601'] and counts['fitted'] == 496, 'Review coverage')
    require(counts['components'] == 454 and counts['components_except_J_TP'] == 451,
            'Review assembly exclusions')
    # Ignore all routing, manufacturing allowances, antenna and optical restrictions.
    capacity = 2 * (SIDE**2 - 4*CUT**2/2 - 4*HOLE**2)
    # Rectangles expanded by half the gap on each edge may extend into the outer margin.
    # Give those boxes the full expanded square, ignore corner cuts, retain only the mounts.
    upper = 2 * ((SIDE + GAP)**2 - 4*HOLE**2)
    # When the same gap also applies to the mount boxes, expand those by half per edge.
    study_upper = 2 * ((SIDE + GAP)**2 - 4*(HOLE + GAP)**2)
    return {
        'board_sha256': board_hash, 'inventory_sha256': digest(INVENTORY),
        'missing_files': sorted(missing), 'no_courtyard': sorted(empty),
        'two_face_study_mm2': capacity, 'rectangle_gap_mm': GAP,
        'expanded_box_capacity_upper_mm2': round(study_upper, 6),
        'upper_without_mount_gap_mm2': round(upper, 6),
        'groups': {key: {'count': counts[key], 'polygon_mm2': round(areas[key], 6),
                         'expanded_box_mm2': round(spaced[key], 6),
                         'rotation_independent_lower_mm2': round(minimum[key], 6)} for key in sorted(counts)},
        'fitted_area_by_sheet_mm2': {key: round(value, 6) for key, value in sheets.most_common()},
        'largest_fitted_patterns_by_total': [
            {'pattern': key, 'count': n_patterns[key], 'polygon_mm2': round(value, 6)}
            for key, value in patterns.most_common(12)],
        'fitted_polygon_excess_mm2': round(areas['fitted'] - capacity, 6),
        'components_min_excess_mm2': round(minimum['components'] - study_upper, 6),
        'min_excess_omitting_J_TP_and_mount_gap_mm2':
            round(minimum['components_except_J_TP'] - upper, 6),
        'proves_fit': False,
    }


if __name__ == '__main__':
    print(json.dumps(scan(), indent=2))
