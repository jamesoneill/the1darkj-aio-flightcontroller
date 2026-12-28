"""Issue 16. Load the recovered lands on a temporary, intentionally unrouted test grid."""
import argparse
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

import pcbnew as k

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'integrated'))
from revb0.lands016.assign import sites

CAD = ROOT / 'hardware/rev-b0'
CONTROL = CAD / 'control-routing/DRAFT-control-routing-NOT-FOR-FABRICATION.kicad_pcb'


def require(ok, why):
    if not ok:
        raise ValueError(why)


def fixture(folder, xml):
    tree = ET.parse(xml)
    nodes = defaultdict(dict)
    for net in tree.findall('./nets/net'):
        for n in net.findall('node'):
            pins = nodes[n.get('ref')]
            require(n.get('pin') not in pins, 'Duplicate native pin')
            pins[n.get('pin')] = net.get('name')
    with (ROOT / 'manufacturing/b0-component-inventory-DRAFT.csv').open(newline='') as f:
        inventory = {r['reference']: r for r in csv.DictReader(f)}
    board = k.BOARD()
    nets = {}
    rows = sites()
    count = 0
    for i, (ref, row) in enumerate(rows.items()):
        comp, = tree.findall(f"./components/comp[@ref='{ref}']")
        item = inventory[ref]
        lib, name = row['candidate'].split(':')
        file = ROOT / item['footprint_path']
        require(item['footprint'] == row['candidate'] == comp.findtext('footprint') and
                file.is_file() and file.stem == name and file.parent.stem == lib, ref)
        fp = k.FootprintLoad(str(file.parent), name)
        require(fp is not None, 'Could not load ' + ref)
        board.Add(fp)
        fp.SetReference(ref)
        fp.SetValue(item['value'])
        fp.SetFPID(k.LIB_ID(lib, name))
        fp.SetPosition(k.VECTOR2I_MM(20 + 15 * (i % 7), 20 + 15 * (i // 7)))
        numbered = [pad for pad in fp.Pads() if pad.GetNumber()]
        require({p.GetNumber() for p in numbered} == set(nodes[ref]) and nodes[ref],
                'Native pin set differs at ' + ref)
        count += len(nodes[ref])
        for pad in numbered:
            net = nodes[ref][pad.GetNumber()]
            if net not in nets:
                nets[net] = k.NETINFO_ITEM(board, net)
                board.Add(nets[net])
            pad.SetNet(nets[net])
    edge = k.PCB_SHAPE(board)
    edge.SetLayer(k.Edge_Cuts)
    edge.SetShape(k.SHAPE_T_RECT)
    edge.SetStart(k.VECTOR2I_MM(10, 10))
    edge.SetEnd(k.VECTOR2I_MM(120, 105))
    edge.SetWidth(50000)
    board.Add(edge)
    path = folder / 'isolated-land-check.kicad_pcb'
    k.SaveBoard(str(path), board)
    for ext in ('.kicad_dru', '.kicad_pro'):
        shutil.copyfile(CONTROL.with_suffix(ext), path.with_suffix(ext))
    table = (CAD / 'fp-lib-table').read_text().replace('${KIPRJMOD}', CAD.as_posix())
    (folder / 'fp-lib-table').write_text(table)
    return path, len(rows), count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('xml', type=Path)
    parser.add_argument('report', type=Path)
    args = parser.parse_args()
    report = args.report.resolve()
    require(not report.exists() and ROOT not in report.parents, 'Use a new report outside the source tree')
    with tempfile.TemporaryDirectory() as tmp:
        board, n, pins = fixture(Path(tmp), args.xml)
        result = subprocess.run(['kicad-cli', 'pcb', 'drc', '--severity-all', '--all-track-errors',
                                 '--exit-code-violations', '--format', 'json', '-o', str(report), str(board)])
    data = json.loads(report.read_text())
    findings = data['violations']
    print(f'{n} recovered sites, {pins} distinct schematic pins. Isolated fixture only.')
    print('Ordinary rules', dict(Counter(v['type'] for v in findings)))
    print('Unrouted fixture connections', len(data['unconnected_items']))
    print('HOLD. See the full native report at', report)
    return result.returncode


if __name__ == '__main__':
    raise SystemExit(main())
