#!/usr/bin/env python3
"""Host-level regression tests for release metadata checks; not hardware tests."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / 'scripts/release_gate.py'


class ReleaseGateTest(unittest.TestCase):
    def test_integration_baseline_passes(self):
        p = subprocess.run([sys.executable, str(SCRIPT), '--phase', 'integration'],
                           cwd=ROOT, text=True, capture_output=True)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)

    def test_production_missing_evidence_stays_blocked(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            for name in ('scripts', 'validation', 'manufacturing'):
                (root / name).mkdir()
            (root / 'scripts/release_gate.py').write_bytes(SCRIPT.read_bytes())
            (root / 'validation/a8-optimization-verification.json').write_text(json.dumps({'fabrication_release': False}))
            p = subprocess.run([sys.executable, str(root/'scripts/release_gate.py'), '--phase', 'production'], cwd=root, text=True, capture_output=True)
            self.assertEqual(p.returncode, 2, p.stdout + p.stderr)
            self.assertIn('BLOCK: production-evidence.json: missing/invalid JSON:', p.stdout)
            self.assertNotIn('Traceback', p.stderr)

    def test_malicious_or_placeholder_production_manifests_are_rejected(self):
        # Build a separate fixture repo to avoid touching actual manufacturing status.
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for dirname in ('scripts', 'validation', 'manufacturing/evidence'):
                (root / dirname).mkdir(parents=True)
            (root / 'scripts/release_gate.py').write_bytes(SCRIPT.read_bytes())
            (root / 'validation/a8-optimization-verification.json').write_text(
                json.dumps({'fabrication_release': False}))
            (root / 'manufacturing/purchasing-hold.json').write_text(
                json.dumps({'approved_for_orders': False}))
            path = root / 'manufacturing/production-evidence.json'

            def check(manifest, env=None):
                path.write_text(json.dumps(manifest))
                e = {**os.environ, **(env or {})}
                return subprocess.run([sys.executable, str(root / 'scripts/release_gate.py'),
                                       '--phase', 'production'], cwd=root, env=e,
                                      capture_output=True, text=True)

            legacy = {'full_board_erc_pass': True, 'owner_approved': True,
                      'evidence_links': {'full_board_erc_pass': 'https://example.com/unverified'}}
            self.assertEqual(check(legacy).returncode, 2)

            # Fully specified but unverified files and arbitrary strings cannot pass.
            entries = {}
            from importlib.util import module_from_spec, spec_from_file_location
            spec = spec_from_file_location('gate_fixture', root / 'scripts/release_gate.py')
            module = module_from_spec(spec)
            spec.loader.exec_module(module)
            for index, name in enumerate(module.REQUIRED_EVIDENCE):
                artifact = f'manufacturing/evidence/{index}.txt'
                entries[name] = {'passed': True, 'artifact': artifact,
                                 'sha256': '0' * 64, 'reviewer': 'independent QA',
                                 'tested_at_utc': '2026-12-05T18:00:00Z'}
            manifest = {'schema_version': 1, 'prototype_serial': 'P1-001',
                        'gates': entries,
                        'owner_approval': {'approved': True,
                                           'pull_request_url': 'https://github.com/owner/repo/pull/1',
                                           'commit_sha': 'a' * 40}}
            env = {'GITHUB_SHA': 'a' * 40, 'GITHUB_REPOSITORY': 'owner/repo'}
            self.assertEqual(check(manifest, env).returncode, 2)

            # A fabricated in-repo text file with correct hash still cannot cover
            # multiple distinct physical gates or replace the owner review chain.
            artifact = root / 'manufacturing/evidence/synthetic.txt'
            artifact.write_text('not flight evidence')
            for e in entries.values():
                e['artifact'] = 'manufacturing/evidence/synthetic.txt'
                e['sha256'] = hashlib.sha256(artifact.read_bytes()).hexdigest()
            p = check(manifest, env)
            self.assertEqual(p.returncode, 2)
            self.assertIn('duplicate evidence', p.stdout)
            entries['full_board_erc_pass']['artifact'] = '../../etc/passwd'
            p = check(manifest, env)
            self.assertEqual(p.returncode, 2)
            self.assertIn('unsafe artifact path', p.stdout)


if __name__ == '__main__':
    unittest.main()
