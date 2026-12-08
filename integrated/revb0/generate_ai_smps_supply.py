#!/usr/bin/env python3
"""Standalone B0 review sheet; A7 generators do not overwrite it. No fabrication approval."""
from pathlib import Path
import csv, json, uuid
OUT=Path(__file__).resolve().parent
BASE='15-ai-smps-supply'
LIB='The1DarkJ_B0_SMPS_Power'
U=lambda s:str(uuid.uuid5(uuid.NAMESPACE_URL,'the1darkj/b0/010/'+s))
Q=json.dumps
# TI SLVSEF9I table 5-1; fixed-output version, FB senses output directly.
PINS={'TPS6282618DMQ':[(6,'VIN','power_in'),(1,'EN','input'),(2,'PG','open_collector'),(5,'SW','passive'),(3,'FB','input'),(4,'GND','power_in')], **{k:[(1,'1','passive'),(2,'2','passive')] for k in ('R','C','L')},'TP':[(1,'TEST','passive')]}
OUTNET='AI_1V8_SMPS_INPUT'
PARTS=[
 ('U1501','TPS6282618DMQ','TPS6282618DMQR',76.2,45.72,['AI_PRIMARY_VIN','AI_SMPS_EN','AI_SMPS_PG_TEST','AI_1V8_BUCK_SW',OUTNET,'GND'],'TPS6282618DMQR','the1darkj-B0-Power010:TI_DMQ0006A_DRAFT'),
 ('L1501','L','0.47uH',185.42,45.72,['AI_1V8_BUCK_SW',OUTNET],'XFL4015-471MEB','the1darkj-B0-Power010:Coilcraft_XFL4015_DRAFT'),
 ('C1501','C','4.7uF 6.3V X7R',76.2,81.28,['AI_PRIMARY_VIN','GND'],'JMK107BB7475MA','Capacitor_SMD:C_0603_1608Metric'),
 ('C1502','C','10uF 10V X7R',185.42,81.28,[OUTNET,'GND'],'GRM188Z71A106MA73D','Capacitor_SMD:C_0603_1608Metric'),
 ('C1503','C','10uF 10V X7R',185.42,101.6,[OUTNET,'GND'],'GRM188Z71A106MA73D','Capacitor_SMD:C_0603_1608Metric'),
 ('R1501','R','100k 1%',76.2,101.6,['AI_SMPS_EN','GND'],'RC0402FR-07100KL','Resistor_SMD:R_0402_1005Metric'),
 ('R1502','R','100k 1%',185.42,121.92,[OUTNET,'AI_SMPS_PG_TEST'],'RC0402FR-07100KL','Resistor_SMD:R_0402_1005Metric'),
 ('TP1501','TP','PG TEST ONLY',76.2,121.92,['AI_SMPS_PG_TEST'],'PCB_PAD','TestPoint:TestPoint_Pad_D1.0mm'),
]
def pin_geometry(kind):
    pins=PINS[kind]; count=3 if kind=='TPS6282618DMQ' else 1; width=12.7 if count==3 else 2.54
    for i,(num,name,typ) in enumerate(pins):
        left=i<count; yield num,name,typ,(-1 if left else 1)*(width+2.54), (count-1)*1.27-(i%count)*2.54,0 if left else 180

def sym(kind,prefix=''):
    count=3 if kind=='TPS6282618DMQ' else 1; width=12.7 if count==3 else 2.54; h=(count-1)*1.27+3.81
    ref='U' if count==3 else kind
    s=[f'(symbol {Q(prefix+kind)} (pin_names (offset 0.508)) (in_bom yes) (on_board yes)',f'(property "Reference" {Q(ref)} (at 0 {h+3.81} 0) (effects (font (size 1.27 1.27))))',f'(property "Value" {Q(kind)} (at 0 {h+1.27} 0) (effects (font (size 1.27 1.27))))',f'(symbol "{kind}_0_1" (rectangle (start {-width} {h}) (end {width} {-h}) (stroke (width 0.254) (type default)) (fill (type background))))',f'(symbol "{kind}_1_1"']
    for n,name,t,x,y,a in pin_geometry(kind):
        s.append(f'(pin {t} line (at {x} {y} {a}) (length 2.54) (name {Q(name)} (effects (font (size 1 1)))) (number "{n}" (effects (font (size 1 1)))))')
    return '\n'.join(s)+'))'

def generate():
    rid=U('root'); s=[f'(kicad_sch (version 20250114) (generator "eeschema") (uuid {rid}) (paper "A4")','(title_block (title "Rev B0 - switched AI 1.8V SMPS supply candidate") (date "2026-12-06") (rev "025 DRAFT") (comment 1 "NOT FABRICATION READY - enable driver, hold-up, EMI, thermal and ERC pending"))','(lib_symbols',*(sym(k,LIB+':') for k in PINS),')']
    rows=[]; bom=[]
    for ref,kind,value,x,y,nets,mpn,fp in PARTS:
        pins=list(pin_geometry(kind)); assert len(pins)==len(nets)
        s.append(f'(symbol (lib_id "{LIB}:{kind}") (at {x} {y} 0) (unit 1) (in_bom yes) (on_board yes) (dnp no) (uuid {U(ref)})')
        for prop,val,dy,hidden in [('Reference',ref,-12.7 if kind.startswith('TPS') else -7.62,''),('Value',value,-10.16 if kind.startswith('TPS') else -5.08,''),('Footprint',fp,0,'(hide yes)'),('MPN',mpn,0,'(hide yes)')]:
            s.append(f'(property {Q(prop)} {Q(val)} (at {x} {round(y+dy,4)} 0) (effects (font (size 1 1)) {hidden}))')
        for n,*_ in pins:s.append(f'(pin "{n}" (uuid {U(ref+str(n))}))')
        s.append(f'(instances (project "{BASE}" (path "/{rid}" (reference "{ref}") (unit 1)))))')
        for (n,name,t,px,py,a),net in zip(pins,nets):
            sx,sy=round(x+px,4),round(y-py,4); ex=round(sx+(-5.08 if a==0 else 5.08),4)
            s.append(f'(wire (pts (xy {sx} {sy}) (xy {ex} {sy})) (stroke (width 0) (type default)) (uuid {U(ref+str(n)+"wire")}))')
            # Only inter-sheet interfaces are global; local feedback, switching and PG stay local.
            scope='global_label' if net in ('AI_PRIMARY_VIN','GND',OUTNET,'AI_SMPS_EN') else 'label'
            shape='(shape passive)' if scope=='global_label' else ''
            s.append(f'({scope} {Q(net)} {shape} (at {ex} {sy} {0 if a==0 else 180}) (effects (font (size 0.88 0.88)) (justify {"right bottom" if a==0 else "left bottom"})) (uuid {U(ref+str(n)+"label")}))')
            rows.append([ref,n,name,net,scope])
        bom.append([ref,kind,value,mpn,fp,1,4,'DRAFT / land pattern and procurement not approved'])
    for i,t in enumerate(['EN default low; no driver yet. Only validated PWR_ON + sequence permission may enable.','PG pulled to output; diagnostic only. Not rail-safe or discharge confirmation.','Fixed 1.8V FB direct; 2x10uF nominal local output; verify total effective C.','Active discharge requires VIN. Battery-loss order, PMU filtering and inductor placement review OPEN.']):
        s.append(f'(text {Q(t)} (at 20.32 {157.48+i*5.08} 0) (effects (font (size 1 1)) (justify left)) (uuid {U("note"+str(i))}))')
    s.append('(embedded_fonts no))')
    (OUT/(BASE+'.kicad_sch')).write_text('\n'.join(s)+'\n')
    (OUT/(LIB+'.kicad_sym')).write_text('(kicad_symbol_lib (version 20250114) (generator "kicad_symbol_editor")\n'+'\n'.join(sym(k) for k in PINS)+'\n)\n')
    (OUT/(BASE+'.kicad_pro')).write_text(json.dumps({'meta':{'filename':BASE+'.kicad_pro','version':1}},indent=2)+'\n')
    for file,head,records in [('15-ai-smps-supply-pinmap.csv',['ref','pin','name','net','scope'],rows),('15-ai-smps-supply-bom.csv',['ref','kind','value','candidate_mpn','draft_footprint','qty_board','qty_four','status'],bom)]:
        with (OUT/file).open('w',newline='') as f: w=csv.writer(f,lineterminator="\n");w.writerow(head);w.writerows(records)
if __name__=='__main__':generate()
