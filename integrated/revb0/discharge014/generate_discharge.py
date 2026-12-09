#!/usr/bin/env python3
"""Generate a standalone raw dual-rail discharge monitor. NOT a qualified sequencer."""
from pathlib import Path
import csv,json,uuid
P=Path(__file__).resolve().parent
BASE='18-ai-discharge-monitor'; LIB='The1DarkJ_B0_Discharge'; FP='TI_DDC0006A_DRAFT'
Q=json.dumps
U=lambda s:str(uuid.uuid5(uuid.NAMESPACE_URL,'the1darkj/b0/014/'+s))
# TI SNVSAV2B section 6, DDC (not DSE). Coordinates in local symbol space.
PINS={'TLV6700DDCR':[(1,'OUTA','open_collector',15.24,2.54,180),(2,'GND','power_in',-15.24,-5.08,0),(3,'INA+','input',-15.24,2.54,0),(4,'INB-','input',-15.24,0,0),(5,'VDD','power_in',-15.24,5.08,0),(6,'OUTB','open_collector',15.24,-2.54,180)],**{k:[(1,'1','passive',-5.08,0,0),(2,'2','passive',5.08,0,180)] for k in ['C','R']}}
PARTS=[('U1801','TLV6700DDCR','TLV6700DDCR',129.54,66.04,['AI_CORE_ABOVE_RAW','GND','AI_CORE_SENSE','AI_SMPS_SENSE','AI_PRIMARY_VIN','AI_SMPS_BELOW_RAW'],'TLV6700DDCR',LIB+':'+FP),('R1801','R','1k 1%',44.45,48.26,['AI_CORE','AI_CORE_SENSE'],'RC0402FR-071KL','Resistor_SMD:R_0402_1005Metric'),('R1802','R','1k 1%',44.45,83.82,['AI_1V8_SMPS_INPUT','AI_SMPS_SENSE'],'RC0402FR-071KL','Resistor_SMD:R_0402_1005Metric'),('R1803','R','10k 1%',218.44,48.26,['AI_PRIMARY_VIN','AI_CORE_ABOVE_RAW'],'RC0402FR-0710KL','Resistor_SMD:R_0402_1005Metric'),('R1804','R','10k 1%',218.44,83.82,['AI_PRIMARY_VIN','AI_SMPS_BELOW_RAW'],'RC0402FR-0710KL','Resistor_SMD:R_0402_1005Metric'),('C1801','C','100nF 10V X7R',129.54,105.41,['AI_PRIMARY_VIN','GND'],'GRM155R71A104KA01D','Capacitor_SMD:C_0402_1005Metric')]
def sym(kind,prefix=''):
    ic=kind.startswith('TLV'); w,h=(12.7,8.89) if ic else (2.54,2.54)
    s=[f'(symbol {Q(prefix+kind)} (pin_names (offset 0.508)) (in_bom yes) (on_board yes)',f'(property "Reference" {Q("U" if ic else kind)} (at 0 {h+3.81} 0) (effects (font (size 1 1))))',f'(property "Value" {Q(kind)} (at 0 {h+1.27} 0) (effects (font (size 1 1))))',f'(symbol "{kind}_0_1" (rectangle (start {-w} {h}) (end {w} {-h}) (stroke (width 0.254) (type default)) (fill (type background))))',f'(symbol "{kind}_1_1"']
    for n,name,t,x,y,a in PINS[kind]:s.append(f'(pin {t} line (at {x} {y} {a}) (length 2.54) (name {Q(name)} (effects (font (size 0.8 0.8)))) (number "{n}" (effects (font (size 0.8 0.8)))))')
    return '\n'.join(s)+'))'
def generate():
    rid=U('root');s=[f'(kicad_sch (version 20250114) (generator "eeschema") (uuid {rid}) (paper "A4")','(title_block (title "Rev B0 raw AI discharge monitor") (rev "014 DRAFT / NOT FOR FABRICATION"))','(lib_symbols',*(sym(k,LIB+':') for k in PINS),')'];rows=[];bom=[]
    for ref,k,v,x,y,nets,mpn,fp in PARTS:
        assert len(nets)==len(PINS[k]);s.append(f'(symbol (lib_id "{LIB}:{k}") (at {x} {y} 0) (unit 1) (in_bom yes) (on_board yes) (dnp no) (uuid {U(ref)})')
        for prop,val,dy,hide in [('Reference',ref,-13 if k.startswith('TLV') else -7.62,''),('Value',v,-10 if k.startswith('TLV') else -5.08,''),('Footprint',fp,0,'(hide yes)'),('MPN',mpn,0,'(hide yes)')]:s.append(f'(property {Q(prop)} {Q(val)} (at {x} {y+dy} 0) (effects (font (size 1 1)) {hide}))')
        for n,*_ in PINS[k]:s.append(f'(pin "{n}" (uuid {U(ref+str(n))}))')
        s.append(f'(instances (project "{BASE}" (path "/{rid}" (reference "{ref}") (unit 1)))))')
        for (n,name,t,dx,dy,a),net in zip(PINS[k],nets):
            sx,sy=round(x+dx,4),round(y-dy,4);ex=round(sx+(-5.08 if a==0 else 5.08),4)
            s.append(f'(wire (pts (xy {sx} {sy}) (xy {ex} {sy})) (stroke (width 0) (type default)) (uuid {U(ref+str(n)+"w")}))')
            s.append(f'(global_label {Q(net)} (shape passive) (at {ex} {sy} {a}) (effects (font (size 0.8 0.8)) (justify {"right" if a==0 else "left"} bottom)) (uuid {U(ref+str(n)+"l")}))')
            rows.append([ref,n,name,net])
        bom.append([ref,v,mpn,fp,1,4,'DRAFT - independent review pending'])
    for i,note in enumerate(['RAW outputs only: core low when discharged, SMPS high when discharged.','INVALID during monitor startup / UVLO: both may falsely indicate discharged.','Supply and pullups use AI_PRIMARY_VIN; require independent validity and qualified sequencing.','Raw high may approach 4.2V; never connect directly to enable, FC or pilot supply.','Monitor covers only core and VDDSMPS. Separate PMU and other rails must also be assessed.']):s.append(f'(text {Q(note)} (at 20 {140+i*6} 0) (effects (font (size 1 1)) (justify left)) (uuid {U("note"+str(i))}))')
    s.append('(embedded_fonts no))');(P/(BASE+'.kicad_sch')).write_text('\n'.join(s)+'\n')
    (P/(LIB+'.kicad_sym')).write_text('(kicad_symbol_lib (version 20250114) (generator "kicad_symbol_editor")\n'+'\n'.join(sym(k) for k in PINS)+'\n)\n')
    (P/(BASE+'.kicad_pro')).write_text(json.dumps({'meta':{'filename':BASE+'.kicad_pro','version':1}},indent=2)+'\n')
    (P/'sym-lib-table').write_text('(sym_lib_table (version 7) (lib (name "'+LIB+'") (type "KiCad") (uri "${KIPRJMOD}/'+LIB+'.kicad_sym") (options "") (descr "DRAFT")))\n')
    (P/'fp-lib-table').write_text('(fp_lib_table (version 7) (lib (name "'+LIB+'") (type "KiCad") (uri "${KIPRJMOD}/'+LIB+'.pretty") (options "") (descr "DRAFT")))\n')
    for name,headers,data in [('pinmap',['ref','pin','name','net'],rows),('bom',['ref','value','candidate_mpn','draft_footprint','qty_board','qty_four','status'],bom)]:
        with (P/(BASE+'-'+name+'.csv')).open('w',newline='') as f:w=csv.writer(f,lineterminator='\n');w.writerow(headers);w.writerows(data)
    # TI DDC0006A drawing 4214841/E: copper example 6 x 1.1x0.6, 2.7 column spacing, .95 pitch, .05 corner radius.
    # Mask expansion 0.05 (candidate NSMD), paste matches example. Courtyard margin .25 design choice.
    lib=P/(LIB+'.pretty');lib.mkdir(exist_ok=True)
    f=[f'(footprint "{FP}" (version 20250114) (generator "pcbnew") (layer "F.Cu") (attr smd)', '(descr "TI DDC0006A drawing 4214841/E review-only land pattern")', '(property "Reference" "U" (at 0 -2) (layer "F.SilkS") (effects (font (size 0.65 0.65) (thickness 0.1))))','(property "Value" "TLV6700DDCR" (at 0 2) (layer "F.Fab") (effects (font (size 0.6 0.6) (thickness 0.1))))','(fp_rect (start -0.8 -1.45) (end 0.8 1.45) (stroke (width 0.1) (type default)) (fill none) (layer "F.Fab"))','(fp_rect (start -2.15 -1.7) (end 2.15 1.7) (stroke (width 0.05) (type default)) (fill none) (layer "F.CrtYd"))','(fp_circle (center -1.8 -1.58) (end -1.7 -1.58) (stroke (width 0.1) (type default)) (fill none) (layer "F.SilkS"))']
    for n,x,y in [(1,-1.35,-.95),(2,-1.35,0),(3,-1.35,.95),(4,1.35,.95),(5,1.35,0),(6,1.35,-.95)]:
        f.append(f'(pad "{n}" smd roundrect (at {x} {y}) (size 1.1 0.6) (layers "F.Cu" "F.Paste" "F.Mask") (roundrect_rratio 0.0833333333) (solder_mask_margin 0.05) (uuid {U("pad"+str(n))}))')
    (lib/(FP+'.kicad_mod')).write_text('\n'.join(f)+'\n)\n')
if __name__=='__main__':generate()
