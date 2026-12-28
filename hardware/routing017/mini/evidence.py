"""Summarize native checks for this held study and fail if its evidence changes."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import xml.etree.ElementTree as ET

from model import k, check, HERE, read_map
from schematic import passive_choices
from build import NAME, check_geometry
from validate import validate


def collect(folder, baseline):
    path = folder/(NAME+'.kicad_pcb')
    data = validate(path, baseline)
    board = k.LoadBoard(str(path))
    data['faces'], data['min_box_gap_mm'] = check_geometry(board)
    check(data['faces'] == {'F.Cu':268, 'B.Cu':255}, 'Review side assignments')
    check(data['unconnected'] == 1175, 'Review actual connectivity')
    check({f.GetReference() for f in board.GetFootprints() if f.IsBoardOnly()} ==
          {'H1','H2','H3','H4'}, 'Unexpected board-only part')
    drc = json.loads((folder/'drc.json').read_text())
    erc = json.loads((folder/'erc.json').read_text())
    check(drc['source'] == path.name and erc['source'] == path.with_suffix('.kicad_sch').name,
          'Wrong native report names')
    check(not drc['schematic_parity'], 'Review symbol/footprint parity')
    violations = drc['violations']
    check(len(violations) == 4 and all(
        v['type'] == 'clearance' and v['severity'] == 'error'
        and '0.1750' in v['description'] and '0.2000' in v['description']
        and len(v['items']) == 2 and all('U1004' in t['description'] for t in v['items'])
        for v in violations), 'Review native DRC')
    data['drc'] = dict(parity=len(drc['schematic_parity']), U1004_clearance=len(violations),
                       listed_opens=len(drc['unconnected_items']))
    data['erc'] = Counter(v['severity'] for sheet in erc['sheets'] for v in sheet['violations'])
    check(data['erc'] == {'error':10, 'warning':11}, 'Review native ERC')
    xml = ET.parse(folder/'trial.xml')
    data['nets'] = len(xml.findall('nets/net'))
    check(data['nets'] == 462, 'Review nets')
    changes = read_map()[1]
    choices = list(passive_choices(changes))
    with (HERE/'applied.csv').open(encoding='utf-8', newline='') as stream:
        check(list(csv.reader(stream))[1:] == [list(row) for row in choices], 'Refresh applied.csv')
    data['passives'] = Counter(row[2] for row in choices)
    data['status'] = 'HOLD / geometry study only'
    return data


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('folder', type=Path)
    cli.add_argument('baseline_xml', type=Path)
    args = cli.parse_args()
    print(json.dumps(collect(args.folder, args.baseline_xml), indent=2, sort_keys=True))
