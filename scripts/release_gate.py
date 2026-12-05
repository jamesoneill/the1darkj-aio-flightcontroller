#!/usr/bin/env python3
"""Fail closed: software integration != production signoff.

'--phase integration' checks source and safety policies only. '
'--phase production' deliberately requires validated, owner-approved evidence.
"""
import argparse, json, pathlib, sys
ROOT=pathlib.Path(__file__).resolve().parent.parent
p=argparse.ArgumentParser()
p.add_argument('--phase',choices=('integration','production'),required=True)
a=p.parse_args()
base=ROOT/'validation/a8-optimization-verification.json'
if not base.exists():
    print('BLOCK: missing Rev A8 source verification'); sys.exit(2)
data=json.loads(base.read_text())
if data.get('fabrication_release') is True:
    print('BLOCK: baseline must not claim fabrication release'); sys.exit(2)
# Distinguish software CI from hardware certification.
if a.phase=='integration':
    checks=[('AGENTS policy', (ROOT/'AGENTS.md').exists()),('agent scopes', all((ROOT/'agents'/n).exists() for n in ('01-power-ai.md','02-rf-gnss-elrs.md','03-flight-and-sensing.md','04-esc-and-pcb.md','05-validation.md','06-pr-integrator.md'))),('rev A8 source status',data.get('fabrication_release') is False),('4 unit hold', (ROOT/'manufacturing/purchasing-hold.json').exists())]
    for label,ok in checks: print(('PASS' if ok else 'BLOCK')+': '+label)
    sys.exit(0 if all(ok for _,ok in checks) else 2)
# Production release must fail until verified, non-placeholder documentation is approved.
evidence=ROOT/'manufacturing/production-evidence.json'
if not evidence.exists():
    print('BLOCK: no manufacturing/production-evidence.json'); sys.exit(2)
e=json.loads(evidence.read_text())
required=['full_board_erc_pass','full_board_drc_pass','firmware_betaflight_pass','firmware_elrs_pass','firmware_esc_pass','firmware_ai_pass','rf_reception_test_pass','power_thermal_test_pass','motor_bench_test_pass','first_article_flight_pass','bom_verified','owner_approved']
missing=[k for k in required if e.get(k) is not True]
# Require linked evidence rather than bare boolean claims.
if not isinstance(e.get('evidence_links'),dict) or not all(e['evidence_links'].get(k) for k in required):
    missing.append('documented_evidence_links')
if missing:
    print('BLOCK: production evidence missing/failed: '+', '.join(missing));sys.exit(2)
print('Evidence metadata supplied; independent review of original measurements and signatures still required.')
