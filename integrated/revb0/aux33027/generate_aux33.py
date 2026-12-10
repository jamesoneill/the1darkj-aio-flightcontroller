#!/usr/bin/env python3
"""Draft switched 3.3 V auxiliary rail; hardware sequence control remains undriven."""
from pathlib import Path
import csv,json,uuid
P=Path(__file__).resolve().parent
BASE='22-ai-aux33-supply'; LIB='The1DarkJ_B0_AUX33'
Q=json.dumps
U=lambda s:str(uuid.uuid5(uuid.NAMESPACE_URL,'the1darkj/b0/027/'+s))
# TI SLVSD76C section 5, DBV0006A; CT connected, QOD tied to VOUT.
PINS={'TPS22918DBVR':[(1,'VIN','power_in',-15.24,5.08,0),(2,'GND','power_in',-15.24,0,0),(3,'ON','input',-15.24,-5.08,0),(4,'CT','passive',15.24,-5.08,180),(5,'QOD','passive',15.24,0,180),(6,'VOUT','power_out',15.24,5.08,180)],**{k:[(1,'1','passive',-5.08,0,0),(2,'2','passive',5.08,0,180)] for k in ['C','R']}}
PARTS=[('U2301','TPS22918DBVR','TPS22918DBVR',129.54,66.04,['3V3_AI_MAIN','GND','AI_AUX33_EN','AI_AUX33_CT','3V3_AI_AUX','3V3_AI_AUX'],'TPS22918DBVR','the1darkj-B0-Power010:TI_DBV0006A_AUX33_DRAFT'),('C2301','C','4.7uF 6.3V X7R',54.61,105.41,['3V3_AI_MAIN','GND'],'JMK107BB7475MA-T','Capacitor_SMD:C_0603_1608Metric'),('C2302','C','470pF 50V C0G',210.82,105.41,['AI_AUX33_CT','GND'],'GRM1555C1H471JA01D','Capacitor_SMD:C_0402_1005Metric'),('R2301','R','100k 1%',54.61,74.93,['AI_AUX33_EN','GND'],'RC0402FR-07100KL','Resistor_SMD:R_0402_1005Metric')]
def sym(kind,prefix=''):
    w,h=(12.7,8.89) if kind.startswith('TPS') else (2.54,2.54)
    s=[f'(symbol {Q(prefix+kind)} (pin_names (offset 0.508)) (in_bom yes) (on_board yes)',f'(property "Reference" {Q("U" if kind.startswith("LD") else kind)} (at 0 {h+3.81} 0) (effects (font (size 1 1))))',f'(property "Value" {Q(kind)} (at 0 {h+1.27} 0) (effects (font (size 1 1))))',f'(symbol "{kind}_0_1" (rectangle (start {-w} {h}) (end {w} {-h}) (stroke (width 0.254) (type default)) (fill (type background))))',f'(symbol "{kind}_1_1"']
    for n,name,t,x,y,a in PINS[kind]:s.append(f'(pin {t} line (at {x} {y} {a}) (length 2.54) (name {Q(name)} (effects (font (size 0.8 0.8)))) (number "{n}" (effects (font (size 0.8 0.8)))))')
    return '\n'.join(s)+'))'
def generate():
    rid=U('root');s=[f'(kicad_sch (version 20250114) (generator "eeschema") (uuid {rid}) (paper "A4")','(title_block (title "Rev B0 AI 3.3V auxiliary switch candidate") (date "2026-12-08") (rev "027 DRAFT / NOT FOR FABRICATION"))','(lib_symbols',*(sym(k,LIB+':') for k in PINS),')']; rows=[];bom=[]
    for ref,k,v,x,y,nets,mpn,fp in PARTS:
        assert len(nets)==len(PINS[k]);s.append(f'(symbol (lib_id "{LIB}:{k}") (at {x} {y} 0) (unit 1) (in_bom yes) (on_board yes) (dnp no) (uuid {U(ref)})')
        for prop,val,dy,hide in [('Reference',ref,-13 if k.startswith('TPS') else -7.62,''),('Value',v,-10 if k.startswith('TPS') else -5.08,''),('Footprint',fp,0,'(hide yes)'),('MPN',mpn,0,'(hide yes)')]:s.append(f'(property {Q(prop)} {Q(val)} (at {x} {y+dy} 0) (effects (font (size 1 1)) {hide}))')
        for n,*_ in PINS[k]:s.append(f'(pin "{n}" (uuid {U(ref+str(n))}))')
        s.append(f'(instances (project "{BASE}" (path "/{rid}" (reference "{ref}") (unit 1)))))')
        for (n,name,t,dx,dy,a),net in zip(PINS[k],nets):
            sx,sy=round(x+dx,4),round(y-dy,4); ex=round(sx+(-5.08 if a==0 else 5.08),4)
            s.append(f'(wire (pts (xy {sx} {sy}) (xy {ex} {sy})) (stroke (width 0) (type default)) (uuid {U(ref+str(n)+"w")}))')
            s.append(f'(global_label {Q(net)} (shape passive) (at {ex} {sy} {a}) (effects (font (size 0.8 0.8)) (justify {"right" if a==0 else "left"} bottom)) (uuid {U(ref+str(n)+"l")}))')
            rows.append([ref,n,name,net])
        bom.append([ref,v,mpn,fp,1,4,'DRAFT - DBV0006A land pattern, mask/paste/assembly unqualified' if k.startswith('TPS') else 'DRAFT - verify passive MPN / effective capacitance'])
    for i,note in enumerate(['3V3_AI_MAIN supplies switched 3V3_AI_AUX; no direct battery, FC or pilot rail connection.','AI_AUX33_EN defaults off; coordinated hardware driver absent. Do not energize.','QOD tied to VOUT; discharge weakens as VIN collapses; no guaranteed reverse blocking.','CT 470pF sets nominal slew only; actual load and timing not qualified.','DBV0006A 4214840/G land pattern; native ERC/DRC and assembly approval pending.' ]):s.append(f'(text {Q(note)} (at 20 {140+i*6} 0) (effects (font (size 1 1)) (justify left)) (uuid {U("note"+str(i))}))')
    s.append('(embedded_fonts no))');(P/(BASE+'.kicad_sch')).write_text('\n'.join(s)+'\n')
    (P/(LIB+'.kicad_sym')).write_text('(kicad_symbol_lib (version 20250114) (generator "kicad_symbol_editor")\n'+'\n'.join(sym(k) for k in PINS)+'\n)\n')
    (P/(BASE+'.kicad_pro')).write_text(json.dumps({'meta':{'filename':BASE+'.kicad_pro','version':1}},indent=2)+'\n')
    (P/'sym-lib-table').write_text('(sym_lib_table (version 7) (lib (name "'+LIB+'") (type "KiCad") (uri "${KIPRJMOD}/'+LIB+'.kicad_sym") (options "") (descr "DRAFT")))\n')
    for name,headers,data in [('pinmap',['ref','pin','name','net'],rows),('bom',['ref','value','candidate_mpn','draft_footprint','qty_board','qty_four','status'],bom)]:
        with (P/(BASE+'-'+name+'.csv')).open('w',newline='') as f:w=csv.writer(f,lineterminator='\n');w.writerow(headers);w.writerows(data)
if __name__=='__main__':generate()
