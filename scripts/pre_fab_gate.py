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
EXTRA_SCHEMATICS = (
    'hardware/rev-b0/sheets/10-elrs-rf.kicad_sch',
    'hardware/rev-b0/sheets/13-ai-power-sequencer.kicad_sch',
    'hardware/rev-b0/sheets/14-ai-host-interface.kicad_sch',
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


def read_inventory(path: Path) -> list[dict[str, str]]:
    with path.open(encoding='utf-8-sig', newline='') as handle:
        rows = list(csv.DictReader(handle))
    required = {'reference', 'footprint', 'fitted_per_board', 'footprint_check'}
    if not rows or not required.issubset(rows[0]):
        raise ValueError('manufacturing BOM inventory is missing required columns or rows')
    return [r for r in rows if r['fitted_per_board'].strip() == '1']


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
    if len(refs) != len(footprints) or len(set(refs)) != len(refs):
        raise ValueError('missing or duplicate PCB references')
    signals = [x for x in refs if not re.fullmatch(r'H\d+', x)]
    return {'exists': True, 'footprints': len(footprints),
            'signal_footprints': len(signals),
            'tracks': len(children(board, 'segment')) + len(children(board, 'arc')),
            'vias': len(children(board, 'via')), 'zones': len(children(board, 'zone')),
            'nets': sum(len(n) > 1 and n[1] != '0' for n in children(board, 'net')),
            'reference_ids': sorted(refs)}


def _cli_check(cmd: list[str], path: Path) -> dict:
    """Run a fresh native command; old JSON alone never counts as a pass."""
    try:
        path.unlink(missing_ok=True)
        result = subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True,
                                timeout=180)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {'passed': False, 'error': str(exc), 'command': cmd}
    return {'passed': result.returncode == 0 and path.exists() and path.stat().st_size > 10,
            'exit_code': result.returncode, 'stdout': result.stdout[-1200:],
            'stderr': result.stderr[-1200:], 'command': cmd,
            'artifact': str(path.relative_to(ROOT)) if path.exists() else None}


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
        items = read_inventory(inv_path)
    except (ValueError, OSError) as exc:
        items = []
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
            if (not reviewed or {r.get('reference') for r in reviewed} != {r['reference'] for r in items}
                    or any(not r.get('manufacturer_part_number') or not r.get('manufacturer') for r in reviewed)):
                blocks.append('Approved BOM not complete or missing manufacturer part numbers')
        except (OSError, ValueError):
            blocks.append('Approved BOM cannot be read')
    try:
        b = inspect_board(board_path)
    except (ValueError, OSError) as exc:
        blocks.append(f"Invalid electrical PCB: {exc}")
        b = inspect_board(root / "__missing_invalid_board__")
    inv_refs = {r['reference'] for r in items}
    if inv_path.is_file():
        with inv_path.open(encoding='utf-8-sig', newline='') as handle:
            inv_refs.update(r['reference'] for r in csv.DictReader(handle) if r.get('on_board') == '1')
    board_refs = set(b['reference_ids'])
    not_placed = sorted(inv_refs - board_refs)
    b['missing_fitted_reference_count'] = len(not_placed)
    b['missing_fitted_reference_examples'] = not_placed[:30]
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
            if not isinstance(m.get('artifacts'), dict) or any(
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
        out['checks']['native_kicad']['version'] = subprocess.run(
            [tool, 'version'], capture_output=True, text=True, timeout=10).stdout.strip()
        erc = _cli_check([tool, 'sch', 'erc', '--format', 'json', '--exit-code-violations',
                          '-o', str(erc_report), str(sch_path)], erc_report)
        drc = _cli_check([tool, 'pcb', 'drc', '--schematic-parity', '--format', 'json',
                          '--exit-code-violations', '-o', str(drc_report), str(board_path)], drc_report)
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
            if (details.get('approved_for_prototype_fabrication') is True
                    and details.get('reviewer') and details.get('design_manifest_sha256') == manifest_hash(design)):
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
