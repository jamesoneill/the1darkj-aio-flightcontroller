#!/usr/bin/env python3
"""Extract schematic instance inventory, never call it an approved PCB BOM."""
import sys,csv,json
from collections import Counter
from pathlib import Path
R=Path(__file__).resolve().parent.parent
I=R/'integrated'
sys.path.insert(0,str(I))
from sexpr_audit import parse,children,one
records=[]
for sh in sorted(I.glob('[0-9][0-9]-*.kicad_sch')):
    d=parse(sh.read_text())
    for s in children(d,'symbol'):
        p={x[1]:x[2] for x in children(s,'property') if len(x)>2}
        if not p.get('Reference'):continue
        dnp=one(s,'dnp')
        ib=one(s,'in_bom')
        nonfit=(dnp and dnp[1].lower()=='yes') or (ib and ib[1].lower()=='no')
        fp=p.get('Footprint','')
        if not fp:reason='NO_FOOTPRINT'
        elif fp.startswith('DRAFT:') or 'DRAFT' in fp.upper():reason='DRAFT_FOOTPRINT'
        elif fp.startswith(('Inductor_SMD:','Package_DFN_QFN:','The1DarkJ_ESC4:')):reason='MISSING_LOCAL_LIBRARY_OR_UNVALIDATED'
        else:reason='REQUIRES_NATIVE_KICAD_AND_MFG_CHECK'
        records.append({'sheet':sh.stem,'reference':p.get('Reference',''),'value':p.get('Value',''),
            'footprint':fp,'fitted_per_board':0 if nonfit else 1,'quantity_four_boards':0 if nonfit else 4,
            'footprint_check':reason,'production_approved':'NO'})
assert len(set(x['reference'] for x in records))==len(records), 'Duplicated reference designators'
out=R/'manufacturing'/'a7-component-inventory.csv'
with out.open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(records[0]));w.writeheader();w.writerows(records)
count=Counter(r['footprint_check'] for r in records)
summary={'component_instances':len(records),'fitted_components_per_board':sum(r['fitted_per_board'] for r in records),
         'parts_four_boards':sum(r['quantity_four_boards'] for r in records),
         'check_categories':dict(count),'schematic_only':True,'real_price_unknown':True,
         'production_approved':False}
(R/'manufacturing'/'a7-component-inventory-summary.json').write_text(json.dumps(summary,indent=2)+'\n')
print(summary)
