"""Build the cumulative control-routing study from the current HDI board."""
import argparse
import csv
import json
from pathlib import Path
import sys
import uuid

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'integrated'))
from sexpr_audit import children, parse
from u1701_cluster import apply
from gyro_cluster import place
from assembly_legend import finish
from rear import canonical_rear
from legend import board_artwork, library_files

CAD = ROOT / 'hardware/rev-b0'
PARENT = CAD / 'DRAFT-hdi-escape-NOT-FOR-FABRICATION.kicad_pcb'
BOARD = CAD / 'control-routing' / 'DRAFT-control-routing-NOT-FOR-FABRICATION.kicad_pcb'
PLAN = Path(__file__).with_name('control-paths.csv')
REGULATOR = PLAN.with_name('u1701-paths.csv')


def paths():
    rows = []
    for file in (PLAN, REGULATOR, PLAN.with_name('gyro-paths.csv'), PLAN.with_name('buck-paths.csv')):
        with file.open(newline='', encoding='utf-8') as f:
            rows.extend(csv.DictReader(f))
    return rows


def placement(source):
    return finish(place(board_artwork(apply(source))))


def build():
    source = PARENT.read_text(encoding='utf-8').rstrip()
    source = canonical_rear(placement(source))
    nets = {n[2]: int(n[1]) for n in children(parse(source), 'net')}
    segments = []
    emitted = set()
    for row in paths():
        layer = row['layer']
        width = float(row['width_mm'])
        if width not in (0.20, 0.30, 0.35):
            raise ValueError(f"Unsupported trace width at {row['from_pad']}")
        if layer not in ('F.Cu', 'B.Cu'):
            raise ValueError('Local control connections must stay on the pad face')
        points = [tuple(map(float, xy.split())) for xy in row['path_mm'].split(' / ')]
        for index, ((x, y), (a, b)) in enumerate(zip(points, points[1:])):
            dx, dy = abs(a-x), abs(b-y)
            if (dx == dy == 0) or (dx and dy and abs(dx-dy) > 1e-6):
                raise ValueError(f"Invalid control segment on {row['net']}")
            # Two pad-to-pad paths may use a common physical branch at a tee.
            edge = (row['net'], layer, width, *sorted(((x, y), (a, b))))
            if edge in emitted:
                continue
            emitted.add(edge)
            key = f"the1darkj/routing017/{row['from_pad']}/{row['to_pad']}/{index}"
            segments.append(f'(segment (start {x:.10g} {y:.10g}) (end {a:.10g} {b:.10g}) (width {width:g}) '
                            f'(layer "{layer}") (net {nets[row["net"]]}) '
                            f'(uuid {uuid.uuid5(uuid.NAMESPACE_URL,key)}))')
    project = json.loads(PARENT.with_suffix('.kicad_pro').read_text(encoding='utf-8'))
    project['meta']['filename'] = BOARD.with_suffix('.kicad_pro').name
    source = source.replace('40mm HDI escape study', '40mm local control routing study')
    source = source.replace('HDI ESCAPE ONLY', 'LOCAL CONTROL ROUTING')
    source = source.replace('HDI STUDY - NOT FOR FAB', 'CONTROL ROUTING - NOT FOR FAB')
    board = source.removesuffix(')') + '\n' + '\n'.join(segments) + '\n)\n'
    return {
        **library_files(CAD, BOARD.parent),
        BOARD: board,
        BOARD.with_suffix('.kicad_pro'): json.dumps(project, indent=2) + '\n',
        BOARD.with_suffix('.kicad_dru'): PARENT.with_suffix('.kicad_dru').read_text(encoding='utf-8'),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    for path, data in build().items():
        if args.check:
            if path.read_text(encoding='utf-8') != data:
                raise ValueError(f'Stale routing output: {path.name}')
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data.encode('utf-8'))


if __name__ == '__main__':
    main()
