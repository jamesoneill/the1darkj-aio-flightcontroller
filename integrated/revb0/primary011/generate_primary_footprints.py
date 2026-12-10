#!/usr/bin/env python3
"""Reference-based, unapproved footprints; no Gerber/PCB generation."""
from pathlib import Path
HERE=Path(__file__).resolve().parent
LIB='the1darkj-B0-Primary011'
OUT=HERE/(LIB+'.pretty')

def make(name,desc,body,cy,pads,pin1=False):
    lines=[f'(footprint "{name}" (version 20240108) (generator "pcbnew") (layer "F.Cu")',f' (descr "{desc}")',' (attr smd)',f' (fp_text reference "REF**" (at 0 {-cy[1]-.8}) (layer "F.SilkS") (effects (font (size .8 .8) (thickness .12))))',f' (fp_text value "{name}" (at 0 {cy[1]+.8}) (layer "F.Fab") (effects (font (size .8 .8) (thickness .12))))',f' (fp_rect (start {-body[0]} {-body[1]}) (end {body[0]} {body[1]}) (stroke (width .1) (type default)) (fill none) (layer "F.Fab"))',f' (fp_rect (start {-cy[0]} {-cy[1]}) (end {cy[0]} {cy[1]}) (stroke (width .05) (type default)) (fill none) (layer "F.CrtYd"))']
    if pin1: lines.append(' (fp_circle (center -1.35 -1.45) (end -1.45 -1.45) (stroke (width .1) (type default)) (fill solid) (layer "F.SilkS"))')
    for num,x,y,w,h,layers,radius in pads:
        mask=' (solder_mask_margin .05)' if 'F.Mask' in layers else ''
        shape = "roundrect" if radius else "rect"
        rounding = f" (roundrect_rratio {radius})" if radius else ""
        lines.append(f' (pad "{num}" smd {shape} (at {x} {y}) (size {w} {h}) (layers {layers}){rounding}{mask})')
    (OUT/(name+'.kicad_mod')).write_text('\n'.join(lines)+'\n)\n')

def generate():
    OUT.mkdir(exist_ok=True)
    all_layers='"F.Cu" "F.Paste" "F.Mask"'; copper_mask='"F.Cu" "F.Mask"'
    # TI DLA0010A, drawing 4223750/D, example land pattern and stencil.
    pads=[(i+1,-.9,y,.6,.25,all_layers,.2) for i,y in enumerate((-1,-.5,0,.5,1))]
    pads += [(i,.75,y,.9,.25,all_layers,.2) for i,y in [(6,1),(7,.5),(9,-.5),(10,-1)]]
    pads += [(8,.55,0,1.3,.25,copper_mask,.2),('',.175,0,.55,.25,'"F.Paste"',.2),('',.925,0,.55,.25,'"F.Paste"',.2)]
    make('TI_DLA0010A_DRAFT','TI 4223750/D 03/2019 reference copper and split pad 8 paste; assembly review pending',(1,1.5),(1.55,1.75),pads,True)
    # Murata J(E)TE243A-0006-01 reference-only page 5: 2.4 outer span, .8 gap, 1.8 high.
    make('Murata_DFE201612E_DRAFT','Murata J(E)TE243A-0006-01 page 5 reference land pattern; confirm current approval drawing',(1,.8),(1.45,1.15),[(1,-.8,0,.8,1.8,all_layers,0),(2,.8,0,.8,1.8,all_layers,0)])
    (HERE/'fp-lib-table').write_text(f'(fp_lib_table (version 7) (lib (name "{LIB}") (type "KiCad") (uri "${{KIPRJMOD}}/{LIB}.pretty") (options "") (descr "DRAFT reference land patterns")))\n')
if __name__=='__main__':generate()
