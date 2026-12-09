#!/usr/bin/env python3
"""B0 isolated AI reservoir review sheet, revised with default-off charger enable in 022. No fabrication approval."""
from pathlib import Path
import csv, json, uuid
OUT=Path(__file__).resolve().parent
BASE='20-ai-holdup-input'
LIB='The1DarkJ_B0_Holdup'
U=lambda s:str(uuid.uuid5(uuid.NAMESPACE_URL,'the1darkj/b0/018/'+s))
Q=json.dumps
# TI SLVSEZ8A section 5 and figure 13. ST unused, tied to GND per datasheet.
PINS={'LM66100DCK':[(1,'VIN','power_in'),(2,'GND','power_in'),(3,'CE_N','input'),(6,'VOUT','power_out'),(5,'ST','open_collector'),(4,'NC','passive')], 'TPS2553DBV':[(1,'IN','power_in'),(2,'GND','power_in'),(3,'EN','input'),(6,'OUT','power_out'),(5,'ILIM','output'),(4,'FAULT_N','open_collector')], 'C':[(1,'1','passive'),(2,'2','passive')], 'R':[(1,'1','passive'),(2,'2','passive')]}
PARTS=[
 ('U2201','TPS2553DBV','TPS2553DBVR',63.5,63.5,['VBAT','GND','AI_RESERVOIR_EN','AI_CHARGE_LOCAL','AI_ILIM_LOCAL','NC'],'TPS2553DBVR','the1darkj-B0-Holdup018:TI_DBV0006A_DRAFT'),
 ('U2001','LM66100DCK','LM66100DCKR',193.04,63.5,['AI_CHARGE_LOCAL','GND','AI_PRIMARY_VIN','AI_PRIMARY_VIN','GND','GND'],'LM66100DCKR','the1darkj-B0-Holdup018:TI_DCK0006A_DRAFT'),
 ('C2201','C','1uF 10V X5R',35.56,101.6,['VBAT','GND'],'GRM155R61A105KE15','Capacitor_SMD:C_0402_1005Metric'),
 ('C2001','C','1uF 10V X5R',99.06,101.6,['AI_CHARGE_LOCAL','GND'],'GRM155R61A105KE15','Capacitor_SMD:C_0402_1005Metric'),
 ('C2002','C','22uF 10V X5R',165.1,101.6,['AI_PRIMARY_VIN','GND'],'GRM188R61A226ME15','Capacitor_SMD:C_0603_1608Metric'),
 ('C2003','C','22uF 10V X5R',231.14,101.6,['AI_PRIMARY_VIN','GND'],'GRM188R61A226ME15','Capacitor_SMD:C_0603_1608Metric'),
 ('R2202','R','10k 1% EN pull-down',35.56,134.62,['AI_RESERVOIR_EN','GND'],'RC0402FR-0710KL','Resistor_SMD:R_0402_1005Metric'),
 ('R2201','R','49.9k 1%',99.06,134.62,['AI_ILIM_LOCAL','GND'],'RC0402FR-0749K9L','Resistor_SMD:R_0402_1005Metric'),
]
def pin_geometry(kind):
    pins=PINS[kind]; count=3 if len(PINS[kind])==6 else 1; width=12.7 if count==3 else 2.54
    for i,(num,name,typ) in enumerate(pins):
        left=i<count; yield num,name,typ,(-1 if left else 1)*(width+2.54), (count-1)*1.27-(i%count)*2.54,0 if left else 180

def sym(kind,prefix=''):
    count=3 if len(PINS[kind])==6 else 1; width=12.7 if count==3 else 2.54; h=(count-1)*1.27+3.81
    ref='U' if count==3 else kind
    s=[f'(symbol {Q(prefix+kind)} (pin_names (offset 0.508)) (in_bom yes) (on_board yes)',f'(property "Reference" {Q(ref)} (at 0 {h+3.81} 0) (effects (font (size 1.27 1.27))))',f'(property "Value" {Q(kind)} (at 0 {h+1.27} 0) (effects (font (size 1.27 1.27))))',f'(symbol "{kind}_0_1" (rectangle (start {-width} {h}) (end {width} {-h}) (stroke (width 0.254) (type default)) (fill (type background))))',f'(symbol "{kind}_1_1"']
    for n,name,t,x,y,a in pin_geometry(kind):
        s.append(f'(pin {t} line (at {x} {y} {a}) (length 2.54) (name {Q(name)} (effects (font (size 1 1)))) (number "{n}" (effects (font (size 1 1)))))')
    return '\n'.join(s)+'))'

def generate():
    rid=U('root'); s=[f'(kicad_sch (version 20250114) (generator "eeschema") (uuid {rid}) (paper "A4")','(title_block (title "Rev B0 - current-limited isolated AI input candidate") (date "2026-12-08") (rev "022 DRAFT") (comment 1 "NOT FABRICATION READY - Current and hold-up not qualified; isolated review only"))','(lib_symbols',*(sym(k,LIB+':') for k in PINS),')']
    rows=[]; bom=[]
    for ref,kind,value,x,y,nets,mpn,fp in PARTS:
        pins=list(pin_geometry(kind)); assert len(pins)==len(nets)
        s.append(f'(symbol (lib_id "{LIB}:{kind}") (at {x} {y} 0) (unit 1) (in_bom yes) (on_board yes) (dnp no) (uuid {U(ref)})')
        for prop,val,dy,hidden in [('Reference',ref,-12.7 if len(pins)==6 else -7.62,''),('Value',value,-10.16 if len(pins)==6 else -5.08,''),('Footprint',fp,0,'(hide yes)'),('MPN',mpn,0,'(hide yes)')]:
            s.append(f'(property {Q(prop)} {Q(val)} (at {x} {round(y+dy,4)} 0) (effects (font (size 1 1)) {hidden}))')
        for n,*_ in pins:s.append(f'(pin "{n}" (uuid {U(ref+str(n))}))')
        s.append(f'(instances (project "{BASE}" (path "/{rid}" (reference "{ref}") (unit 1)))))')
        for (n,name,t,px,py,a),net in zip(pins,nets):
            sx,sy=round(x+px,4),round(y-py,4)
            if net=='NC':
                s.append(f'(no_connect (at {sx} {sy}) (uuid {U(ref+str(n)+"nc")}))')
                rows.append([ref,n,name,net,'no_connect']);continue
            ex=round(sx+(-5.08 if a==0 else 5.08),4)
            s.append(f'(wire (pts (xy {sx} {sy}) (xy {ex} {sy})) (stroke (width 0) (type default)) (uuid {U(ref+str(n)+"wire")}))')
            # Only inter-sheet interfaces are global; local feedback, switching and PG stay local.
            scope='global_label' if net in ('VBAT','GND','AI_PRIMARY_VIN','AI_RESERVOIR_EN') else 'label'
            shape='(shape passive)' if scope=='global_label' else ''
            s.append(f'({scope} {Q(net)} {shape} (at {ex} {sy} {0 if a==0 else 180}) (effects (font (size 0.88 0.88)) (justify {"right bottom" if a==0 else "left bottom"})) (uuid {U(ref+str(n)+"label")}))')
            rows.append([ref,n,name,net,scope])
        bom.append([ref,kind,value,mpn,fp,1,4,'DRAFT / land pattern and procurement not approved'])
    for i,t in enumerate(['TPS2553 EN uses R2202 and 030 upstream startup guard; no request driver.','LM66100 retained: TPS2553 reverse turn-off is too slow for hold-up.','44uF nominal only; supply sag, load and shutdown time unqualified.','AI_PRIMARY_VIN review interface only. NOT FOR FABRICATION.']):
        s.append(f'(text {Q(t)} (at 20.32 {157.48+i*5.08} 0) (effects (font (size 1 1)) (justify left)) (uuid {U("note"+str(i))}))')
    s.append('(embedded_fonts no))')
    (OUT/(BASE+'.kicad_sch')).write_text('\n'.join(s)+'\n')
    (OUT/(LIB+'.kicad_sym')).write_text('(kicad_symbol_lib (version 20250114) (generator "kicad_symbol_editor")\n'+'\n'.join(sym(k) for k in PINS)+'\n)\n')
    (OUT/'sym-lib-table').write_text('(sym_lib_table (version 7) (lib (name \"'+LIB+'\") (type \"KiCad\") (uri \"${KIPRJMOD}/'+LIB+'.kicad_sym\") (options \"\") (descr \"Draft AI isolated reservoir\")))\n')
    (OUT/(BASE+'.kicad_pro')).write_text(json.dumps({'meta':{'filename':BASE+'.kicad_pro','version':1}},indent=2)+'\n')
    for file,head,records in [('20-ai-holdup-input-pinmap.csv',['ref','pin','name','net','scope'],rows),('20-ai-holdup-input-bom.csv',['ref','kind','value','candidate_mpn','draft_footprint','qty_board','qty_four','status'],bom)]:
        with (OUT/file).open('w',newline='') as f: w=csv.writer(f,lineterminator="\n");w.writerow(head);w.writerows(records)
if __name__=='__main__':generate()
