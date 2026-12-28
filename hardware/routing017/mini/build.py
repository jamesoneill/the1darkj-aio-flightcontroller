"""Create an isolated B0.3 KiCad review project in a new scratch directory."""
import argparse
import json
from collections import Counter
from schematic import prepare
from pathlib import Path
import shutil
import subprocess
import sys

from model import (k, BASE, HERE, ROOT, ANCHORS, MOUNTS, GAP,
                   setup, read_xml, size, native_box, move, check)

NAME = 'Nuron-Mini-DRAFT-NOT-FOR-FABRICATION'


def place(trial, fixed, plan):
    seen = set()
    for line in plan.read_text().splitlines():
        r, *cells = line.split()
        face, turn, x, y, w, h = map(int, cells)
        check(face in (0, 1) and r in trial and r not in seen, 'Missing or repeated site ' + r)
        seen.add(r)
        fp = trial[r]
        if r not in fixed | ANCHORS | {'Y101', 'C601', 'L1501'}:
            move(fp, x, y, face, turn)
        actual = native_box(fp)
        check((w,h) == size(fp) and fp.GetLayer() == (k.B_Cu if face else k.F_Cu)
              and abs(actual[0]-x*1000) < 1001 and abs(actual[1]-y*1000) < 1001, 'Pose ' + r)
    check(seen == trial.keys(), 'Plan is incomplete')


def check_geometry(board):
    # Compare the final serialized layout, including all fixed zones, in nanometres.
    seen = {k.F_Cu: [], k.B_Cu: []}
    minimum = 10000000
    for fp in board.GetFootprints():
        r = fp.GetReference()
        sides = [fp.GetLayer()]
        if r in MOUNTS:
            x, y = fp.GetPosition()
            l, t, u, v = x-3000000, y-3000000, x+3000000, y+3000000
            sides = list(seen)
        else:
            l, t, u, v = native_box(fp)
        check(min(l,t) >= 101000000 and max(u,v) <= 139000000 and
              l+t >= 202500000 and u+v <= 277500000 and
              u-t <= 37500000 and v-l <= 37500000, 'Edge ' + r)
        for side in sides:
            for other, a, b, c, d in seen[side]:
                space = max(a-u, b-v, l-c, t-d)
                check(space >= GAP*1000, f'Gap {r} {other} {space}')
                minimum = min(minimum, space)
            seen[side].append((r,l,t,u,v))
    return {board.GetLayerName(s):len(parts)-4 for s, parts in seen.items()}, minimum/1e6


def build(xml, plan, out):
    board, trial, fixed, items, changes, fets = setup()
    pins = read_xml(xml, items, fets)
    place(trial, fixed, plan)
    nets = {n.GetNetname():n for n in board.GetNetsByNetcode().values()}
    for ref, fp in trial.items():
        pads = [p for p in fp.Pads() if p.GetNumber()]
        check({p.GetNumber() for p in pads} == pins[ref].keys(), 'Pin set ' + ref)
        for p in pads:
            name = pins[ref][p.GetNumber()]
            if name not in nets:
                nets[name] = k.NETINFO_ITEM(board, name)
                board.Add(nets[name])
            if ref in fixed:
                check(p.GetNetname() == name, 'Changed existing track net ' + ref)
            p.SetNet(nets[name])
        if fp.Reference().GetLayer() in (k.F_SilkS, k.B_SilkS):
            fp.Reference().SetLayer(k.B_Fab if fp.IsFlipped() else k.F_Fab)
    from artwork import finish
    finish(board)
    title = board.GetTitleBlock()
    title.SetTitle('Nuron B0.3 miniaturisation trial - NOT FOR FABRICATION')
    title.SetComment(0, 'Conditional package mapping. Electrical and RF review pending.')
    check_geometry(board)
    out.mkdir(parents=True, exist_ok=False)
    path = out / (NAME + '.kicad_pcb')
    shutil.copyfile(BASE.with_suffix('.kicad_dru'), path.with_suffix('.kicad_dru'))
    project = BASE.with_suffix('.kicad_pro').read_text().replace(BASE.stem, NAME)
    path.with_suffix('.kicad_pro').write_text(project)
    prepare(path.with_suffix('.kicad_sch'), board, trial, changes, items, pins)
    k.SaveBoard(str(path), board)
    # KiCad may serialize the source project's root sheet when saving an
    # existing board under a new name. Restore the exact parent rules.
    path.with_suffix('.kicad_pro').write_text(project)
    erc = subprocess.run(['kicad-cli','sch','erc','--severity-all','--exit-code-violations','--format','json',
                          '-o',str(out/'erc.json'),str(path.with_suffix('.kicad_sch'))])
    check(erc.returncode in (0, 5), 'ERC execution failed')
    fresh = k.LoadBoard(str(path))
    counts, minimum = check_geometry(fresh)
    print('Plan readback', counts, 'minimum box gap', minimum, 'mm')
    check(len(fresh.GetTracks())==259 and len(fresh.GetFootprints())==527,'Readback count')
    result = subprocess.run(['kicad-cli','pcb','drc','--schematic-parity','--all-track-errors','--severity-all',
                             '--exit-code-violations','--format','json','-o',str(out/'drc.json'),str(path)])
    report = json.loads((out/'drc.json').read_text())
    print('Rule findings',Counter((v['severity'],v['type']) for v in report['violations']))
    print('HOLD. All outputs are draft review evidence only.')
    return result.returncode


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('xml', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--plan', type=Path, default=HERE/'plan.txt')
    args = parser.parse_args()
    check(ROOT not in args.output.resolve().parents, 'Use a new directory outside the repository')
    sys.exit(build(args.xml, args.plan, args.output))
