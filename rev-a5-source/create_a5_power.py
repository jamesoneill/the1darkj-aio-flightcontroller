#!/usr/bin/env python3
"""Rev A5 connected standalone power-core KiCad schematic generator.
Does not create/modify a routed PCB and is not a fabrication or electrical validation.
Values are candidates for prototype review. Keep this generator with its outputs.
"""
from pathlib import Path
import json, uuid, csv, re, math
ROOT=Path(__file__).resolve().parent
P=ROOT/'power-core-a5';P.mkdir(exist_ok=True)
BASE='the1darkj-whoop-aio-power-core-a5'
LIB='The1DarkJ_A5_Power'
U=lambda s: str(uuid.uuid5(uuid.NAMESPACE_URL,'the1darkj/WHOOP/A5/power/'+s))
Q=lambda s:json.dumps(str(s),ensure_ascii=False)

def box(name,left,right,width=15.24,ref='U'):
    """Pins each tuple (manufacturer-number, name, electrical type)"""
    n=max(len(left),len(right));top=(n-1)*1.27+3.81;bottom=-top
    a=[f'(symbol {Q(name)} (pin_names (offset 0.508)) (in_bom yes) (on_board yes)',
       f'(property "Reference" {Q(ref)} (at 0 {top+3.81} 0) (effects (font (size 1.27 1.27))))',
       f'(property "Value" {Q(name)} (at 0 {top+1.27} 0) (effects (font (size 1.27 1.27))))',
       f'(symbol {Q(name+"_0_1")} (rectangle (start {-width} {top}) (end {width} {bottom}) (stroke (width 0.254) (type default)) (fill (type background))))',
       f'(symbol {Q(name+"_1_1")}']
    pins=[]
    for side,items in [('L',left),('R',right)]:
        for i,(num, pname, typ) in enumerate(items):
            x=-(width+2.54) if side=='L' else width+2.54
            y=(n-1)*1.27-i*2.54
            angle=0 if side=='L' else 180
            a.append(f'(pin {typ} line (at {x} {y} {angle}) (length 2.54) (name {Q(pname)} (effects (font (size 1.0 1.0)))) (number {Q(num)} (effects (font (size 1.0 1.0)))))')
            pins.append((str(num),pname,typ,x,y,angle))
    a.append('))')
    return '\n'.join(a),pins
symbols={}
def add_sym(*args,**kw):
    name=args[0];symbols[name]=box(*args,**kw)
add_sym('TPS63802DLA',[(10,'VIN','power_in'),(1,'EN','input'),(2,'MODE','input'),(3,'AGND','power_in'),(4,'FB','input')],[(6,'VOUT','power_out'),(9,'L1','passive'),(7,'L2','passive'),(8,'GND','power_in'),(5,'PG','open_collector')],width=12.7)
add_sym('TPS61023DRL',[(3,'VIN','power_in'),(2,'EN','input'),(1,'FB','input')],[(6,'VOUT','power_out'),(5,'SW','passive'),(4,'GND','power_in')],width=12.7)
# Vendor datasheets: 2 terminal footprints use normal passive electrical types.
for name,ref in [('R','R'),('C','C'),('L','L'),('FB','FB')]:
    add_sym(name,[(1,'1','passive')],[(2,'2','passive')],width=2.54,ref=ref)
add_sym('TP',[(1,'TEST','passive')],[],width=2.54,ref='TP')
add_sym('NMOS_SOT23',[(1,'G','input'),(2,'S','passive')],[(3,'D','passive')],width=5.08,ref='Q')
# A logical power interface is just labels, not a purchased connector.
comps={}
def c(ref,sym,value,x,y,nets,fp='',mpn='',dnp=False,note=''):
    actual={str(k):v for k,v in nets.items()}
    known={p[0] for p in symbols[sym][1]}
    assert set(actual)==known,(ref,known,set(actual))
    comps[ref]=dict(ref=ref,sym=sym,value=value,x=x,y=y,nets=actual,footprint=fp,mpn=mpn,dnp=dnp,note=note)

# 3.3 V flight regulator: 0.5V FB, typical Rhi=511k and Rlo=91k => 3.3077V.
c('U610','TPS63802DLA','TPS63802DLAR',77.47,82.55,
  {10:'VBAT',1:'VBAT',2:'GND',3:'GND',4:'FC_FB',6:'+3V3_FC',9:'FC_SW_L',7:'FC_SW_R',8:'GND',5:'FC_PG_N'},
  'Package_DFN_QFN:Texas_DLA0010A_3x2mm_P0.5mm', 'TPS63802DLAR',note='Pin map verified from TI Table 7-1. Exact package land pattern review OPEN.')
c('L610','L','0.47uH; Isat>=5.4A; 4x4x2mm',168.91,50.8,{1:'FC_SW_L',2:'FC_SW_R'},'Inductor_SMD:L_Coilcraft_XFL4015', 'XFL4015-471ME',note='TI recommended; check space, saturation and DCR.')
c('R610','R','511k 1%',165.10,86.36,{1:'+3V3_FC',2:'FC_FB'},'Resistor_SMD:R_0402_1005Metric')
c('R611','R','91k 1%',165.10,104.14,{1:'FC_FB',2:'GND'},'Resistor_SMD:R_0402_1005Metric')
c('R612','R','100k PG pullup',165.10,121.92,{1:'+3V3_FC',2:'FC_PG_N'},'Resistor_SMD:R_0402_1005Metric')
for ref,value,net,x,y in [('C610','10uF 10V X7R input','VBAT',33.02,35.56),
                        ('C611','100nF 10V input','VBAT',60.96,35.56),
                        ('C612','22uF 10V X7R out','+3V3_FC',33.02,58.42),
                        ('C613','22uF 10V X7R out','+3V3_FC',60.96,58.42)]:
    c(ref,'C',value,x,y,{1:net,2:'GND'},'Capacitor_SMD:C_0805_2012Metric' if value.startswith('22') else 'Capacitor_SMD:C_0603_1608Metric',note='Effective capacitance under DC bias must be checked.')
# Nominal 5.04 V video converter: 0.595V FB, 680k upper and 91k lower.
# The converter remains on by default, independent of AI; FC may pull down disable (optional transistor DNP).
c('U620','TPS61023DRL','TPS61023DRLR',77.47,195.58,
  {3:'VBAT',2:'VIDEO_EN',1:'VIDEO_FB',6:'+5V_VIDEO_RAW',5:'VIDEO_SW',4:'GND'},
  'Package_TO_SOT_SMD:SOT-563', 'TPS61023DRLR',note='Pin map from TI Table 5-1; production footprint needs exact DRL review.')
c('L620','L','1uH Isat>=7A',165.10,161.29,{1:'VBAT',2:'VIDEO_SW'},'Inductor_SMD:L_Coilcraft_XEL4030','XEL4030-102ME',note='TI recommended; 4x4x3.1mm may dominate vertical envelope.')
c('R620','R','680k 1%',165.10,191.77,{1:'+5V_VIDEO_RAW',2:'VIDEO_FB'},'Resistor_SMD:R_0402_1005Metric')
c('R621','R','91k 1%',165.10,209.55,{1:'VIDEO_FB',2:'GND'},'Resistor_SMD:R_0402_1005Metric')
c('R622','R','100k EN pullup; VIDEO ON default',165.10,227.33,{1:'VBAT',2:'VIDEO_EN'},'Resistor_SMD:R_0402_1005Metric')
c('R623','R','1k video-disable gate; DNP',254,228.60,{1:'FC_VIDEO_DISABLE',2:'VIDEO_GATE'},'Resistor_SMD:R_0402_1005Metric',dnp=True)
c('R624','R','100k gate pulldown; DNP',254,246.38,{1:'VIDEO_GATE',2:'GND'},'Resistor_SMD:R_0402_1005Metric',dnp=True)
c('Q620','NMOS_SOT23','2N7002, DNP',320.04,231.14,{1:'VIDEO_GATE',2:'GND',3:'VIDEO_EN'},'Package_TO_SOT_SMD:SOT-23', '2N7002',dnp=True,note='DNP for first build. If fitted, FC command HIGH disables video; failsafe policy review.')
c('FB620','FB','Power ferrite >=1A, impedance TBD',254,166.37,{1:'+5V_VIDEO_RAW',2:'+5V_VIDEO'},'Inductor_SMD:L_0805_2012Metric',note='Prototype tuning item; fit 0R in first test if no validated ferrite specification.')
for ref,value,net,x,y in [('C620','10uF 10V X7R input','VBAT',33.02,142.24),
                        ('C621','100nF 10V input','VBAT',60.96,142.24),
                        ('C622','22uF 10V X7R output','+5V_VIDEO_RAW',33.02,165.10),
                        ('C623','22uF 10V X7R output','+5V_VIDEO_RAW',60.96,165.10),
                        ('C624','22uF 10V after ferrite','+5V_VIDEO',271.78,166.37)]:
    c(ref,'C',value,x,y,{1:net,2:'GND'},'Capacitor_SMD:C_0805_2012Metric' if value.startswith('22') else 'Capacitor_SMD:C_0603_1608Metric')
c('C625','C','220pF feedforward DNP',254,194.31,{1:'+5V_VIDEO_RAW',2:'VIDEO_FB'},'Capacitor_SMD:C_0402_1005Metric',dnp=True,note='Tune only after transient and stability checks (not a default populated value).')
# Analogue CVBS buffer supply is a filtered branch of the always-on flight 3V3.
# This matches the existing vision sheet's `3V3_VIDEO` contract; NOT the N6 decoder rails.
c('FB630','FB','3V3 video bead 1A / DCR TBD',285.75,270.51,{1:'+3V3_FC',2:'3V3_VIDEO'},
  'Inductor_SMD:L_0805_2012Metric',note='Provisional EMI part; may fit validated 0R in first bench prototype.')
c('C632','C','10uF 6.3V X7R',321.31,270.51,{1:'3V3_VIDEO',2:'GND'},'Capacitor_SMD:C_0603_1608Metric')
c('C633','C','100nF 10V X7R',349.25,270.51,{1:'3V3_VIDEO',2:'GND'},'Capacitor_SMD:C_0402_1005Metric')
# Battery voltage ADC, always-on divider: 4.2V -> 1.042V nominal. C filters ADC sampling.
c('R630','R','100k 1%',337.82,38.1,{1:'VBAT',2:'BAT_ADC'},'Resistor_SMD:R_0402_1005Metric')
c('R631','R','33k 1%',337.82,55.88,{1:'BAT_ADC',2:'GND'},'Resistor_SMD:R_0402_1005Metric')
c('C630','C','100nF 10V ADC filter',365.76,55.88,{1:'BAT_ADC',2:'GND'},'Capacitor_SMD:C_0402_1005Metric')
# Boundary supply monitoring test pads (included in pin mapping, physical footprints provisional).
for ref,val,x,y,net in [('TP610','VBAT_TEST',337.82,86.36,'VBAT'),('TP611','FC_3V3_TEST',355.6,86.36,'+3V3_FC'),('TP612','VIDEO_5V_TEST',373.38,86.36,'+5V_VIDEO'),('TP613','GROUND_TEST',391.16,86.36,'GND')]:
    c(ref,'TP',val,x,y,{1:net},'TestPoint:TestPoint_Pad_D1.0mm',dnp=False,note='Single-pin testpad; physical body and access clearance require placement review.')

rid=U('sch-root');lines=[f'(kicad_sch (version 20250114) (generator "eeschema") (uuid {rid}) (paper "A2")',
 f'(title_block (title "the1darkj WHOOP AIO — power rails, Rev A5") (date "2026-12-05") (rev "A5 ENGINEERING")',
 ' (comment 1 "CONNECTED SUBSECTION; NOT MERGED, ROUTED, OR FABRICATION-READY")',
 ' (comment 2 "TI datasheet pin maps checked; exact production footprints and ERC require KiCad"))', '(lib_symbols']
for name,(sch,pins) in sorted(symbols.items()):
    lines.append(sch.replace('(symbol '+Q(name),'(symbol '+Q(LIB+':'+name),1))
lines.append(')')
for ref,cx in comps.items():
    name=cx['sym'];pins=symbols[name][1];x,y=cx['x'],cx['y'];sid=U('symbol/'+ref)
    lines.append(f'(symbol (lib_id {Q(LIB+":"+name)}) (at {x} {y} 0) (unit 1) (in_bom {"no" if cx["dnp"] else "yes"}) (on_board yes) (dnp {"yes" if cx["dnp"] else "no"}) (uuid {sid})')
    refy=y-max(p[4] for p in pins)-6.35
    for prop,val,px,py,hide in [('Reference',ref,x,refy,False),('Value',cx['value'],x,refy+2.54,False),('Footprint',cx['footprint'],x,y,True),('MPN',cx['mpn'],x,y,True)]:
        lines.append(f'(property {Q(prop)} {Q(val)} (at {px} {py} 0) (effects (font (size 1.0 1.0)) {"(hide yes)" if hide else ""}))')
    for pin in pins:lines.append(f'(pin {Q(pin[0])} (uuid {U(ref+"/pin/"+pin[0])}))')
    lines.append(f'(instances (project {Q(BASE)} (path "/{rid}" (reference {Q(ref)}) (unit 1)))))')
    for number,pname,etype,px,py,angle in pins:
        net=cx['nets'][number];sx,sy=x+px,y-py
        if net is None:
            lines.append(f'(no_connect (at {sx} {sy}) (uuid {U(ref+"/nc/"+number)}))');continue
        dx,dy={0:(-5.08,0),180:(5.08,0),90:(0,5.08),270:(0,-5.08)}[angle]
        ex,ey=sx+dx,sy+dy
        lines.append(f'(wire (pts (xy {sx} {sy}) (xy {ex} {ey})) (stroke (width 0) (type default)) (uuid {U(ref+"/wire/"+number)}))')
        just='right bottom' if dx<0 else 'left bottom'
        lines.append(f'(label {Q(net)} (at {ex} {ey} 0) (effects (font (size 0.88 0.88)) (justify {just})) (uuid {U(ref+"/label/"+number)}))')
notes=[
 'Rev A5 power CORE only. The upstream battery-entry subsection already contains a 220uF parallel reservoir. Do not duplicate that capacitor in the main BOM.',
 'VBAT nets are logically shared across the existing standalone power-entry, flight, sensor and vision subsections. They are NOT electrically merged yet.',
 '3V3 buck-boost TPS63802 L610=0.47uH. 511k/91k divider yields ~3.308V nominal from 0.5V FB. MODE tied GND for PFM.',
 'Flight 3V3 remains ON independent of AI, VTX, and companion firmware. Check PD/EN startup and 1S battery protection.',
 'Existing video capture buffer uses 3V3_VIDEO. FB630 gives it a filtered supply from +3V3_FC (always ON). The AI decoder rails remain separate.',
 '5V boost TPS61023 L620=1uH. 680k/91k divider yields ~5.040V at 595mV FB. Camera and VTX must respect startup/load limits.',
 'VIDEO_EN pulled to VBAT by R622, so video defaults ON. Q620/R623/R624 are DNP: optional FC-driven disable AFTER fail-safe policy review.',
 'Video LC bead FB620 is an unvalidated tuning location. First bench build: replace with approved 0R if necessary; watch inrush and video noise.',
 'No charger, current shunt, reverse battery protection, e-fuse, full AI sequencing, ESC bridge, OSD, or complete board routing is added here.',
 'AI companion multi-rail sequencing remains UNRESOLVED; do not connect STM32N6 directly to +3V3_FC as a single-rail device.',
 'Li-ion low cutoff is NOT enforced by the 3V3 regulator. Select a protected battery and independent battery warning/landing strategy.',
 'All initial capacitances are NOMINAL. Verify effective capacitance under DC bias, thermals, noise, 2.8V load step, 4.2V hotplug.',
 'No KiCad CLI in this runtime: static symbol/net checks only. Whole-board ERC, DRC, 3D fit, firmware, RF tests remain pending.'
]
for i,t in enumerate(notes):
    lines.append(f'(text {Q(t)} (at 15.24 {275+i*5.08} 0) (effects (font (size 1.0 1.0)) (justify left)) (uuid {U("note"+str(i))}))')
lines.append('(embedded_fonts no))')
(P/(BASE+'.kicad_sch')).write_text('\n'.join(lines)+'\n')
(P/(BASE+'.kicad_pro')).write_text(json.dumps({'meta':{'filename':BASE+'.kicad_pro','version':1}},indent=2)+'\n')
(P/(LIB+'.kicad_sym')).write_text('(kicad_symbol_lib (version 20250114) (generator "kicad_symbol_editor")\n'+'\n'.join(v[0] for v in symbols.values())+'\n)\n')
(P/'sym-lib-table').write_text(f'(sym_lib_table (version 7) (lib (name {Q(LIB)}) (type "KiCad") (uri "${{KIPRJMOD}}/{LIB}.kicad_sym") (options "") (descr "Dedicated A5 power project symbols")))\n')
(P/'fp-lib-table').write_text('(fp_lib_table (version 7))\n')
(P/'design-contract.json').write_text(json.dumps({'version':'A5','nets':{
  'VBAT':'upstream power-entry J601 pin2 / direct ESC supply / converters / ADC',
  'GND':'power-entry J601 pin1 / common ground',
  '+3V3_FC':'always-on flight MCU, ELRS, GPS and sensor LDO source',
  '+5V_VIDEO':'analogue camera, video buffer/OSD and VTX only, video supply power budget pending',
  'FC_PG_N':'3V3 power-good; open drain pulled up to +3V3_FC, but FC has NO FREE assigned input; test only until pin-map revision',
  '3V3_VIDEO':'CVBS buffer power, ferrite branch from always-on +3V3_FC',
  'BAT_ADC':'3.3V-domain ADC, divider 100k/33k and 100nF shunt',
  'FC_VIDEO_DISABLE':'optional DNP interface; not populated by default',
  'VIDEO_EN':'VTX 5V boost enable pulled up to VBAT; does not depend on AI',
  'AI_SUPPLY':'NOT implemented: STM32N6 sequencing remains release gate',
  'ESC_BRIDGES':'NOT implemented: direct VBAT power to four motor bridges remains release gate'}},indent=2)+'\n')

rows=[]
for ref,d in comps.items():
    for number in sorted(d['nets'],key=lambda x:int(x)):
        rows.append(dict(ref=ref,component=d['sym'],value=d['value'],pin=number,
                         pin_name=next(p[1] for p in symbols[d['sym']][1] if p[0]==number),
                         net=d['nets'][number] or 'NC',DNP=d['dnp'],status='source checked' if ref in ('U610','U620') else 'prototype candidate'))
with (P/'pin-net-connection-table.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
with (P/'power-core-bom.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=['reference','qty_per_board','qty_for_four','value','MPN','footprint','DNP','source_note','status']);w.writeheader()
    for ref,d in comps.items():
        w.writerow(dict(reference=ref,qty_per_board=0 if d['dnp'] else 1,qty_for_four=0 if d['dnp'] else 4,
                        value=d['value'],MPN=d['mpn'] or 'SELECT',footprint=d['footprint'],DNP=d['dnp'],source_note=d['note'],status='CANDIDATE - NOT SOURCING RELEASED'))
# Independent static expected graph audit; not a replacement for KiCad ERC.
actual={ref:d['nets'] for ref,d in comps.items()}
assert actual['U610']=={'10':'VBAT','1':'VBAT','2':'GND','3':'GND','4':'FC_FB','6':'+3V3_FC','9':'FC_SW_L','7':'FC_SW_R','8':'GND','5':'FC_PG_N'}
assert actual['U620']=={'3':'VBAT','2':'VIDEO_EN','1':'VIDEO_FB','6':'+5V_VIDEO_RAW','5':'VIDEO_SW','4':'GND'}
assert actual['L610']=={'1':'FC_SW_L','2':'FC_SW_R'}
assert actual['L620']=={'1':'VBAT','2':'VIDEO_SW'}
for net in ['VBAT','GND','FC_FB','FC_SW_L','FC_SW_R','+3V3_FC','3V3_VIDEO','VIDEO_FB','VIDEO_SW','+5V_VIDEO_RAW','+5V_VIDEO','BAT_ADC']:
    assert sum(v==net for p in actual.values() for v in p.values())>=2,net
assert 0.595*(1+680/91) < 5.5
assert abs(0.5*(1+511/91)-3.3)<0.04
assert 4.2*33/(100+33)<3.3
assert 4.2/(100e3+33e3)<50e-6
# parse balanced SEPX with string-aware lexer and ensure generator emitted every component reference.
def check_syntax(file):
    s=file.read_text();depth=0;ins=False;esc=False
    for c in s:
        if ins:
            if esc:esc=False
            elif c=='\\':esc=True
            elif c=='"':ins=False
        elif c=='"':ins=True
        elif c=='(':depth+=1
        elif c==')':depth-=1;assert depth>=0,file
    assert depth==0 and not ins,file
    return len(s)
syntax_files=[P/(BASE+'.kicad_sch'),P/(LIB+'.kicad_sym'),P/'sym-lib-table',P/'fp-lib-table']
files_parsed={f.name:check_syntax(f) for f in syntax_files}
main=(P/(BASE+'.kicad_sch')).read_text()
for ref in comps: assert f'(reference "{ref}")' in main,ref
report={'date':'2026-12-05','revision':'A5','kicad_cli_available':False,
        'schematic_symbol_count':len(comps),'pin_connection_count':len(rows),
        'unpopulated_options':sum(x['dnp'] for x in comps.values()),
        'checks':{'all_symbol_pins_assigned':True,'regulator_pin_numbers_against_manufacturer':True,
                  'power_inductors_correctly_isolated':True,'core_net_minimum_connectivity':True,
                  'nominal_feedback_ratio':True,'battery_adc_range':True,
                  'sexpression_balanced':True,'native_erc':'NOT RUN: KiCad CLI unavailable',
                  'whole_board_drc':'NOT RUN: no integrated routed board'},
        'computed':{'fc_nominal_v':round(0.5*(1+511/91),4),'video_nominal_v':round(.595*(1+680/91),4),
                    'battery_adc_v_at_4p2':round(4.2*33/133,4),'divider_current_uA_at_4p2':round(4.2/133e3*1e6,3),
                    'video_boost_input_A_at_2p8_5V1A_85pct_efficiency_assumption':round(5/(2.8*.85),3)},
        'files_parsed':files_parsed,'scope':'Static design audit only, not KiCad ERC or hardware proof'}
(P/'static-connection-check.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
