#!/usr/bin/env python3
"""Run in disposable RF-006 + power-007 combination, after composing review root."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from sexpr_audit import parse,children
ROOT=Path(__file__).resolve().parent.parent/'the1darkj-whoop-aio-b0-rf-power-review.kicad_sch'
root=parse(ROOT.read_text())
sheets=[next(p[2] for p in children(s,'property') if p[1]=='Sheetfile') for s in children(root,'sheet')]
assert len(sheets)==13 and len(set(sheets))==13
sources={};refs={}
for s in sheets:
    p=ROOT.parent/s;assert p.is_file(),p
    d=parse(p.read_text());n=sum(l[1]=='+3V3_ELRS' for l in children(d,'global_label'))
    if n:sources[s]=n
    for inst in children(d,'symbol'):
        r=next((p[2] for p in children(inst,'property') if p[1]=='Reference'),None)
        if r:refs.setdefault(r,[]).append(s)
assert sources=={'revb0/10-elrs-rf.kicad_sch':27,'revb0/02b-elrs-supply.kicad_sch':4},sources
assert all(refs[r]==['revb0/02b-elrs-supply.kicad_sch'] for r in ('U670','L670','R670','R671','R672','C670','C671','C672','TP670'))
print('13 existing sheet paths; ELRS supply label crosswalk:',sources,'(static, not ERC)')
