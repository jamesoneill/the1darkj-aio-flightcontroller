"""Bind review to all tracked design inputs, plus generated target artifacts.
Conservative scope: whole design/source tree, excluding evidence and generated reports.
"""
import hashlib
import json
from pathlib import Path

DESIGN_DIRS = ('hardware', 'integrated', 'pcb', 'mechanical', 'rev-a5-source', 'monitor', 'esc', 'rf', 'firmware', 'optimization', 'third_party')

def manifest(root: Path):
    paths = set()
    for dirname in DESIGN_DIRS:
        base = root / dirname
        if base.exists():
            for p in base.rglob('*'):
                if p.is_file() and not any(x in ('.git', '__pycache__') for x in p.relative_to(root).parts) and p.suffix != '.pyc':
                    paths.add(p)
    for name in ('manufacturing/a7-component-inventory.csv', 'manufacturing/b0-component-inventory-DRAFT.csv', 'manufacturing/handoff/approved-bom.csv', '.gitmodules'):
        p = root / name
        if p.is_file(): paths.add(p)
    files = {}
    for p in sorted(paths):
        if not p.resolve().is_relative_to(root.resolve()) or p.is_symlink():
            raise ValueError(f'unsafe design input: {p}')
        files[p.relative_to(root).as_posix()] = hashlib.sha256(p.read_bytes()).hexdigest()
    return {'schema_version': 1, 'files': files}

def manifest_hash(doc):
    return hashlib.sha256(json.dumps(doc, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
