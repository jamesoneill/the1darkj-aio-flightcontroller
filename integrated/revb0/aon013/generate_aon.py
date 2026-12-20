#!/usr/bin/env python3
"""Consolidated draft AON rail. AI_AON_EN remains intentionally undriven."""
from pathlib import Path
import csv,json,uuid
P=Path(__file__).resolve().parent
BASE='17-ai-aon-supply'; LIB='The1DarkJ_B0_AON'
Q=json.dumps
U=lambda s:str(uuid.uuid5(uuid.NAMESPACE_URL,'the1darkj/b0/013/'+s))
# TI SNVS798Q Table 4-2, SOT-23 DBV. Pin 4 has no internal bond.
LDO = 'LP5907_DBV'
MPN = 'LP5907MFX-1.8/NOPB'
LAND = 'the1darkj-B0-AON:TI_DBV0005A_LP5907_DRAFT'
DATA = 'https://www.ti.com/lit/ds/symlink/lp5907.pdf'
PINS={LDO:[(1,'IN','power_in',-15.24,2.54,0),(3,'EN','input',-15.24,-2.54,0),(5,'OUT','power_out',15.24,2.54,180),(2,'GND','power_in',15.24,-2.54,180),(4,'NC','no_connect',15.24,-5.08,180)],**{k:[(1,'1','passive',-5.08,0,0),(2,'2','passive',5.08,0,180)] for k in ['C','R']}}
PARTS=[('U1701',LDO,MPN,129.54,66.04,['AI_PRIMARY_VIN','AI_AON_EN','1V8_AI_AON','GND',None],MPN,LAND),('C1701','C','1uF 10V X7R',54.61,105.41,['AI_PRIMARY_VIN','GND'],'GRM188R71A105KA61D','Capacitor_SMD:C_0603_1608Metric'),('C1702','C','1uF 10V X7R',210.82,105.41,['1V8_AI_AON','GND'],'GRM188R71A105KA61D','Capacitor_SMD:C_0603_1608Metric'),('R1701','R','100k 1%',54.61,74.93,['AI_AON_EN','GND'],'RC0402FR-07100KL','Resistor_SMD:R_0402_1005Metric')]
def sym(kind,prefix=''):
    w,h=(12.7,8.89) if kind == LDO else (2.54,2.54)
    s=[f'(symbol {Q(prefix+kind)} (pin_names (offset 0.508)) (in_bom yes) (on_board yes)',f'(property "Reference" {Q("U" if kind == LDO else kind)} (at 0 {h+3.81} 0) (effects (font (size 1 1))))',f'(property "Value" {Q(kind)} (at 0 {h+1.27} 0) (effects (font (size 1 1))))',f'(symbol "{kind}_0_1" (rectangle (start {-w} {h}) (end {w} {-h}) (stroke (width 0.254) (type default)) (fill (type background))))',f'(symbol "{kind}_1_1"']
    for n,name,t,x,y,a in PINS[kind]:s.append(f'(pin {t} line (at {x} {y} {a}) (length 2.54) (name {Q(name)} (effects (font (size 0.8 0.8)))) (number "{n}" (effects (font (size 0.8 0.8)))))')
    return '\n'.join(s)+'))'
def generate():
    rid=U('root');s=[f'(kicad_sch (version 20250114) (generator "eeschema") (uuid {rid}) (paper "A4")','(title_block (title "Rev B0 AI AON regulator candidate") (date "2026-12-20") (rev "issue 16 DRAFT / NOT FOR FABRICATION"))','(lib_symbols',*(sym(k,LIB+':') for k in PINS),')']; rows=[];bom=[]
    for ref,k,v,x,y,nets,mpn,fp in PARTS:
        assert len(nets)==len(PINS[k]);s.append(f'(symbol (lib_id "{LIB}:{k}") (at {x} {y} 0) (unit 1) (in_bom yes) (on_board yes) (dnp no) (uuid {U(ref)})')
        for prop,val,dy,hide in [('Reference',ref,-13 if k == LDO else -7.62,''),('Value',v,-10 if k == LDO else -5.08,''),('Footprint',fp,0,'(hide yes)'),('MPN',mpn,0,'(hide yes)')]:s.append(f'(property {Q(prop)} {Q(val)} (at {x} {y+dy} 0) (effects (font (size 1 1)) {hide}))')
        if k == LDO:
            s.append(f'(property "Datasheet" "{DATA}" (at {x} {y} 0) (effects (font (size 1 1)) (hide yes)))')
        for n,*_ in PINS[k]:s.append(f'(pin "{n}" (uuid {U(ref+str(n))}))')
        s.append(f'(instances (project "{BASE}" (path "/{rid}" (reference "{ref}") (unit 1)))))')
        for (n,name,t,dx,dy,a),net in zip(PINS[k],nets):
            sx,sy=round(x+dx,4),round(y-dy,4); ex=round(sx+(-5.08 if a==0 else 5.08),4)
            rows.append([ref,n,name,net])
            if net is None:
                s.append(f'(no_connect (at {sx} {sy}) (uuid {U(ref+str(n)+"nc")}))')
                continue
            s.append(f'(wire (pts (xy {sx} {sy}) (xy {ex} {sy})) (stroke (width 0) (type default)) (uuid {U(ref+str(n)+"w")}))')
            s.append(f'(global_label {Q(net)} (shape passive) (at {ex} {sy} {a}) (effects (font (size 0.8 0.8)) (justify {"right" if a==0 else "left"} bottom)) (uuid {U(ref+str(n)+"l")}))')
        bom.append([ref,v,mpn,fp,1,4,'TI DBV0005A land candidate; physical assembly and rail sequence unqualified' if k == LDO else 'DRAFT - verify passive MPN / effective capacitance'])
    for i,note in enumerate(['AI_PRIMARY_VIN is the isolated 018/020 reservoir output; no direct battery or FC tie.','AI_AON_EN defaults off; coordinated startup/shutdown driver absent. Do not energize.','At 25 C: 80us typ / 150us max to 95%; discharge 230 ohm typ. Rail timing unqualified.','Texas Instruments LP5907 DBV: 1 IN, 2 GND, 3 EN, 4 NC, 5 OUT.','AON must not outlive VDD above permitted delta; reverse current protection unresolved.']):s.append(f'(text {Q(note)} (at 20 {140+i*6} 0) (effects (font (size 1 1)) (justify left)) (uuid {U("note"+str(i))}))')
    s.append('(embedded_fonts no))');(P/(BASE+'.kicad_sch')).write_text('\n'.join(s)+'\n')
    (P/(LIB+'.kicad_sym')).write_text('(kicad_symbol_lib (version 20250114) (generator "kicad_symbol_editor")\n'+'\n'.join(sym(k) for k in PINS)+'\n)\n')
    (P/(BASE+'.kicad_pro')).write_text(json.dumps({'meta':{'filename':BASE+'.kicad_pro','version':1}},indent=2)+'\n')
    (P/'sym-lib-table').write_text('(sym_lib_table (version 7) (lib (name "'+LIB+'") (type "KiCad") (uri "${KIPRJMOD}/'+LIB+'.kicad_sym") (options "") (descr "DRAFT")))\n')
    for name,headers,data in [('pinmap',['ref','pin','name','net'],rows),('bom',['ref','value','candidate_mpn','draft_footprint','qty_board','qty_four','status'],bom)]:
        with (P/(BASE+'-'+name+'.csv')).open('w',newline='') as f:w=csv.writer(f,lineterminator='\n');w.writerow(headers);w.writerows(data)
if __name__=='__main__':generate()
