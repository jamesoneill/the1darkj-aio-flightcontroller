"""Bind the native B0 findings to their source. No authority to release hardware."""
import csv
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from xml.etree import ElementTree

H = Path('manufacturing/handoff')
OUT = Path('review')
BOARD = Path('hardware/rev-b0/the1darkj-whoop-aio.kicad_pcb')
BOM = Path('manufacturing/b0-component-inventory-DRAFT.csv')


def git(*args):
    return subprocess.check_output(['git', *args], text=True).strip()


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def main():
    report = json.loads((H / 'pre-fab-status.json').read_bytes())
    checks = report['checks']
    native = checks['native_kicad']
    if native['version'] != '10.0.8':
        raise ValueError('expected pinned KiCad 10.0.8')
    files = [BOM, OUT / 'board.xml', H / 'pre-fab-status.json',
             Path('firmware/pilot015/pin-resource-allocation.csv'),
             Path('firmware/pilot015/betaflight-resources.h'),
             Path('hardware/rev-b0/the1darkj-whoop-aio.kicad_sch')]
    files.extend(sorted(Path('hardware/rev-b0/sheets').glob('*.kicad_sch')))
    details = {}
    for kind in ('erc', 'drc'):
        run = native[kind]
        source = Path(run['command'][-1]).resolve().relative_to(Path.cwd())
        path = H / 'native-checks' / f'whole-board-{kind}.json'
        if run.get('exit_code') not in (0, 5) or run.get('report_sha256') != digest(path):
            raise ValueError(f'{kind} report missing, stale or failed to execute: {run}')
        files.extend([source, path])
        details[kind] = run['summary']
        print(kind, source, 'exit', run['exit_code'], details[kind], run['stderr'])
        raw = json.loads(path.read_bytes())
        if kind == 'erc':
            for sheet in raw['sheets']:
                for finding in sheet['violations']:
                    if finding['severity'] == 'error':
                        print('ERC', sheet['path'], finding['type'],
                              [i['description'] for i in finding['items']])
    xml = ElementTree.parse(OUT / 'board.xml')
    components = [e.attrib['ref'] for e in xml.findall('./components/comp')]
    with BOM.open(encoding='utf-8-sig', newline='') as stream:
        rows = list(csv.DictReader(stream))
    fitted = [r['reference'] for r in rows if r['fitted_per_board'] == '1']
    missing = sorted(set(fitted) - set(components))
    duplicates = sorted(k for k, n in Counter(components).items() if n > 1)
    summary = {
        'commit': git('rev-parse', 'HEAD'), 'tree': git('rev-parse', 'HEAD^{tree}'),
        'anyleaf': git('-C', 'third_party/anyleaf-elrs', 'rev-parse', 'HEAD'),
        'inputs_and_reports': {str(p): digest(p) for p in files},
        'design_manifest_sha256': checks['design_manifest_sha256'],
        'native': details, 'electrical_board_present': BOARD.is_file(),
        'drc_input': str(source), 'native_net_count': len(xml.findall('./nets/net')),
        'endpoints': len(xml.findall('./nets/net/node')), 'fitted': len(fitted),
        'missing_fitted_refs': missing, 'duplicate_component_refs': duplicates,
        'blockers': report['blockers'], 'physical_test_performed': False,
    }
    (OUT / 'revision.json').write_text(json.dumps(summary, indent=2) + '\n')
    print('NATIVE', {k: v for k, v in summary.items() if k not in
                     ('inputs_and_reports', 'native', 'blockers')})
    if missing or duplicates or len(fitted) != len(set(fitted)):
        raise ValueError('BOM and fresh native netlist disagree')
    if not BOARD.is_file() and report['safe_to_export_fab_files'] is not False:
        raise ValueError('mechanical fallback cannot establish electrical parity')


if __name__ == '__main__':
    main()
