"""Compare the HDI and control layouts in a disposable copy of the same schematic project."""
import argparse
from collections import Counter
import json
import re
from pathlib import Path
import shutil
import subprocess
import tempfile

from route_controls import BOARD, CAD, PARENT, ROOT, paths, placement
from sexpr_audit import children, one, parse
from u1701_cluster import POSES, apply
from gyro_cluster import CAPS
from rear import canonical_rear


def markers(entries):
    return Counter((e['type'], e['severity'], e['description'],
                    tuple(sorted((i['description'], i['pos']['x'], i['pos']['y'])
                                 for i in e['items']))) for e in entries)


def main(out):
    out = out.resolve()
    if out == ROOT or ROOT in out.parents:
        raise ValueError('Store raw reports outside the source checkout')
    out.mkdir(parents=True, exist_ok=False)
    with tempfile.TemporaryDirectory() as temp:
        stage = Path(temp)
        work = stage / CAD.relative_to(ROOT)
        shutil.copytree(CAD, work, ignore=shutil.ignore_patterns('DRAFT-*', '*.lck', '*.kicad_prl'))
        for name in ('integrated', 'rev-a5-source', 'esc', 'monitor'):
            shutil.copytree(ROOT / name, stage / name)
        title = 'the1darkj-whoop-aio'
        if (work / (title + '.kicad_pcb')).exists():
            raise ValueError('A canonical electrical board now exists and requires review')
        # Open the child with its own project directory and actual library table.
        # The governing schematic retains the same title, sheet names and UUIDs.
        child = stage / BOARD.parent.relative_to(ROOT)
        shutil.copyfile(work / (title + '.kicad_sch'), child / (title + '.kicad_sch'))
        shutil.copytree(work / 'sheets', child / 'sheets')
        parent = PARENT.read_text(encoding='utf-8')
        old_placement = apply(parent)
        reports = []
        runs = [('parent', work, parent, PARENT), ('original-libraries', work, old_placement, PARENT),
                ('placed', child, canonical_rear(placement(parent)), BOARD),
                ('controls', child, BOARD.read_text(encoding='utf-8'), BOARD)]
        for name, project_dir, pcb, src in runs:
            top = project_dir / (title + '.kicad_pcb')
            top.write_bytes(pcb.encode('utf-8'))
            project = json.loads(src.with_suffix('.kicad_pro').read_text(encoding='utf-8'))
            project['meta']['filename'] = top.with_suffix('.kicad_pro').name
            top.with_suffix('.kicad_pro').write_text(json.dumps(project), encoding='utf-8')
            shutil.copyfile(src.with_suffix('.kicad_dru'), top.with_suffix('.kicad_dru'))
            report = out / f'{name}.json'
            result = subprocess.run(['kicad-cli', 'pcb', 'drc', '--all-track-errors',
                                     '--severity-all', '--schematic-parity', '--exit-code-violations',
                                     '--format', 'json', '-o', str(report), str(top)], check=False)
            if result.returncode != 5:
                raise ValueError(f'{name}: expected outstanding board findings, exit {result.returncode}')
            reports.append(json.loads(report.read_text(encoding='utf-8')))
    before, original, placed, after = reports
    # DRC caps some silkscreen categories, so improving local marks can
    # expose existing marks elsewhere. Check all reported local marks and
    # require a third run to isolate what changed when copper was added.
    refs = re.compile(r'\b(?:' + '|'.join(row[0] for row in POSES) + r')\b')
    def local_marks(report):
        return markers([v for v in report['violations'] if any(
            refs.search(i['description']) for i in v['items'])])
    # The two 0402 body strokes moved to F.Fab for the supplier's 0.15 mm
    # pad-to-silk limit. The original library is unchanged. Preserve and
    # report KiCad's one artwork-difference warning on the reviewed part.
    moved_strokes = ('lib_footprint_mismatch', 'warning',
                     "Footprint 'R_0402_1005Metric' does not match copy in library 'Resistor_SMD'",
                     (('Footprint R1701', 112.75, 128.6),))
    added = local_marks(original) - local_marks(before)
    if added != Counter({moved_strokes: 1}):
        raise ValueError(f'Unexpected local footprint or silk findings: {added}')
    def mismatched_refs(report):
        return Counter(item['description'] for v in report['violations'] if v['type'] == 'lib_footprint_mismatch'
                       for item in v['items'])
    original_refs = mismatched_refs(original)
    child_refs = mismatched_refs(placed)
    # The former X-flipped instances are now expressed in KiCad's native
    # back-side convention. Some environments lack the global NPTH library.
    resolved = Counter('Footprint ' + next(p[2] for p in children(fp, 'property') if p[1] == 'Reference')
                       for fp in children(parse(parent), 'footprint') if one(fp, 'layer')[1] == 'B.Cu')
    mounts = Counter('Footprint H' + str(i) for i in range(1, 5))
    if (mismatched_refs(before) not in (resolved, resolved + mounts) or
            original_refs != mismatched_refs(before) + Counter({'Footprint R1701': 1}) or
            child_refs or placed['violations']):
        raise ValueError(f'Unexpected footprint library diagnostics: added {child_refs - original_refs}, '
                         f'removed {original_refs - child_refs}')
    print(f'Library mismatches: parent {sum(mismatched_refs(before).values())}, '
          f'original libraries {sum(original_refs.values())}, child {sum(child_refs.values())}. '
          'Back-side modules, R1701 and H1–H4 match the child libraries.')
    if local_marks(placed) - local_marks(before):
        raise ValueError('New diagnostic in the AON cluster with the process-specific libraries')
    prior = markers(before['schematic_parity'])
    current = markers(placed['schematic_parity'])
    missing = Counter(('missing_footprint', 'warning', f'Missing footprint {ref} ({value})', ())
                      for ref, value in [('C201', '100nF'), ('C202', '2.2uF X7R'), ('C203', '10nF X7R')])
    # KiCad 10.0.8 truncates this category at 199. Verify the newly
    # exposed omissions as well as all other marker identities.
    exposed = Counter(('missing_footprint', 'warning', f'Missing footprint {ref} ({value})', ())
                      for ref, value in [('R7123', '100k PMOS gate pullup'), ('R7124', '100k NMOS gate pulldown'),
                                         ('R7125', '33k BEMF series')])
    # 12 bare phase pads and two test lands belong in the design
    # inventory like their symbols. None is a pick-and-place part.
    test_pads = {f'TP{motor}{phase}0' for motor in range(1, 5) for phase in range(3)} | {'TP1501', 'TP1601'}
    bom = [v for v in before['schematic_parity'] if v['type'] == 'footprint_symbol_mismatch'
           and v['description'] == "Footprint attributes don't match symbol: 'Exclude from bill of materials' settings differ"]
    if Counter(i['description'] for v in bom for i in v['items']) != Counter('Footprint ' + r for r in test_pads):
        raise ValueError('Unexpected pad inventory differences')
    if prior - current != missing + markers(bom) or current - prior != exposed:
        raise ValueError(f'Unexpected change in parity: {prior-current} / {current-prior}')
    if any(v['severity'] == 'error' for r in reports for v in r['violations']):
        raise ValueError('Copper or other design-rule error on reviewed board')
    for section in ('violations', 'schematic_parity'):
        old, new = markers(placed[section]), markers(after[section])
        if old != new:
            raise ValueError(f'{section}: added {list((new - old).items())[:4]}, '
                             f'removed {list((old - new).items())[:4]}')
    if not before['ignored_checks'] == original['ignored_checks'] == placed['ignored_checks'] == after['ignored_checks']:
        raise ValueError('Ignored board checks changed')
    nets = {r['net'] for r in paths()}
    def other_opens(report):
        counts = Counter()
        for entry in report['unconnected_items']:
            item_nets = {re.search(r'\[(.+)\]', i['description']).group(1) for i in entry['items']}
            if len(item_nets) != 1:
                raise ValueError(f'Ambiguous open connection: {entry}')
            net = item_nets.pop()
            if net not in nets:
                counts[net] += 1
        return counts
    if other_opens(before) != other_opens(after):
        raise ValueError('Open counts outside the planned control nets changed')
    start, legacy_count, mid, end = [len(r['unconnected_items']) for r in reports]
    if start != legacy_count or mid != start + 2 * len(CAPS):
        raise ValueError('Placement unexpectedly changed the open count')
    if mid - end != len(paths()):
        raise ValueError(f'Unexpected open count change {start} to {end}')
    print(f'KiCad {after["kicad_version"]}: {start} -> {end} opens. Other per-net open counts, '
          f'{len(after["violations"])} rule findings and {len(after["schematic_parity"])} '
          'parity findings match the placement-only control.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    main(parser.parse_args().output)
