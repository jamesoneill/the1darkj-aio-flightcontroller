#!/usr/bin/env python3
"""Fail-closed integration gate and production-evidence metadata check.

Passing this script NEVER certifies electrical or flight safety. Owner-only GitHub
branch rules and an independent physical review remain mandatory.
"""
import argparse
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import subprocess
import tempfile
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
REQUIRED_EVIDENCE = (
    'full_board_erc_pass', 'full_board_drc_pass',
    'firmware_betaflight_pass', 'firmware_elrs_pass',
    'firmware_esc_pass', 'firmware_ai_pass',
    'rf_reception_test_pass', 'power_thermal_test_pass',
    'motor_bench_test_pass', 'first_article_flight_pass',
    'bom_verified',
)
SHA256_RE = re.compile(r'^[0-9a-f]{64}$')
COMMIT_RE = re.compile(r'^[0-9a-f]{40}$')


def load_json(path):
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError) as exc:
        raise ValueError(f'{path.name}: missing/invalid JSON: {exc}') from exc
    if not isinstance(data, dict):
        raise ValueError(f'{path.name}: expected JSON object')
    return data


def evidence_path(value):
    """Resolve real files only under manufacturing/evidence (no traversal/symlink escapes)."""
    if not isinstance(value, str) or not value:
        raise ValueError('missing artifact path')
    candidate = Path(value)
    if candidate.is_absolute() or '..' in candidate.parts or '\\' in value:
        raise ValueError('unsafe artifact path')
    if candidate.parts[:2] != ('manufacturing', 'evidence') or len(candidate.parts) < 3:
        raise ValueError('artifact must be beneath manufacturing/evidence/')
    root = (ROOT / 'manufacturing' / 'evidence').resolve()
    target = (ROOT / candidate).resolve()
    if not target.is_relative_to(root) or not target.is_file():
        raise ValueError('artifact missing or escapes evidence directory')
    return target


def timestamp_ok(value):
    if not isinstance(value, str):
        return False
    try:
        parsed = datetime.fromisoformat(value.replace('Z', '+00:00'))
    except ValueError:
        return False
    return parsed.tzinfo is not None and parsed.utcoffset() is not None


def check_production_manifest(doc):
    failures = []
    if doc.get('schema_version') != 1:
        failures.append('unsupported evidence schema (expected 1)')
    if doc.get('prototype_serial') != 'P1-001':
        failures.append('first-article evidence must identify P1-001')
    gates = doc.get('gates')
    if not isinstance(gates, dict):
        gates = {}
        failures.append('missing gates mapping')
    used_paths = set()
    for gate in REQUIRED_EVIDENCE:
        entry = gates.get(gate)
        if not isinstance(entry, dict) or entry.get('passed') is not True:
            failures.append(f'{gate}: missing, failed, or unstructured gate')
            continue
        if not isinstance(entry.get('reviewer'), str) or len(entry['reviewer'].strip()) < 2:
            failures.append(f'{gate}: missing independent reviewer')
        if not timestamp_ok(entry.get('tested_at_utc')):
            failures.append(f'{gate}: timestamp missing or lacks timezone')
        digest = entry.get('sha256')
        if not isinstance(digest, str) or not SHA256_RE.fullmatch(digest):
            failures.append(f'{gate}: missing SHA-256 digest')
            continue
        try:
            path = evidence_path(entry.get('artifact'))
            if str(path) in used_paths:
                failures.append(f'{gate}: duplicate evidence file')
            used_paths.add(str(path))
            if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
                failures.append(f'{gate}: artifact hash mismatch')
        except (ValueError, OSError) as exc:
            failures.append(f'{gate}: {exc}')
    # Approval must live OUTSIDE the commit being approved, avoiding a circular hash.
    # The trusted fingerprint/keyring must be provisioned independently of the PR.
    approval_path = os.environ.get('AIO_OWNER_APPROVAL_FILE')
    sig_path = os.environ.get('AIO_OWNER_APPROVAL_SIGNATURE')
    fingerprint = os.environ.get('AIO_OWNER_FINGERPRINT', '').upper()
    keyring = os.environ.get('AIO_OWNER_KEYRING')
    if not all((approval_path, sig_path, keyring)) or not re.fullmatch(r'[0-9A-F]{40,64}', fingerprint):
        failures.append('missing detached signed owner approval or independently provisioned trust root')
    else:
        try:
            # Verify and parse the same bytes; avoid swapping the file after verification.
            approval_bytes = Path(approval_path).read_bytes()
            with tempfile.TemporaryDirectory() as td:
                data = Path(td) / 'approval.json'
                data.write_bytes(approval_bytes)
                result = subprocess.run(['gpgv', '--keyring', str(Path(keyring).resolve()),
                                         '--status-fd', '1', str(Path(sig_path).resolve()), str(data)],
                                        capture_output=True, text=True, timeout=30)
            valid = [line.split() for line in result.stdout.splitlines()
                     if line.startswith('[GNUPG:] VALIDSIG ')]
            if result.returncode or not any(v[2] == fingerprint or v[-1] == fingerprint for v in valid):
                raise ValueError('owner signature does not match provisioned fingerprint')
            owner = json.loads(approval_bytes)
            if not isinstance(owner, dict) or owner.get('approved') is not True:
                raise ValueError('owner has not approved release')
            commit = owner.get('commit_sha')
            repo = os.environ.get('GITHUB_REPOSITORY', '')
            head = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=ROOT, check=True,
                                  capture_output=True, text=True, timeout=10).stdout.strip()
            if not isinstance(commit, str) or not COMMIT_RE.fullmatch(commit) or commit != head or commit != os.environ.get('GITHUB_SHA'):
                raise ValueError('approval does not match checked-out CI commit')
            parsed = urlparse(owner.get('pull_request_url', ''))
            if not repo or parsed.scheme != 'https' or parsed.hostname != 'github.com' or not re.fullmatch(r'/[^/]+/[^/]+/pull/\d+', parsed.path) or '/'.join(parsed.path.split('/')[1:3]) != repo:
                raise ValueError('approval PR does not match repository')
            if owner.get('evidence_manifest_sha256') != hashlib.sha256((ROOT / 'manufacturing/production-evidence.json').read_bytes()).hexdigest():
                raise ValueError('approval does not match evidence manifest')
        except (ValueError, OSError, subprocess.SubprocessError, TypeError) as exc:
            failures.append(f'detached owner approval invalid: {exc}')
    return failures


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--phase', choices=('integration', 'production'), required=True)
    args = parser.parse_args()
    try:
        baseline = load_json(ROOT / 'validation/a8-optimization-verification.json')
        if baseline.get('fabrication_release') is not False:
            raise ValueError('baseline must explicitly hold fabrication')
        if args.phase == 'integration':
            checks = (
                ('agent policy', (ROOT / 'AGENTS.md').exists()),
                ('agent scopes', all((ROOT / 'agents' / n).exists() for n in (
                    '01-power-ai.md', '02-rf-gnss-elrs.md', '03-flight-and-sensing.md',
                    '04-esc-and-pcb.md', '05-validation.md', '06-pr-integrator.md'))),
                ('source not production-released', baseline['fabrication_release'] is False),
                ('4-unit purchasing hold', load_json(ROOT / 'manufacturing/purchasing-hold.json').get('approved_for_orders') is False),
            )
            for label, ok in checks:
                print(('PASS' if ok else 'BLOCK') + ': ' + label)
            return 0 if all(ok for _, ok in checks) else 2
        manifest = load_json(ROOT / 'manufacturing/production-evidence.json')
        failures = check_production_manifest(manifest)
        if failures:
            for failure in failures:
                print('BLOCK: ' + failure)
            return 2
        print('PASS: evidence files, hashes and approval metadata are internally consistent.')
        print('IMPORTANT: independent physical validation and owner-only GitHub branch protection remain mandatory.')
        return 0
    except (ValueError, OSError) as exc:
        print('BLOCK: ' + str(exc))
        return 2


if __name__ == '__main__':
    sys.exit(main())
