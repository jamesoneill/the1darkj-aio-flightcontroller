#!/usr/bin/env python3
"""Generate disposable combined RF+power hierarchy after independent branch combination.
Does not edit RF-006 root or claim project-instance ERC validity.
"""
from pathlib import Path
import re, uuid
P=Path(__file__).resolve().parent.parent
old='the1darkj-whoop-aio-b0-rf-review'; new='the1darkj-whoop-aio-b0-rf-power-review'
src=P/(old+'.kicad_sch'); dest=P/(new+'.kicad_sch')
if not src.exists():raise SystemExit('RF-006 branch must be combined in a disposable checkout first')
s=src.read_text();assert s.count('(embedded_fonts no))')==1
s=s.replace(old,new).replace('Rev B0 RF review hierarchy','Rev B0 RF + supply review hierarchy').replace('ELRS pad-net draft present; supply, RF layout and AI remain incomplete; NOT FOR FABRICATION','ELRS + supply drafts present; native ERC, RF layout and AI remain incomplete; NOT FOR FABRICATION').replace('ELRS supply, RF/AI, footprints and PCB not validated','ELRS supply, UART fault isolation, RF/AI, footprints and PCB not validated')
uid=str(uuid.uuid5(uuid.NAMESPACE_URL,'the1darkj/b0/007/supply-sheet'))
block=f'''(sheet (at 206 186) (size 72 38) (fields_autoplaced)
(stroke (width 0.1524) (type default)) (fill (color 0 0 0 0))
(uuid {uid})
(property "Sheetname" "02B-ELRS-SUPPLY / DRAFT" (at 207.27 184.73 0) (effects (font (size 1.27 1.27)) (justify left bottom)))
(property "Sheetfile" "revb0/02b-elrs-supply.kicad_sch" (at 207.27 225.27 0) (effects (font (size 1.27 1.27)) (justify left top)))
(instances (project "{new}" (path "/" (page "15")))))
'''
dest.write_text(s.replace('(embedded_fonts no))',block+'(embedded_fonts no))'))
print(dest)
