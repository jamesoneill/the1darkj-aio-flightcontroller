#!/usr/bin/env python3
"""Draft static auxiliary discharge veto; not a timed power sequencer."""
from pathlib import Path
import csv,json,uuid
P=Path(__file__).resolve().parent
BASE='28-ai-discharge-veto'; LIB='The1DarkJ_B0_Interlock036'; Q=json.dumps
U=lambda s:str(uuid.uuid5(uuid.NAMESPACE_URL,'the1darkj/b0/036/'+s))
K='74LVC1G97GW'; FP=LIB+':Nexperia_SOT363-2_DRAFT'
# Nexperia 74LVC1G97 rev 8.1 figs 2, 6, 7, 9. Y = C ? A : B.
PINS={K:[(1,'B','input',-15.24,2.54,0),(2,'GND','power_in',-15.24,-5.08,0),(3,'A','input',-15.24,0,0),(4,'Y','output',15.24,0,180),(5,'VCC','power_in',15.24,5.08,180),(6,'C','input',-15.24,5.08,0)],**{k:[(1,'1','passive',-5.08,0,0),(2,'2','passive',5.08,0,180)] for k in ['C','R']}}
PARTS=[
 ('U2901',K,K,106.68,53.34,['GND','GND','AI_DISCHARGE_REQUEST','AI_DISCHARGE_QUALIFIED_LOCAL','AI_CONTROL_VIN','AI_CONTROL_VALID_RAW'],K+',125',FP),
 ('U2902',K,K,248.92,53.34,['AI_DISCHARGE_QUALIFIED_LOCAL','GND','GND','AI_AUX18_DISCHARGE_EN','AI_CONTROL_VIN','AI_AUX_ENABLE_FROM_SEQUENCER'],K+',125',FP),
 ('U2903',K,K,248.92,104.14,['AI_DISCHARGE_QUALIFIED_LOCAL','GND','GND','AI_AUX33_DISCHARGE_EN','AI_CONTROL_VIN','AI_AUX33_EN'],K+',125',FP),
 ('R2901','R','100k 1% request pull-down',50.8,104.14,['AI_DISCHARGE_REQUEST','GND'],'RC0402FR-07100KL','Resistor_SMD:R_0402_1005Metric'),
]
for i,x in enumerate((63.5,165.1,266.7),1):
 PARTS.append((f'C290{i}','C','100nF 10V X7R',x,154.94,['AI_CONTROL_VIN','GND'],'GRM155R71A104KA01D','Capacitor_SMD:C_0402_1005Metric'))
def sym(kind,prefix=''):
    ic=kind not in ('R','C'); w,h=(12.7,8.89) if ic else (2.54,2.54)
    s=[f'(symbol {Q(prefix+kind)} (pin_names (offset 0.508)) (in_bom yes) (on_board yes)',f'(property "Reference" {Q("U" if ic else kind)} (at 0 {h+3.81} 0) (effects (font (size 1 1))))',f'(property "Value" {Q(kind)} (at 0 {h+1.27} 0) (effects (font (size 1 1))))',f'(symbol "{kind}_0_1" (rectangle (start {-w} {h}) (end {w} {-h}) (stroke (width 0.254) (type default)) (fill (type background))))',f'(symbol "{kind}_1_1"']
    for n,name,t,x,y,a in PINS[kind]:s.append(f'(pin {t} line (at {x} {y} {a}) (length 2.54) (name {Q(name)} (effects (font (size 0.8 0.8)))) (number "{n}" (effects (font (size 0.8 0.8)))))')
    return '\n'.join(s)+'))'
def generate():
    rid=U('root');s=[f'(kicad_sch (version 20250114) (generator "eeschema") (uuid {rid}) (paper "A3")','(title_block (title "Rev B0 auxiliary discharge command veto") (rev "036 DRAFT / NOT FOR FABRICATION"))','(lib_symbols',*(sym(k,LIB+':') for k in PINS),')'];rows=[];bom=[]
    for ref,k,v,x,y,nets,mpn,fp in PARTS:
        assert len(nets)==len(PINS[k]);s.append(f'(symbol (lib_id "{LIB}:{k}") (at {x} {y} 0) (unit 1) (in_bom yes) (on_board yes) (dnp no) (uuid {U(ref)})')
        for prop,val,dy,hide in [('Reference',ref,-13 if k not in ('R','C') else -7.62,''),('Value',v,-10 if k not in ('R','C') else -5.08,''),('Footprint',fp,0,'(hide yes)'),('MPN',mpn,0,'(hide yes)')]:s.append(f'(property {Q(prop)} {Q(val)} (at {x} {y+dy} 0) (effects (font (size 1 1)) {hide}))')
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
    for i,note in enumerate(['Stable logic veto only: discharge request AND control valid AND NOT source enable.', 'Request has default-low bias; no physical controller driver is installed.', 'Not a break-before-make or source-isolation guarantee. Main retention remains unresolved.', 'Control supply, input thresholds, power ramps and gate timing require qualification. NOT FOR FABRICATION.']):s.append(f'(text {Q(note)} (at 20 {185+i*6} 0) (effects (font (size 1 1)) (justify left)) (uuid {U("note"+str(i))}))')
    s.append('(embedded_fonts no))');(P/(BASE+'.kicad_sch')).write_text('\n'.join(s)+'\n')
    for name,headers,data in [('pinmap',['ref','pin','name','net'],rows),('bom',['ref','value','candidate_mpn','draft_footprint','qty_board','qty_four','status'],bom)]:
        with (P/(BASE+'-'+name+'.csv')).open('w',newline='') as f:w=csv.writer(f,lineterminator='\n');w.writerow(headers);w.writerows(data)
    # Nexperia SOT363-2 fig 2: land .75 x .4, centres 1.95 apart, .65 pitch.
    lib=P/(LIB+'.pretty');lib.mkdir(exist_ok=True); name='Nexperia_SOT363-2_DRAFT'
    f=[f'(footprint "{name}" (version 20250114) (generator "pcbnew") (layer "F.Cu") (attr smd)', '(descr "Nexperia SOT363-2 Fig 2 reflow, draft")', '(property "Reference" "U" (at 0 -2.2) (layer "F.SilkS") (effects (font (size .65 .65) (thickness .1))))', '(property "Value" "74LVC1G97GW" (at 0 2.2) (layer "F.Fab") (effects (font (size .6 .6) (thickness .1))))', '(fp_rect (start -.625 -1) (end .625 1) (stroke (width .1) (type default)) (fill none) (layer "F.Fab"))', '(fp_rect (start -1.45 -1.175) (end 1.45 1.175) (stroke (width .05) (type default)) (fill none) (layer "F.CrtYd"))', '(fp_circle (center -1.5 -1.3) (end -1.4 -1.3) (stroke (width .1) (type default)) (fill none) (layer "F.SilkS"))']
    for n,x,y in [(1,-.975,-.65),(2,-.975,0),(3,-.975,.65),(4,.975,.65),(5,.975,0),(6,.975,-.65)]:
        f.append(f'(pad "{n}" smd rect (at {x} {y}) (size .75 .4) (layers "F.Cu" "F.Paste" "F.Mask") (solder_mask_margin .05) (solder_paste_margin -.05) (uuid {U("pad"+str(n))}))')
    (lib/(name+'.kicad_mod')).write_text('\n'.join(f)+'\n)\n')
if __name__=='__main__':generate()
