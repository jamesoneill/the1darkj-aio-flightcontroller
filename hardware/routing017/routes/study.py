"""Build and audit the #17 six-layer routing study. No production outputs."""
import argparse
from collections import Counter
import json
from pathlib import Path
import shutil
import subprocess
import sys

import pcbnew as k

HERE = Path(__file__).resolve().parent
import audit
import escape
import front_end
import gnss067
from audit import require

sys.path.insert(0, str(HERE.parent / 'mini'))
import build
import validate

SIGNALS = {
    'GYRO_CS_N', 'GYRO_INT1', 'SPI1_MISO', 'SPI1_MOSI', 'SPI1_SCK',
    'FC_ELRS_TX', 'FC_ELRS_RX', 'FC_GPS_TX', 'FC_GPS_RX',
    'ELRS_MISO', 'ELRS_MOSI', 'ELRS_SCK', 'VIDEO_SW',
    *(f'DSHOT{i}' for i in range(1, 5)), *(f'E{i}_RX' for i in range(1, 5)),
    *gnss067.ROUTES,
}


def ground(board, layer):
    """Keep copper clear of the mounting reservations and sensor opening."""
    zone = k.ZONE(board)
    zone.SetLayer(layer)
    zone.SetNet(board.FindNet('GND'))
    zone.SetLocalClearance(205000)
    zone.SetMinThickness(200000)
    zone.SetPadConnection(k.ZONE_CONNECTION_FULL)
    zone.SetIslandRemovalMode(k.ISLAND_REMOVAL_MODE_ALWAYS)
    shape = zone.Outline()
    shape.NewOutline()
    for x, y in [(102.55, 100.7), (137.45, 100.7), (139.3, 102.55), (139.3, 137.45),
                 (137.45, 139.3), (102.55, 139.3), (100.7, 137.45), (100.7, 102.55)]:
        shape.Append(k.FromMM(x), k.FromMM(y))

    def cut(x, y, a, b):
        hole = shape.NewHole()
        for i, j in [(-a, -b), (-a, b), (a, b), (a, -b)]:
            shape.Append(k.FromMM(x+i), k.FromMM(y+j), 0, hole)

    for x in (107.25, 132.75):
        for y in (107.25, 132.75):
            cut(x, y, 3.15, 3.15)
    cut(120.85, 112.30, 1.6, 1.35)
    board.Add(zone)


def point(x, y):
    return k.VECTOR2I(*(100000000 + round(float(v)*1000) for v in (x, y)))


def route(board):
    layers = list(board.GetEnabledLayers().CuStack())
    require(layers == [k.F_Cu, k.In1_Cu, k.In2_Cu, k.In3_Cu, k.In4_Cu, k.B_Cu], 'Stack')
    for number, record in enumerate((HERE / 'copper.txt').read_text().splitlines(), 1):
        kind, net, *values, tag = record.split()
        context = f'Check copper row {number} ({net}, {tag})'
        if kind == 'T':
            z, x, y, x2, y2, width = values
            start, end = point(x, y), point(x2, y2)
            dx, dy = map(abs, end - start)
            require((dx or dy) and (dx == dy or dx == 0 or dy == 0), context)
            require(int(width) in (200, 250, 300, 450) and 0 <= int(z) < len(layers), context)
            item = k.PCB_TRACK(board)
            item.SetStart(start)
            item.SetEnd(end)
            item.SetWidth(int(width)*1000)
            item.SetLayer(layers[int(z)])
        else:
            first, last, x, y, width, drill = values
            spec = tuple(map(int, (first, last, width, drill)))
            require(kind == 'V' and spec in {(0, 1, 300, 100), (4, 5, 300, 100),
                                              (0, 5, 500, 300)}, context)
            item = k.PCB_VIA(board)
            item.SetViaType(k.VIATYPE_THROUGH if spec[3] == 300 else k.VIATYPE_MICROVIA)
            item.SetLayerPair(layers[spec[0]], layers[spec[1]])
            item.SetPosition(point(x, y))
            item.SetWidth(spec[2]*1000)
            item.SetDrill(spec[3]*1000)
        target = board.FindNet(net)
        require(target and target.GetNetname() == net, context)
        item.SetNet(target)
        board.Add(item)
    for layer in (k.In1_Cu, k.In2_Cu, k.In4_Cu):
        ground(board, layer)
    board.BuildConnectivity()
    require(k.ZONE_FILLER(board).Fill(board.Zones()), 'Initial fill failed')
    board.BuildConnectivity()


def check_reports(folder):
    drc = json.loads((folder / 'drc.json').read_text())
    erc = json.loads((folder / 'erc.json').read_text())
    require(not drc['schematic_parity'], 'Schematic parity changed')
    hits = drc['violations']
    require(len(hits) == 4 and all(
        v['type'] == 'clearance' and v['severity'] == 'error'
        and '0.1750' in v['description'] and '0.2000' in v['description']
        and len(v['items']) == 2 and all('U1004' in i['description'] for i in v['items'])
        for v in hits), 'Review changed board rule findings')
    counts = Counter(v['severity'] for s in erc['sheets'] for v in s['violations'])
    require(counts == {'error': 10, 'warning': 11}, 'Review changed ERC findings')
    print('ERC', counts, 'DRC U1004 gaps', len(hits), 'parity', len(drc['schematic_parity']),
          'listed opens', len(drc['unconnected_items']))


def review(q):
    require(not any((q['gyro_conflicts'], q['missing_bypasses'], q['gyro_buck_overlap_mm2'],
                     q['via_mask']['conflicts'], q['after']['copper_groups_without_lands'])),
            'Check projection, via clearance and orphan copper')
    require(len(q['ground_planes']) == 3 and q['via_mask']['vias_checked'] == q['added']['via'],
            'Incomplete plane or mask checks')
    for net in SIGNALS:
        require(q['by_net'][net][2] == 0, 'Open on ' + net)
    outside = {p for group in q['ground_outside_largest'] for p in group['pads']}
    require(not outside.intersection({'J601.1', 'R1103.2', 'R1104.2', 'U1006.25'})
            and not any(s.startswith('U102.') for s in outside), 'Check ground returns')
    print('Native opens', q['before']['native_opens'], '->', q['after']['native_opens'],
          'open nets', q['after']['open_nets'], 'added', q['added'])


def save_json(file, value):
    file.write_text(json.dumps(value, sort_keys=True, indent=2) + '\n')


def run(xml, out):
    require(not out.is_relative_to(build.ROOT), 'Choose a scratch directory outside the repository')
    out.mkdir(exist_ok=False, parents=True)
    placed, routed = out / 'placement', out / 'routed'
    name = build.NAME + '.kicad_pcb'
    require(build.build(xml, HERE / 'plan.txt', placed) == 5, 'Review placement result')
    original = validate.validate(placed / name, xml)
    save_json(out / 'placement.json', original)
    require(original['unconnected'] == 1175, 'Changed placement connectivity')
    check_reports(placed)
    shutil.copytree(placed, routed, ignore=shutil.ignore_patterns('*.kicad_prl', 'drc.json'))
    path = routed / name
    project = path.with_suffix('.kicad_pro')
    settings = project.read_bytes()
    board = k.LoadBoard(str(path))
    gnss067.apply(board)
    front_end.apply(board)
    route(board)
    k.SaveBoard(str(path), board)
    project.write_bytes(settings)
    fresh = k.LoadBoard(str(path))
    gnss067.verify(fresh)
    front_end.verify(fresh)
    build.check_geometry(fresh)
    result = subprocess.run(['kicad-cli', 'pcb', 'drc', '--refill-zones', '--all-track-errors',
                             '--schematic-parity', '--severity-all', '--exit-code-violations',
                             '--format', 'json', '-o', str(routed / 'drc.json'), str(path)])
    require(result.returncode == 5, 'Review routing DRC status')
    check_reports(routed)
    q = audit.audit(k.LoadBoard(str(placed / name)), fresh)
    save_json(out / 'audit.json', q)
    review(q)
    save_json(out / 'escape.json', escape.report(path))
    print('HOLD. Review evidence only. Do not build or energise.')
    return result.returncode


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('xml', type=Path)
    parser.add_argument('out', type=Path)
    args = parser.parse_args()
    sys.exit(run(args.xml.resolve(strict=True), args.out.resolve()))
