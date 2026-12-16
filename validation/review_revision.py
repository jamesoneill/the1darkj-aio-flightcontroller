"""Bind the native B0 findings to their source. No authority to release hardware."""
import csv
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from xml.etree import ElementTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from pre_fab_gate import (DEFAULT_SCHEMATIC, MECHANICAL_BOARD, native_report_summary,
                          manifest, manifest_hash)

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
    if manifest_hash(manifest(Path.cwd())) != checks['design_manifest_sha256']:
        raise ValueError('design changed after native audit')
    board = BOARD if BOARD.is_file() else MECHANICAL_BOARD.relative_to(Path.cwd())
    schematic = DEFAULT_SCHEMATIC.relative_to(Path.cwd())
    details = {}
    warnings = {}
    for kind in ('erc', 'drc'):
        run = native[kind]
        source = Path(run['command'][-1]).resolve().relative_to(Path.cwd())
        path = H / 'native-checks' / f'whole-board-{kind}.json'
        if run.get('exit_code') not in (0, 5) or run.get('report_sha256') != digest(path):
            raise ValueError(f'{kind} report missing, stale or failed to execute: {run}')
        if source != (schematic if kind == 'erc' else board):
            raise ValueError(f'unexpected input {source}')
        if kind == 'drc' and run.get('authoritative_board') != BOARD.is_file():
            raise ValueError('wrong board authority')
        files.extend([source, path])
        details[kind] = native_report_summary(path, kind, source)
        if kind == 'drc':
            details[kind]['parity_status'] = run['parity_status']
            if run['parity_status'] == 'unavailable':
                details[kind]['clean'] = False
        if any(details[kind][k] != v for k, v in run['summary'].items()):
            raise ValueError(f'{kind} report totals changed')
        print(kind, source, 'exit', run['exit_code'], details[kind], run['stderr'])
        raw = json.loads(path.read_bytes())
        records = (raw['sheets'] if kind == 'erc' else
                   [{'path': str(source), 'violations': raw['violations']}])
        counts = Counter((s['path'], issue['type']) for s in records
                         for issue in s['violations'] if issue['severity'] == 'warning')
        warnings[kind] = [{'path': key[0], 'type': key[1], 'count': count,
                           'disposition': 'open, independent review required'}
                          for key, count in sorted(counts.items())]
        totals = Counter()
        for (_, warning), count in counts.items():
            totals[warning] += count
        print('WARNING TYPES', kind, dict(totals))
        print('IGNORED', kind, details[kind]['ignored_check_keys'])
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
    on_board = {r['reference']: r for r in rows if r['on_board'] == '1'}
    native_parts = {part.attrib['ref']: part for part in xml.findall('./components/comp')}
    unknown = sorted(set(components) - {r['reference'] for r in rows})
    absent = sorted(set(on_board) - set(components))
    changes = []
    for ref, row in on_board.items():
        if ref not in native_parts:
            continue
        part = native_parts[ref]
        dnp = str(len(part.findall("property[@name='dnp']")))
        if row['dnp'] != dnp:
            changes.append([ref, 'dnp', row['dnp'], dnp])
        for key in ('value', 'footprint'):
            actual = part.findtext(key, default='')
            if row[key] != actual:
                changes.append([ref, key, row[key], actual])
    print('BOM DELTAS', len(changes), changes[:5], 'unknown', unknown, 'absent', absent)
    endpoints = sorted((net.attrib['name'], node.attrib['ref'], node.attrib['pin'])
                       for net in xml.findall('./nets/net') for node in net.findall('node'))
    if not endpoints or len({e[1:] for e in endpoints}) != len(endpoints):
        raise ValueError('empty netlist or multiply assigned native endpoint')
    summary = {
        'endpoint_sha256': sha256(json.dumps(endpoints, separators=(',', ':')).encode()).hexdigest(),
        'commit': git('rev-parse', 'HEAD'), 'tree': git('rev-parse', 'HEAD^{tree}'),
        'anyleaf': git('-C', 'third_party/anyleaf-elrs', 'rev-parse', 'HEAD'),
        'inputs_and_reports': {str(p): digest(p) for p in files},
        'design_manifest_sha256': checks['design_manifest_sha256'],
        'native': details, 'electrical_board_present': BOARD.is_file(),
        'drc_input': str(board), 'warnings': warnings,
        'on_board': len(on_board), 'unknown_native': unknown,
        'missing_on_board': absent, 'bom_deltas': changes, 'native_net_count': len(xml.findall('./nets/net')),
        'endpoints': len(xml.findall('./nets/net/node')), 'fitted': len(fitted),
        'missing_fitted_refs': missing, 'duplicate_component_refs': duplicates,
        'blockers': report['blockers'], 'physical_test_performed': False,
    }
    (OUT / 'revision.json').write_text(json.dumps(summary, indent=2) + '\n')
    print('NATIVE', {k: v for k, v in summary.items() if k not in
                     ('inputs_and_reports', 'native', 'blockers', 'warnings', 'bom_deltas')})
    if (not fitted or missing or duplicates or len(fitted) != len(set(fitted))
            or unknown or absent or changes or not set(fitted) <= set(on_board)):
        raise ValueError('BOM and fresh native netlist disagree')
    if (not BOARD.is_file() or native['drc']['parity_status'] != 'no differences reported') and (
            native['drc']['passed'] or report['safe_to_export_fab_files']):
        raise ValueError('mechanical fallback cannot establish electrical parity')


if __name__ == '__main__':
    main()
