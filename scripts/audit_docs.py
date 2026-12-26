"""Standalone documentation compliance, completeness & privacy/path hygiene auditor.

Runnable with Blender's bundled Python (zero bpy dependency):
  python -I -B scripts/audit_docs.py
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

sys.path.insert(0, str(ROOT / 'scripts'))
from binary_audit import audit_files

REQUIRED_DOCS = {
    'README.md': [
        '4.5.18 LTS',
        'gt_duplex_lab_space.blend',
        '01_Architecture_Shell',
        '02_Doors_Windows_Stairs',
        '03_MEP_Infrastructure',
        '04_Lab_Equipment_Furniture',
        'verify_gt_space.py',
        'LICENSE_AND_PROVENANCE.md',
    ],
    'GT_SPEC_AND_TASKS.md': [
        'T01', 'T02', 'T03', 'T04',
        '12.000 m', '9.000 m', '6.000 m',
        'LIMIT_ROTATION',
        'SOLIDIFY', 'ARRAY', 'BEVEL',
        'AI model training',
        'LICENSE_AND_PROVENANCE.md',
    ],
    'LICENSE_AND_PROVENANCE.md': [
        '100%',
        '4.5.18 LTS',
        'Third-Party Asset Bill of Materials',
        'AI Model Training',
        'Internal Evaluation',
        'Adaptation',
        'Zero Production Data',
        'Zero Credentials',
        'Zero Personal Information',
    ],
    'UNIQUENESS_MANIFEST.md': [
        'GT-03/05',
        'GT-01',
        'GT-04',
        'GT-05',
        'six_view_audit.png',
        'gt_duplex_lab_space.blend',
    ],
}


def main() -> int:
    failures: list[str] = []
    checked_files: list[str] = []

    # 1. Verify required docs exist and contain mandatory semantic fields
    for rel, required_phrases in REQUIRED_DOCS.items():
        path = ROOT / rel
        if not path.exists():
            failures.append(f'MISSING_DOC: {rel}')
            continue
        text = path.read_text(encoding='utf-8')
        checked_files.append(rel)
        if len(text.strip()) < 400:
            failures.append(f'TOO_SHORT: {rel} ({len(text)} chars)')
        for phrase in required_phrases:
            if phrase.lower() not in text.lower():
                failures.append(f'MISSING_FIELD: {rel} missing "{phrase}"')

    # 2. Scan all deliverable markdown & Python files for leaked local paths, secrets, or PII
    leak_pattern = '|'.join([
        r'[A-Za-z]:\\' + 'Users' + r'\\',
        '/' + 'Users' + '/',
        r'BEGIN\s+PRIVATE\s+' + 'KEY',
        'sk-' + r'[A-Za-z0-9]{20,}',
        'ghp_' + r'[A-Za-z0-9]{20,}',
        r'AIza[0-9A-Za-z\-_]{35}',
        r'[a-zA-Z0-9_.+-]+@(?!example\.com)[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+',
    ])
    leak_re = re.compile(leak_pattern)

    scan_paths = [ROOT / r for r in REQUIRED_DOCS if (ROOT / r).exists()]
    scan_paths += sorted((ROOT / 'scripts').glob('*.py'))
    for sp in scan_paths:
        rel = str(sp.relative_to(ROOT)).replace('\\', '/')
        text = sp.read_text(encoding='utf-8', errors='ignore')
        for lineno, line in enumerate(text.splitlines(), 1):
            if leak_re.search(line):
                failures.append(f'HYGIENE_LEAK: {rel}:{lineno}')

    # 3. Verify no internal/forbidden references leaked into public docs
    forbidden_doc_tokens = ('HANDOFF.md', 'AGENTS.md', 'Zero' + 'Secretariat', 'ClawHunt' + 'Agent')
    for rel in REQUIRED_DOCS:
        p = ROOT / rel
        if not p.exists():
            continue
        text = p.read_text(encoding='utf-8')
        for tok in forbidden_doc_tokens:
            if tok in text:
                failures.append(f'INTERNAL_REF_LEAK: {rel} mentions "{tok}"')

    parser = argparse.ArgumentParser()
    parser.add_argument('--binary', type=Path, action='append', default=[])
    extra = [(ROOT / f).resolve() for f in parser.parse_args().binary]
    if any(not p.is_relative_to(ROOT) for p in extra):
        parser.error('binary must be inside project')
    binaries = audit_files(ROOT, extra)
    if not (ROOT / 'gt_duplex_lab_space.blend').is_file():
        failures.append('MISSING_BLEND')
    failures.extend('BINARY: ' + r['file'] for r in binaries if r['issues'])
    report = {
        'binary_files': binaries,
        'checked_docs': checked_files,
        'scanned_files': len(scan_paths),
        'failures': failures,
        'status': 'PASS' if not failures else 'FAIL',
    }
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if not failures else 1


if __name__ == '__main__':
    sys.exit(main())
