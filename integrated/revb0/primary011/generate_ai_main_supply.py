#!/usr/bin/env python3
"""Standalone B0 review sheet; A7 generators do not overwrite it. No fabrication approval."""
from pathlib import Path
import csv, json, uuid
OUT=Path(__file__).resolve().parent
BASE='16-ai-main-supply'
LIB='The1DarkJ_B0_AI_Main'
U=lambda s:str(uuid.uuid5(uuid.NAMESPACE_URL,'the1darkj/b0/011/'+s))
Q=json.dumps
# TI SLVSEU9D table 7-1; all ten pads, no exposed pad inferred.
PINS={'TPS63802DLA':[(10,'VIN','power_in'),(1,'EN','input'),(2,'MODE','input'),(3,'AGND','power_in'),(4,'FB','input'),(6,'VOUT','power_out'),(9,'L1','passive'),(7,'L2','passive'),(8,'GND','power_in'),(5,'PG','open_collector')], **{k:[(1,'1','passive'),(2,'2','passive')] for k in ('R','C','L')},'TP':[(1,'TEST','passive')]}
# ref, type, value, x,y, ordered pin nets, candidate MPN, draft footprint
PARTS=[
 ('U1601','TPS63802DLA','TPS63802DLAR',76.2,63.5,['AI_PRIMARY_VIN','AI_MAIN_EN','AI_PRIMARY_VIN','GND','AI_MAIN_FB','3V3_AI_MAIN','AI_MAIN_SW1','AI_MAIN_SW2','GND','AI_MAIN_PG_TEST'],'TPS63802DLAR','the1darkj-B0-Primary011:TI_DLA0010A_DRAFT'),
 ('L1601','L','0.47uH',172.72,38.1,['AI_MAIN_SW1','AI_MAIN_SW2'],'DFE201612E-R47M=P2','the1darkj-B0-Primary011:Murata_DFE201612E_DRAFT'),
 ('R1601','R','51.1k 0.1%',172.72,63.5,['3V3_AI_MAIN','AI_MAIN_FB'],'RT0402BRD0751K1L','Resistor_SMD:R_0402_1005Metric'),
 ('R1602','R','9.1k 0.1%',172.72,83.82,['AI_MAIN_FB','GND'],'RT0402BRD079K1L','Resistor_SMD:R_0402_1005Metric'),
 ('R1603','R','100k 1%',172.72,104.14,['3V3_AI_MAIN','AI_MAIN_PG_TEST'],'RC0402FR-07100KL','Resistor_SMD:R_0402_1005Metric'),
 ('C1601','C','10uF 10V X5R',76.2,104.14,['AI_PRIMARY_VIN','GND'],'GRM188R61A106ME69','Capacitor_SMD:C_0603_1608Metric'),
 ('C1602','C','22uF 10V X5R',76.2,124.46,['3V3_AI_MAIN','GND'],'GRM188R61A226ME15','Capacitor_SMD:C_0603_1608Metric'),
 ('C1603','C','22uF 10V X5R',172.72,124.46,['3V3_AI_MAIN','GND'],'GRM188R61A226ME15','Capacitor_SMD:C_0603_1608Metric'),
 ('R1604','R','100k EN pull-down',76.2,144.78,['AI_MAIN_EN','GND'],'RC0402FR-07100KL','Resistor_SMD:R_0402_1005Metric'),
 ('TP1601','TP','AI_MAIN_PG_TEST',172.72,144.78,['AI_MAIN_PG_TEST'],'PCB_PAD','TestPoint:TestPoint_Pad_D1.0mm'),
]
def pin_geometry(kind):
    pins=PINS[kind]; count=5 if kind=='TPS63802DLA' else 1; width=12.7 if count==5 else 2.54
    for i,(num,name,typ) in enumerate(pins):
        left=i<count; yield num,name,typ,(-1 if left else 1)*(width+2.54), (count-1)*1.27-(i%count)*2.54,0 if left else 180

def sym(kind,prefix=''):
    count=5 if kind=='TPS63802DLA' else 1; width=12.7 if count==5 else 2.54; h=(count-1)*1.27+3.81
    ref='U' if count==5 else kind
    s=[f'(symbol {Q(prefix+kind)} (pin_names (offset 0.508)) (in_bom yes) (on_board yes)',f'(property "Reference" {Q(ref)} (at 0 {h+3.81} 0) (effects (font (size 1.27 1.27))))',f'(property "Value" {Q(kind)} (at 0 {h+1.27} 0) (effects (font (size 1.27 1.27))))',f'(symbol "{kind}_0_1" (rectangle (start {-width} {h}) (end {width} {-h}) (stroke (width 0.254) (type default)) (fill (type background))))',f'(symbol "{kind}_1_1"']
    for n,name,t,x,y,a in pin_geometry(kind):
        s.append(f'(pin {t} line (at {x} {y} {a}) (length 2.54) (name {Q(name)} (effects (font (size 1 1)))) (number "{n}" (effects (font (size 1 1)))))')
    return '\n'.join(s)+'))'

def generate():
    rid=U('root'); s=[f'(kicad_sch (version 20250114) (generator "eeschema") (uuid {rid}) (paper "A4")','(title_block (title "Rev B0 - switched AI primary 3.3V candidate") (date "2026-12-07") (rev "021 DRAFT") (comment 1 "NOT FABRICATION READY - AON timing, hardware sequencer, hold-up and ERC pending"))','(lib_symbols',*(sym(k,LIB+':') for k in PINS),')']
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
            scope='global_label' if net in ('AI_PRIMARY_VIN','GND','3V3_AI_MAIN','AI_MAIN_EN') else 'label'
            shape='(shape passive)' if scope=='global_label' else ''
            s.append(f'({scope} {Q(net)} {shape} (at {ex} {sy} {0 if a==0 else 180}) (effects (font (size 0.88 0.88)) (justify {"right bottom" if a==0 else "left bottom"})) (uuid {U(ref+str(n)+"label")}))')
            rows.append([ref,n,name,net,scope])
        bom.append([ref,kind,value,mpn,fp,1,4,'DRAFT / land pattern and procurement not approved'])
    for i,t in enumerate(['EN default low, no driver. MODE high: forced PWM while enabled.','PG pulled to switched output, diagnostic only; no rail-good guarantee.','AON and main POR/PDR timing must meet AN5967 Rev7 section 3.5.','Reservoir input candidate; current/energy budget unresolved. DO NOT ENABLE OR FABRICATE.']):
        s.append(f'(text {Q(t)} (at 20.32 {157.48+i*5.08} 0) (effects (font (size 1 1)) (justify left)) (uuid {U("note"+str(i))}))')
    s.append('(embedded_fonts no))')
    (OUT/(BASE+'.kicad_sch')).write_text('\n'.join(s)+'\n')
    (OUT/(LIB+'.kicad_sym')).write_text('(kicad_symbol_lib (version 20250114) (generator "kicad_symbol_editor")\n'+'\n'.join(sym(k) for k in PINS)+'\n)\n')
    (OUT/'sym-lib-table').write_text('(sym_lib_table (version 7) (lib (name \"'+LIB+'\") (type \"KiCad\") (uri \"${KIPRJMOD}/'+LIB+'.kicad_sym\") (options \"\") (descr \"Draft AI primary supply\")))\n')
    (OUT/(BASE+'.kicad_pro')).write_text(json.dumps({'meta':{'filename':BASE+'.kicad_pro','version':1}},indent=2)+'\n')
    for file,head,records in [('16-ai-main-supply-pinmap.csv',['ref','pin','name','net','scope'],rows),('16-ai-main-supply-bom.csv',['ref','kind','value','candidate_mpn','draft_footprint','qty_board','qty_four','status'],bom)]:
        with (OUT/file).open('w',newline='') as f: w=csv.writer(f,lineterminator="\n");w.writerow(head);w.writerows(records)
if __name__=='__main__':generate()
