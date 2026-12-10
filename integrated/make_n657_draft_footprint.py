#!/usr/bin/env python3
"""BGA *placement study* ONLY. Geometry source: ST B0GM 8x8/0.50, stm-db.

The 0.25mm pad size is an UNAPPROVED working assumption: manufacturing review
must confirm NSMD/SMD land-pattern guidance, paste, mask, stack-up and via-in-pad.
"""
from pathlib import Path
from n657_bga_data import BALLS
from uuid import uuid5,NAMESPACE_URL

P=Path(__file__).resolve().parent
lib=P/'the1darkj-RevB0-AI.pretty';lib.mkdir(exist_ok=True)
name='STM32N657Z0H3Q_VFBGA142_DRAFT'
row_order='ABCDEFGHJKLMNPR'
assert len(row_order)==15
p=['(footprint "'+name+'" (version 20250114) (generator "pcbnew")',
   ' (layer "F.Cu") (descr "ST VFBGA142 pin-map placement proof ONLY - unapproved 0.25mm land geometry")',
   ' (tags "STM32N657 VFBGA142 REVIEW_ONLY")',
   ' (attr smd)',
   ' (property "Reference" "U1301" (at 0 -4.9) (layer "F.SilkS") (effects (font (size 0.65 0.65) (thickness 0.1))))',
   ' (property "Value" "STM32N657Z0H3Q" (at 0 4.9) (layer "F.Fab") (effects (font (size 0.6 0.6) (thickness 0.1))))',
   ' (fp_rect (start -4 -4) (end 4 4) (stroke (width 0.1) (type default)) (fill none) (layer "F.Fab"))',
   ' (fp_rect (start -4.25 -4.25) (end 4.25 4.25) (stroke (width 0.05) (type default)) (fill none) (layer "F.CrtYd"))',
   ' (fp_circle (center -4.5 -4.5) (end -4.2 -4.5) (stroke (width 0.15) (type default)) (fill none) (layer "F.SilkS"))',
   ' (fp_text user "NOT FOR FAB" (at 0 0) (layer "F.Fab") (effects (font (size 0.4 0.4) (thickness 0.06))))']
positions=[]
for ball in BALLS:
    row=ball[0];col=int(ball[1:]);x=(col-8)*0.5;y=(row_order.index(row)-7)*0.5
    positions.append((ball,x,y))
    p.append(f' (pad "{ball}" smd circle (at {x:.2f} {y:.2f}) (size 0.25 0.25) (layers "F.Cu" "F.Paste" "F.Mask") (uuid {uuid5(NAMESPACE_URL,"the1darkj/RevB0/bga142/"+ball)}))')
p.append(')')
(lib/(name+'.kicad_mod')).write_text('\n'.join(p)+'\n')
# Route/placement must never use this as a proven footprint without independent review.
assert len(positions)==142
assert len({(x,y) for _,x,y in positions})==142
print('Created UNAPPROVED footprint',len(positions),'pads, 0.5mm pitch')

# The A7 regression recreates fp-lib-table. Add our draft library AFTER that step.
fp_table=P/'fp-lib-table'
if fp_table.exists():
    text=fp_table.read_text()
    if 'the1darkj-RevB0-AI' not in text:
        assert text.rstrip().endswith(')'), 'Unrecognised fp-lib-table'
        idx=text.rfind(')')
        text=text[:idx]+' (lib (name "the1darkj-RevB0-AI") (type "KiCad") (uri "${KIPRJMOD}/the1darkj-RevB0-AI.pretty") (options "") (descr "Unapproved engineering-only BGA placement footprint"))\n'+text[idx:]
        fp_table.write_text(text)


# Produce independent placement study, leave actual mechanical source unchanged.
mech=P.parent/'mechanical'
src=(mech/'the1darkj-rev-a8-40mm-frame.kicad_pcb').read_text()
assert src.endswith(')\n'), 'Unexpected mechanical source version'
ref='''(footprint "the1darkj-RevB0-AI:STM32N657Z0H3Q_VFBGA142_DRAFT" (layer "F.Cu") (at 113.25 118 0)
(uuid 77ce421f-b89d-506f-a886-538108044130)
(property "Reference" "U1301" (at 0 -4.9) (layer "F.SilkS") (effects (font (size 0.6 0.6) (thickness 0.09))))
(property "Value" "BGA142 / DRAFT" (at 0 4.9) (layer "F.Fab") (effects (font (size 0.6 0.6) (thickness 0.09))))
(attr smd)
(fp_rect (start -4 -4) (end 4 4) (stroke (width 0.1) (type default)) (fill none) (layer "F.Fab"))
(fp_rect (start -4.25 -4.25) (end 4.25 4.25) (stroke (width 0.05) (type default)) (fill none) (layer "F.CrtYd"))
'''
for ball,x,y in positions:
    ref+=f'(pad "{ball}" smd circle (at {x:.2f} {y:.2f}) (size 0.25 0.25) (layers "F.Cu" "F.Paste" "F.Mask"))\n'
ref+=')\n'
# retain existing mechanical target and replace the AI zone outline label with a real draft BGA
src=src[:-2]+'\n'+ref+')\n'
src=src.replace('WHOOP AIO / A8','WHOOP AIO / B0 DRAFT')
src=src.replace('NO ELECTRICAL NETS OR ROUTED COPPER; NOT FOR FABRICATION','AI PLACEMENT STUDY ONLY / NO NETS OR ROUTING / NOT FOR FABRICATION')
(mech/'DRAFT-rev-b0-bga-placement-study.kicad_pcb').write_text(src)
print('Created one-part placement study; zero routed nets')
