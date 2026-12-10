#!/usr/bin/env python3
"""Candidate bulk retention bank; NOT FOR FABRICATION."""
from pathlib import Path
import csv,json,uuid
P=Path(__file__).resolve().parent
BASE='29-ai-main-retention'; LIB='The1DarkJ_B0_Retention037'; Q=json.dumps
U=lambda s:str(uuid.uuid5(uuid.NAMESPACE_URL,'the1darkj/b0/037/'+s))
K='CP'; FP=LIB+':KEMET_W_7343-15_DRAFT'; MPN='T520W477M006ATE035'
PINS={K:[(1,'+','passive',-5.08,0,0),(2,'-','passive',5.08,0,180)]}
PARTS=[(f'C300{i}',K,'470uF 6.3V polymer',x,76.2,['AI_PRIMARY_VIN','GND'],MPN,FP) for i,x in enumerate((76.2,177.8),1)]
def sym(kind,prefix=''):
    return f'''(symbol "{prefix}{kind}" (pin_names (offset .508)) (in_bom yes) (on_board yes)
    (property "Reference" "C" (at 0 5.08 0) (effects (font (size 1 1))))
    (property "Value" "CP" (at 0 3.81 0) (effects (font (size 1 1))))
    (symbol "CP_0_1" (polyline (pts (xy -.762 -2.54) (xy -.762 2.54)) (stroke (width .254) (type default)) (fill (type none))) (polyline (pts (xy .762 -2.54) (xy .762 2.54)) (stroke (width .254) (type default)) (fill (type none))) (polyline (pts (xy -3.2 1.5) (xy -1.8 1.5)) (stroke (width .2) (type default)) (fill (type none))) (polyline (pts (xy -2.5 .8) (xy -2.5 2.2)) (stroke (width .2) (type default)) (fill (type none))))
    (symbol "CP_1_1" (pin passive line (at -5.08 0 0) (length 4.318) (name "+" (effects (font (size .8 .8)))) (number "1" (effects (font (size .8 .8))))) (pin passive line (at 5.08 0 180) (length 4.318) (name "-" (effects (font (size .8 .8)))) (number "2" (effects (font (size .8 .8)))))))'''
def generate():
    rid=U('root');s=[f'(kicad_sch (version 20250114) (generator "eeschema") (uuid {rid}) (paper "A4")','(title_block (title "Rev B0 candidate AI input retention bank") (rev "037 DRAFT / NOT FOR FABRICATION"))','(lib_symbols',*(sym(k,LIB+':') for k in PINS),')'];rows=[];bom=[]
    for ref,k,v,x,y,nets,mpn,fp in PARTS:
        assert len(nets)==len(PINS[k]);s.append(f'(symbol (lib_id "{LIB}:{k}") (at {x} {y} 0) (unit 1) (in_bom yes) (on_board yes) (dnp no) (uuid {U(ref)})')
        for prop,val,dy,hide in [('Reference',ref,-7.62,''),('Value',v,-5.08,''),('Footprint',fp,0,'(hide yes)'),('MPN',mpn,0,'(hide yes)')]:s.append(f'(property {Q(prop)} {Q(val)} (at {x} {y+dy} 0) (effects (font (size 1 1)) {hide}))')
        for n,*_ in PINS[k]:s.append(f'(pin "{n}" (uuid {U(ref+str(n))}))')
        s.append(f'(instances (project "{BASE}" (path "/{rid}" (reference "{ref}") (unit 1)))))')
        for (n,name,t,dx,dy,a),net in zip(PINS[k],nets):
            sx,sy=round(x+dx,4),round(y-dy,4);ex=round(sx+(-5.08 if a==0 else 5.08),4)
            if net is None:
                s.append(f'(no_connect (at {sx} {sy}) (uuid {U(ref+str(n)+"nc")}))')
                rows.append([ref,n,name,'NC']);continue
            s.append(f'(wire (pts (xy {sx} {sy}) (xy {ex} {sy})) (stroke (width 0) (type default)) (uuid {U(ref+str(n)+"w")}))')
            scope='label' if net.endswith('_LOCAL') else 'global_label'
            shape='' if scope=='label' else '(shape passive)'
            s.append(f'({scope} {Q(net)} {shape} (at {ex} {sy} {a}) (effects (font (size 0.8 0.8)) (justify {"right" if a==0 else "left"} bottom)) (uuid {U(ref+str(n)+"l")}))')
            rows.append([ref,n,name,net])
        bom.append([ref,v,mpn,fp,1,4,'DRAFT - independent review pending'])
    for i,note in enumerate(['Positive terminals on isolated current-limited AI_PRIMARY_VIN; retain ceramic bypasses.', 'Candidate bank adds 940uF nominal. Inrush, leakage, ESR and shutdown unqualified.', 'No change to charger or regulator enables; no pilot power connection.', 'Not a final mass or fit decision. NOT FOR FABRICATION.']):s.append(f'(text {Q(note)} (at 20 {115+i*6} 0) (effects (font (size 1 1)) (justify left)) (uuid {U("note"+str(i))}))')
    s.append('(embedded_fonts no))');(P/(BASE+'.kicad_sch')).write_text('\n'.join(s)+'\n')
    for name,headers,data in [('pinmap',['ref','pin','name','net'],rows),('bom',['ref','value','candidate_mpn','draft_footprint','qty_board','qty_four','status'],bom)]:
        with (P/(BASE+'-'+name+'.csv')).open('w',newline='') as f:w=csv.writer(f,lineterminator='\n');w.writerow(headers);w.writerows(data)
    # KEMET T2076 2026-06-29, table 2 case W density B: L=2.37 W=2.43 S=3.87 V1=9.12 V2=5.10.
    lib=P/(LIB+'.pretty');lib.mkdir(exist_ok=True);name='KEMET_W_7343-15_DRAFT'
    f=[f'(footprint "{name}" (version 20250114) (generator "pcbnew") (layer "F.Cu") (attr smd)', '(descr "KEMET W 7343-15 density B Table 2; pad 1 positive; DRAFT")', '(property "Reference" "C" (at 0 -3.05) (layer "F.SilkS") (effects (font (size .7 .7) (thickness .12))))',f'(property "Value" "{MPN}" (at 0 3.05) (layer "F.Fab") (effects (font (size .7 .7) (thickness .12))))', '(fp_rect (start -3.65 -2.15) (end 3.65 2.15) (stroke (width .1) (type default)) (fill none) (layer "F.Fab"))','(fp_rect (start -4.56 -2.55) (end 4.56 2.55) (stroke (width .05) (type default)) (fill none) (layer "F.CrtYd"))','(fp_line (start -3.4 -1.9) (end -3.4 1.9) (stroke (width .15) (type default)) (layer "F.Fab"))','(fp_line (start -3.65 -2.35) (end -2.65 -2.35) (stroke (width .12) (type default)) (layer "F.SilkS"))','(fp_line (start -3.15 -2.45) (end -3.15 -2.25) (stroke (width .12) (type default)) (layer "F.SilkS"))']
    for n,x in [(1,-3.12),(2,3.12)]:f.append(f'(pad "{n}" smd rect (at {x} 0) (size 2.37 2.43) (layers "F.Cu" "F.Paste" "F.Mask") (uuid {U("pad"+str(n))}))')
    (lib/(name+'.kicad_mod')).write_text('\n'.join(f)+'\n)\n')
if __name__=='__main__':generate()
