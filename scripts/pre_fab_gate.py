#!/usr/bin/env python3
"""Prototype PCB fabrication readiness gate for the1darkj AIO.

Not a substitute for electrical engineering review.  The source delivered in
Rev A8 is a mechanical outline, not an electrically routed board.  This script
rejects that source and will *never* emit misleading Gerbers for it.

For a future completed board, requires native KiCad ERC/DRC and schematic parity,
complete placement and routing, build artifacts, and a reviewed BOM.  A first-
article prototype is distinct from mass-production / airworthiness approval.
"""
from __future__ import annotations
import argparse
import csv
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
import os
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "integrated"))
sys.path.insert(0, str(ROOT / "scripts"))
from sexpr_audit import parse, children
from design_manifest import manifest, manifest_hash
DEFAULT_SCHEMATIC = ROOT / 'hardware/rev-b0/the1darkj-whoop-aio.kicad_sch'
MECHANICAL_BOARD = ROOT / 'mechanical/the1darkj-rev-a8-40mm-frame.kicad_pcb'
FINAL_BOARD = ROOT / 'hardware/rev-b0/the1darkj-whoop-aio.kicad_pcb'
REPORT = ROOT / 'manufacturing/handoff/pre-fab-status.json'
INVENTORY = ROOT / 'manufacturing/b0-component-inventory-DRAFT.csv'
# All 30 consolidated B0 sheets are required and must be linked in the root.
# Historical placeholder names are not evidence of the actual N657/power chain.
EXTRA_SCHEMATICS = (
    'hardware/rev-b0/sheets/01-battery-reservoir.kicad_sch',
    'hardware/rev-b0/sheets/02-regulated-power.kicad_sch',
    'hardware/rev-b0/sheets/02b-elrs-supply.kicad_sch',
    'hardware/rev-b0/sheets/03-flight-imu.kicad_sch',
    'hardware/rev-b0/sheets/04-flow-tof.kicad_sch',
    'hardware/rev-b0/sheets/05-camera-tap.kicad_sch',
    'hardware/rev-b0/sheets/06-vision-memory.kicad_sch',
    'hardware/rev-b0/sheets/07-four-esc.kicad_sch',
    'hardware/rev-b0/sheets/08-current-monitor.kicad_sch',
    'hardware/rev-b0/sheets/09-analogue-video.kicad_sch',
    'hardware/rev-b0/sheets/10-elrs-rf.kicad_sch',
    'hardware/rev-b0/sheets/11-gnss.kicad_sch',
    'hardware/rev-b0/sheets/12-usb-swd.kicad_sch',
    'hardware/rev-b0/sheets/13-ai-n657-bga.kicad_sch',
    'hardware/rev-b0/sheets/14-ai-uart-isolation.kicad_sch',
    'hardware/rev-b0/sheets/15-ai-smps-supply.kicad_sch',
    'hardware/rev-b0/sheets/16-ai-main-supply.kicad_sch',
    'hardware/rev-b0/sheets/17-ai-aon-supply.kicad_sch',
    'hardware/rev-b0/sheets/18-ai-discharge-monitor.kicad_sch',
    'hardware/rev-b0/sheets/19-ai-primary-monitor.kicad_sch',
    'hardware/rev-b0/sheets/20-ai-holdup-input.kicad_sch',
    'hardware/rev-b0/sheets/21-ai-battery-monitor.kicad_sch',
    'hardware/rev-b0/sheets/22-ai-aux33-supply.kicad_sch',
    'hardware/rev-b0/sheets/23-ai-startup-permission.kicad_sch',
    'hardware/rev-b0/sheets/24-ai-aux-discharge-monitor.kicad_sch',
    'hardware/rev-b0/sheets/25-ai-control-reservoir.kicad_sch',
    'hardware/rev-b0/sheets/26-ai-control-validity.kicad_sch',
    'hardware/rev-b0/sheets/27-ai-switched-discharge.kicad_sch',
    'hardware/rev-b0/sheets/28-ai-discharge-veto.kicad_sch',
    'hardware/rev-b0/sheets/29-ai-main-retention.kicad_sch',
)

# These are final target binaries, NOT host tests or firmware source code.
FIRMWARE_ARTIFACTS = (
    'firmware/build/betaflight-the1darkj.hex',
    'firmware/build/elrs-rx.bin',
    'firmware/build/bluejay-efm8bb51.hex',
    'firmware/build/stm32n657-ai.bin',
)


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inventory_rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding='utf-8-sig', newline='') as handle:
        rows = list(csv.DictReader(handle))
    required = {'reference', 'footprint', 'fitted_per_board', 'on_board', 'dnp', 'footprint_check'}
    if not rows or not required.issubset(rows[0]):
        raise ValueError('manufacturing BOM inventory is missing required columns or rows')
    refs = [(r['reference'] or '').strip() for r in rows]
    if not all(refs) or len(set(refs)) != len(rows) or any(
            r['reference'] != ref or r['fitted_per_board'] not in ('0', '1')
            or r['on_board'] not in ('0', '1') or r['dnp'] not in ('0', '1')
            or (r['fitted_per_board'] == '1' and (r['on_board'] != '1' or r['dnp'] == '1'))
            or r['footprint'] is None or not (r['footprint_check'] or '').strip()
            or None in r
            for ref, r in zip(refs, rows)):
        raise ValueError('duplicate, blank or malformed BOM inventory entry')
    return rows


def read_inventory(path: Path) -> list[dict[str, str]]:
    return [r for r in inventory_rows(path) if r['fitted_per_board'] == '1']


def inspect_board(path: Path) -> dict:
    if not path.is_file():
        return {'exists': False, 'footprints': 0, 'signal_footprints': 0,
                'tracks': 0, 'vias': 0, 'zones': 0, 'nets': 0, 'reference_ids': []}
    board = parse(path.read_text(encoding='utf-8'))
    if not board or board[0] != 'kicad_pcb':
        raise ValueError('not a KiCad PCB')
    footprints = children(board, 'footprint')
    refs = [p[2] for f in footprints for p in children(f, 'property')
            if len(p) >= 3 and p[1] == 'Reference']
    if (len(refs) != len(footprints) or len(set(refs)) != len(refs)
            or any(not ref.strip() or ref.strip() != ref for ref in refs)
            or any(sum(len(p) >= 3 and p[1] == 'Reference' for p in children(f, 'property')) != 1
                   for f in footprints)):
        raise ValueError('missing or duplicate PCB references')
    signals = [x for x in refs if not re.fullmatch(r'H\d+', x)]
    return {'exists': True, 'footprints': len(footprints),
            'signal_footprints': len(signals),
            'tracks': len(children(board, 'segment')) + len(children(board, 'arc')),
            'vias': len(children(board, 'via')), 'zones': len(children(board, 'zone')),
            'nets': sum(len(n) > 1 and n[1] != '0' for n in children(board, 'net')),
            'reference_ids': sorted(refs)}


def native_report_summary(path: Path, kind: str, source: Path) -> dict:
    """Validate the native report, not only the CLI process exit status.

    KiCad JSON v1 is required. Unknown/missing sections or omitted error
    severity cannot establish a clean check. All ignored checks block without
    exception. Warnings remain visible for independent engineering review;
    unconnected/parity items and excluded violations always block.
    """
    report = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(report, dict) or kind not in ('erc', 'drc'):
        raise ValueError('invalid native report or check kind')
    if report.get('$schema') != f'https://schemas.kicad.org/{kind}.v1.json':
        raise ValueError('unsupported or missing KiCad JSON schema')
    if report.get('source') != source.name:
        raise ValueError('native report does not identify the checked source')
    if report.get('kicad_version') != '10.0.8':
        raise ValueError('native report requires KiCad 10.0.8')
    severities = report.get('included_severities')
    if (not isinstance(severities, list) or any(not isinstance(value, str) for value in severities)
            or set(severities) != {'error', 'warning', 'exclusion'}):
        raise ValueError('native report must include error, warning and exclusion severities')
    def section(doc, name):
        value = doc.get(name)
        if not isinstance(value, list) or any(not isinstance(item, dict) for item in value):
            raise ValueError(f'native report lacks valid {name} section')
        return value
    ignored = section(report, 'ignored_checks')
    if any(not isinstance(item.get('key'), str) or not item['key'].strip() or
           not isinstance(item.get('description'), str) for item in ignored):
        raise ValueError('native report contains invalid ignored-check metadata')
    if kind == 'erc':
        sheets = section(report, 'sheets')
        if not sheets:
            raise ValueError('ERC report has no sheets')
        violations = [v for sheet in sheets for v in section(sheet, 'violations')]
        unconnected = parity = []
    else:
        violations = section(report, 'violations')
        unconnected = section(report, 'unconnected_items')
        parity = section(report, 'schematic_parity')
    all_items = violations + unconnected + parity
    if any('excluded' in v and not isinstance(v['excluded'], bool) for v in all_items):
        raise ValueError('native report contains non-boolean excluded flag')
    if any(v.get('severity') not in ('error', 'warning') for v in all_items):
        raise ValueError('native report contains unsupported or missing severity')
    counts = {'errors': sum(v['severity'] == 'error' for v in violations),
              'warnings': sum(v['severity'] == 'warning' for v in violations),
              'unconnected_items': len(unconnected), 'schematic_parity_items': len(parity),
              'excluded_items': sum(v.get('excluded') is True for v in all_items),
              'ignored_checks': len(ignored)}
    return {'schema': report['$schema'], 'kicad_version': report['kicad_version'],
            **counts, 'ignored_check_keys': [item['key'] for item in ignored],
            'clean': not any(counts[k] for k in
                                    ('errors', 'unconnected_items', 'schematic_parity_items', 'excluded_items', 'ignored_checks'))}


def _cli_check(cmd: list[str], path: Path) -> dict:
    """Run and validate a fresh native check; stale/non-JSON output cannot pass."""
    result = {'passed': False, 'command': cmd}
    try:
        path.unlink(missing_ok=True)
        process = subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True,
                                 timeout=180)
        result.update({'exit_code': process.returncode, 'stdout': process.stdout[-1200:],
                       'stderr': process.stderr[-1200:],
                       'artifact': str(path.relative_to(ROOT)) if path.exists() else None})
        # Even an exit-zero command must produce a structurally valid, clean
        # report for this exact source; report contents cannot override failure.
        summary = native_report_summary(path, cmd[2], Path(cmd[-1]))
        if cmd[2] == 'drc':
            # KiCad can emit a valid, empty parity array when netlist extraction fails.
            # Inspect both complete streams before truncating the captured diagnostics.
            diagnostics = (process.stdout + '\n' + process.stderr).casefold()
            requested = '--schematic-parity' in cmd
            unavailable = (not requested or bool(process.stderr.strip()) or
                           any(s in diagnostics for s in ('failed', 'cannot', 'could not',
                               'unable to', 'require a fully annotated', 'skipped', 'not run')))
            result['parity_status'] = ('unavailable' if unavailable else
                                       'differences' if summary['schematic_parity_items'] else
                                       'no differences reported')
            if unavailable:
                summary['clean'] = False
        result.update({'summary': summary, 'report_sha256': digest(path),
                       'passed': process.returncode == 0 and summary['clean']})
    except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
        result['error'] = str(exc)
    return result


def audit(root: Path = ROOT, *, run_native: bool = True) -> dict:
    # Root override is for isolated tests; never write to the supplied source.
    out = {'revision': 'B0 pre-fab audit', 'prototype_quantity': 4,
           'date_utc': datetime.now(timezone.utc).isoformat(),
           'safe_to_export_fab_files': False, 'physical_test_performed': False,
           'checks': {}, 'blockers': []}
    blocks = out['blockers']
    final_board = root / FINAL_BOARD.relative_to(ROOT)
    board_path = final_board if final_board.is_file() else root / MECHANICAL_BOARD.relative_to(ROOT)
    if not final_board.is_file():
        blocks.append('Missing authoritative electrical PCB: hardware/rev-b0/the1darkj-whoop-aio.kicad_pcb')
    sch_path = root / DEFAULT_SCHEMATIC.relative_to(ROOT)
    inv_path = root / INVENTORY.relative_to(ROOT)
    missing = [p for p in EXTRA_SCHEMATICS if not (root / p).is_file()]
    if sch_path.is_file():
        sheet_refs = {q[2] for sh in children(parse(sch_path.read_text()), 'sheet') for q in children(sh, 'property') if q[1] == 'Sheetfile'}
        missing += [p+' (not linked in root)' for p in EXTRA_SCHEMATICS if (root / p).is_file() and (root / p).relative_to(sch_path.parent).as_posix() not in sheet_refs]
    out['checks']['required_sheets'] = {'missing': missing, 'root_exists': sch_path.is_file()}
    if missing or not sch_path.is_file():
        blocks.append('Missing essential flight radio and/or AI processor/power schematic sections')
    try:
        inventory = inventory_rows(inv_path)
        items = [r for r in inventory if r['fitted_per_board'] == '1']
    except (ValueError, OSError, csv.Error) as exc:
        inventory, items = [], []
        blocks.append(f'Fitted inventory unavailable: {exc}')
    footprint_empty = sorted(r['reference'] for r in items if not r['footprint'].strip())
    footprint_draft = sorted(r['reference'] for r in items if 'DRAFT' in r['footprint'].upper())
    footprint_unvalidated = sorted(r['reference'] for r in items if
                                   'MISSING_' in r['footprint_check'] or
                                   'DRAFT' in r['footprint_check'] or 'UNAPPROVED' in r['footprint_check'])
    out['checks']['bom_footprints'] = {
        'fitted_count': len(items),
        'missing_count': len(footprint_empty), 'missing_refs': footprint_empty,
        'draft_count': len(footprint_draft), 'draft_refs': footprint_draft,
        'unvalidated_count': len(footprint_unvalidated),
        'unvalidated_refs': footprint_unvalidated,
    }
    if not items:
        blocks.append('No fitted components in BOM')
    if footprint_empty or footprint_draft or footprint_unvalidated:
        blocks.append('Fitted BOM has missing/draft/unvalidated footprints')
    approved_bom = root / 'manufacturing/handoff/approved-bom.csv'
    if not approved_bom.is_file():
        blocks.append('Missing reviewed orderable BOM with manufacturer part numbers and supplier sourcing')
    else:
        try:
            with approved_bom.open(encoding='utf-8-sig', newline='') as handle:
                reviewed = list(csv.DictReader(handle))
            if (not reviewed or len(reviewed) != len(items)
                    or {r.get('reference') for r in reviewed} != {r['reference'] for r in items}
                    or any(not (r.get(k) or '').strip() for r in reviewed
                           for k in ('manufacturer_part_number', 'manufacturer'))):
                blocks.append('Approved BOM not complete or missing manufacturer part numbers')
        except (OSError, ValueError):
            blocks.append('Approved BOM cannot be read')
    try:
        b = inspect_board(board_path)
    except (ValueError, OSError) as exc:
        blocks.append(f"Invalid electrical PCB: {exc}")
        b = inspect_board(root / "__missing_invalid_board__")
    inv_refs = {r['reference'] for r in inventory if r['on_board'] == '1'}
    board_refs = set(b['reference_ids'])
    b['source'] = board_path.relative_to(root).as_posix()
    b['unexpected_reference_ids'] = sorted(board_refs - inv_refs)
    if board_path == final_board and b['unexpected_reference_ids']:
        blocks.append('Electrical PCB contains references missing from inventory')
    not_placed = sorted(inv_refs - board_refs)
    fitted_missing = sorted({r['reference'] for r in items} - board_refs)
    b['missing_fitted_reference_count'] = len(fitted_missing)
    b['missing_fitted_reference_examples'] = fitted_missing[:30]
    b['missing_on_board_reference_count'] = len(not_placed)
    b['missing_on_board_reference_examples'] = not_placed[:30]
    out['checks']['board'] = b
    if not b['exists'] or b['signal_footprints'] < len(items) or not_placed:
        blocks.append('PCB lacks placement matching the fitted BOM')
    if not b['tracks'] or not b['nets']:
        blocks.append('PCB is a mechanical drawing without routed electrical nets')
    # Target firmware hashes are mandatory: a passing host test is not flashed firmware.
    firmware = {}
    if not (root / 'firmware/betaflight/configs/COMM/THE1DARKJ_AIO/config.h').is_file():
        blocks.append('Missing pinned and compiled Betaflight target configuration for actual MCU resources')
    for path in FIRMWARE_ARTIFACTS:
        p = root / path
        firmware[path] = {
            'present': p.is_file() and p.stat().st_size > 0,
            'sha256': digest(p) if p.is_file() and p.stat().st_size > 0 else None,
        }
    out['checks']['firmware'] = firmware
    if not all(x['present'] for x in firmware.values()):
        blocks.append('Native Betaflight, ELRS, ESC and AI firmware build evidence is incomplete')
    build_manifest = root / 'firmware/build/build-manifest.json'
    if not build_manifest.is_file():
        blocks.append('Missing pinned native firmware provenance and artifact-hash manifest')
    else:
        try:
            m = json.loads(build_manifest.read_text(encoding='utf-8'))
            if not isinstance(m, dict) or not isinstance(m.get('artifacts'), dict) or any(
                    m['artifacts'].get(k) != v['sha256'] for k, v in firmware.items()):
                blocks.append('Firmware build-manifest hash mismatch or missing artifacts')
        except (OSError, ValueError):
            blocks.append('Invalid native firmware provenance manifest')
    tool = shutil.which('kicad-cli') if run_native else None
    out['checks']['native_kicad'] = {'available': bool(tool), 'cli_path': tool,
                                    'erc': None, 'drc': None}
    if not tool:
        blocks.append('Native KiCad CLI not available or was not executed')
    elif run_native and sch_path.exists() and board_path.exists():
        # Create fresh checks. These are NOT production sign-off: independent review remains necessary.
        report_dir = root / 'manufacturing/handoff/native-checks'
        report_dir.mkdir(parents=True, exist_ok=True)
        erc_report = report_dir / 'whole-board-erc.json'
        drc_report = report_dir / 'whole-board-drc.json'
        try:
            version = subprocess.run([tool, 'version'], capture_output=True, text=True,
                                     check=True, timeout=10).stdout.strip()
        except (OSError, subprocess.SubprocessError) as exc:
            version = None
            out['checks']['native_kicad']['version_error'] = str(exc)
        out['checks']['native_kicad']['version'] = version
        if version != '10.0.8':
            blocks.append('Native audit requires the pinned KiCad 10.0.8 CLI')
        erc = _cli_check([tool, 'sch', 'erc', '--format', 'json', '--severity-all', '--exit-code-violations',
                          '-o', str(erc_report), str(sch_path)], erc_report)
        drc = _cli_check([tool, 'pcb', 'drc', '--schematic-parity', '--format', 'json', '--severity-all',
                          '--exit-code-violations', '-o', str(drc_report), str(board_path)], drc_report)
        drc['authoritative_board'] = board_path == final_board
        if not drc['authoritative_board'] or board_path.with_suffix('.kicad_sch') != sch_path:
            if 'summary' in drc:
                drc['summary']['clean'] = False
            drc.update(passed=False, parity_status='unavailable')
        out['checks']['native_kicad'].update({'erc': erc, 'drc': drc})
        if not erc['passed'] or not drc['passed']:
            blocks.append('Fresh native KiCad ERC and/or PCB DRC failed')
    if not out['checks']['native_kicad']['erc'] or not out['checks']['native_kicad']['drc']:
        blocks.append('Native ERC/DRC results absent')
    # A sign-off on exact files/part numbers is required in addition to the CAD reports.
    design = manifest(root)
    out['checks']['design_manifest_sha256'] = manifest_hash(design)
    qa = root / 'manufacturing/handoff/independent_pre_fab_review.json'
    if qa.is_file():
        try:
            details = json.loads(qa.read_text(encoding='utf-8'))
            if (isinstance(details, dict) and details.get('approved_for_prototype_fabrication') is True
                    and isinstance(details.get('reviewer'), str) and details['reviewer'].strip()
                    and details.get('design_manifest_sha256') == manifest_hash(design)):
                out['checks']['independent_review'] = 'reviewed complete design manifest SHA-256'
            else:
                out['checks']['independent_review'] = 'approval is missing or hashes differ'
                blocks.append('No independent review approval for complete design manifest')
        except (ValueError, OSError):
            blocks.append('Invalid independent review document')
    else:
        out['checks']['independent_review'] = 'not present'
        blocks.append('No independent review approval for complete design manifest')
    out['safe_to_export_fab_files'] = len(blocks) == 0
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report', default=str(REPORT))
    parser.add_argument('--export', action='store_true', help='export prototype gerbers only after all gates pass')
    args = parser.parse_args()
    result = audit()
    report = Path(args.report)
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(f"Prototype fabrication: {'CANDIDATE' if result['safe_to_export_fab_files'] else 'BLOCKED'}")
    print(f"Fitted BOM references: {result['checks']['bom_footprints']['fitted_count']}")
    board = result['checks']['board']
    print(f"Board placed/connected: {board['signal_footprints']} signal footprints, {board['tracks']} tracks, {board['nets']} nets")
    for b in result['blockers']:
        print('BLOCK:', b)
    print('Report:', report)
    if not args.export:
        return 0  # Reporting succeeds even when fabrication must remain blocked.
    if not result['safe_to_export_fab_files']:
        print('REFUSED: no Gerbers, drills or placement files exported.', file=sys.stderr)
        return 2
    # This block deliberately remains a conservative hand-off. Physical QA and
    # final prototype signoff must be separate from software approval.
    tool = shutil.which('kicad-cli')
    pcb = FINAL_BOARD
    output = ROOT / 'manufacturing/handoff/prototype-gerbers'
    if output.exists() and any(output.iterdir()):
        print('REFUSED: fabrication directory already contains files; prevent stale-file mixing.', file=sys.stderr)
        return 2
    with tempfile.TemporaryDirectory(prefix='the1darkj-pcb-') as tmp:
        stage = Path(tmp)
        jobs = (
            [tool, 'pcb', 'export', 'gerbers', '-l',
             'F.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,B.Cu,F.Mask,B.Mask,F.SilkS,B.SilkS,F.Paste,B.Paste,Edge.Cuts',
             '-o', str(stage), str(pcb)],
            [tool, 'pcb', 'export', 'drill', '-o', str(stage), str(pcb)],
            [tool, 'pcb', 'export', 'pos', '--format', 'csv', '--side', 'both',
             '--exclude-dnp', '-o', str(stage / 'placement.csv'), str(pcb)],
        )
        for cmd in jobs:
            subprocess.run(cmd, cwd=ROOT, check=True, timeout=180)
        files = [p for p in stage.iterdir() if p.is_file() and p.stat().st_size > 0]
        if len(files) < 10 or not any(p.suffix == '.drl' for p in files):
            print('REFUSED: fabrication output incomplete; discarded staging files.', file=sys.stderr)
            return 2
        output.mkdir(parents=True, exist_ok=True)
        for p in files:
            shutil.move(str(p), str(output / p.name))
        manifest = {'status': 'PROTOTYPE CANDIDATE - NOT PRODUCTION APPROVED',
                    'design_manifest_sha256': result['checks']['design_manifest_sha256'],
                    'schematic_sha256': digest(DEFAULT_SCHEMATIC),
                    'pcb_sha256': digest(FINAL_BOARD),
                    'generated_files': {f.name: digest(f) for f in output.iterdir() if f.is_file()}}
        (output / 'manifest-sha256.json').write_text(json.dumps(manifest, indent=2) + '\n')
    print(f'Candidate first-article files exported to {output}; still subject to physical QA.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
