#!/usr/bin/env python3
"""Produce four independent source-connected 1S BB51 motor bridge schematics.
NOT an approved ESC, no layout or current rating implied. Repeatable deterministic output.
"""
from pathlib import Path
import math,uuid,json,csv,re
ROOT=Path(__file__).resolve().parent
BASE='the1darkj-esc4-rev-a6'; LIB='The1DarkJ_ESC4'
U=lambda s: str(uuid.uuid5(uuid.NAMESPACE_URL,'the1darkj/esc4/rev-a6/'+s))
Q=lambda s:json.dumps(str(s),ensure_ascii=False)
RID=U('root')
# Pin numbers from Silicon Labs EFM8BB51 QFN20 and Bluejay BB51 layout A.
# Pin 21 is the exposed center pad, internally GND (validate exact PCB land pattern).
bb_pins=[
 ('1','P0.1 / BEMF_B','input'),('2','P0.0 / NC','no_connect'),('3','GND3','power_in'),
 ('4','VDD','power_in'),('5','RSTb/C2CK','bidirectional'),('6','P2.0/C2D','bidirectional'),
 ('7','P1.6 / NC','no_connect'),('8','P1.5 / C_COM','output'),('9','P1.4 / C_PWM','output'),
 ('10','P1.3 / B_COM','output'),('11','P1.2 / B_PWM','output'),('12','GND12','power_in'),
 ('13','P1.1 / A_COM','output'),('14','P1.0 / A_PWM','output'),('15','P0.7 / NC','no_connect'),
 ('16','P0.6 / NC','no_connect'),('17','P0.5 / DSHOT','bidirectional'),
 ('18','P0.4 / VNEUT','input'),('19','P0.3 / BEMF_A','input'),('20','P0.2 / BEMF_C','input'),
 ('21','EP GND','power_in')]

def layout(items,width=15.24):
    ret=[];split=(len(items)+1)//2
    for i,(num,n,t) in enumerate(items):
        side=int(i>=split);j=i%split
        ret.append((str(num),n,t,(-1 if side==0 else 1)*(width+5.08),((split-1)/2-j)*2.54,0 if side==0 else 180))
    return ret

pins={'BB51':layout(bb_pins,17.78),
 'P_MOS': [('1','G','input',-12.70,0,0),('2','S','passive',12.7,5.08,180),('3','D','passive',12.7,-5.08,180)],
 'N_MOS': [('1','G','input',-12.70,0,0),('2','S','passive',12.7,5.08,180),('3','D','passive',12.7,-5.08,180)],
 'R': [('1','1','passive',-12.70,0,0),('2','2','passive',12.7,0,180)],
 'C': [('1','+','passive',-12.70,0,0),('2','-','passive',12.7,0,180)],
 'TP': [('1','TP','passive',-7.62,0,0)]}

def libsym(name,p):
    ys=[a[4] for a in p]
    w=17.78 if name=='BB51' else 8.89 if name in ('P_MOS','N_MOS') else 5.08
    midy=max(ys)+2.54;lo=min(ys)-2.54
    items=[f'(symbol {Q(name)} (pin_names (offset 0.508)) (in_bom yes) (on_board yes)',
      '(property "Reference" "U" (at 0 0 0) (effects (font (size 1.27 1.27))))',
      f'(property "Value" {Q(name)} (at 0 -2.54 0) (effects (font (size 1.27 1.27))))',
      f'(symbol {Q(name+"_0_1")} (rectangle (start {-w} {midy}) (end {w} {lo}) (stroke (width 0.254) (type default)) (fill (type background))))',
      f'(symbol {Q(name+"_1_1")}']
    for n,t,typ,x,y,a in p:
        items.append(f'(pin {typ} line (at {x} {y} {a}) (length 5.08) (name {Q(t)} (effects (font (size .9 .9)))) (number {Q(n)} (effects (font (size .9 .9)))))')
    return '\n'.join(items)+'))'
symbols={name:libsym(name,pp) for name,pp in pins.items()}

comp={}

# The original ESC-only R101/C101 style reference designators collide with the
# flight-controller, vision and memory sheets in the unified AIO. Emit each
# ESC passive as R7m##/C7m## while keeping internal local indexing stable.
def emit_ref(ref):
    return ref[0]+'7'+ref[1:] if re.fullmatch(r'[RC][1-4][0-9]{2}',ref) else ref

def add(ref,sym,val,x,y,connections,fp,mpn=None,omit=False,notes=''):
    assert ref not in comp,ref
    required={p[0] for p in pins[sym]}
    assert set(str(i) for i in connections)==required,(ref,required-set(connections))
    # 50 mil electrical grid. Snap one symbol origin, never an individual
    # wire end. Each pin, 200 mil stub, label and NC moves rigidly with it.
    x, y = (round(round(v / 1.27) * 1.27, 2) for v in (x, y))
    comp[ref]=dict(symbol=sym,value=val,x=x,y=y,nets={str(i):n for i,n in connections.items()},fp=fp,mpn=mpn or val,dnp=omit,notes=notes)

RFP='Resistor_SMD:R_0402_1005Metric';CFP='Capacitor_SMD:C_0603_1608Metric';CFP0402='Capacitor_SMD:C_0402_1005Metric'
PM='Package_TO_SOT_SMD:SOT-23';NM=PM
bbfp='The1DarkJ_ESC4:EFM8BB51_QFN20_EP'  # custom footprint must be reviewed against manufacturer land pattern
for m in range(1,5):
    x=83.82+(m-1)*187.96;ym=81.28
    prefix=f'E{m}_';s=lambda n:prefix+n
    bnet={p[0]:None for p in pins['BB51']}
    bnet.update({'1':s('BEMF_B'),'3':'GND','4':s('VDD'),'5':s('C2CK'),'6':s('C2D'),
      '8':s('C_COM'),'9':s('C_PWM'),'10':s('B_COM'),'11':s('B_PWM'),'12':'GND',
      '13':s('A_COM'),'14':s('A_PWM'),'17':s('RX'),'18':s('VNEUT'),
      '19':s('BEMF_A'),'20':s('BEMF_C'),'21':'GND'})
    add(f'U{700+m}','BB51','EFM8BB51F16G-C-QFN20',x,ym,bnet,bbfp,notes='BB51 Layout A; firmware build must match motor routing and commutation polarity.')
    # Battery supply (not 3.3V) tracks high-side source and avoids PMOS off-state misbias.
    add(f'R{m}60','R','0R VDD link',x-42,ym+40,{'1':'VBAT','2':s('VDD')},RFP,'0R',notes='Stuffable zero-ohm filter link; optionally replace with qualified ferrite after supply-noise tests.')
    add(f'C{m}60','C','4.7uF 10V X7R',x-42,ym+52,{'1':s('VDD'),'2':'GND'},CFP)
    # Separate bypass symbols vertically: same-row 27 mm pitch overlaps their
    # 5.08 mm wire stubs in the VDD/GND drawing. KiCad 10.0.8 exports
    # separate nets even before this change, but the overlap is ambiguous.
    add(f'C{m}61','C','100nF 10V X7R',x-15,ym+65,{'1':s('VDD'),'2':'GND'},CFP0402)
    # Initial DShot input resistor. Bidirectional DShot turnaround and electrical high margin not qualified.
    add(f'R{m}61','R','100R DShot',x+30,ym+52,{'1':f'DSHOT{m}','2':s('RX')},RFP)
    # Every MOSFET pair shares ONLY the matching phase net, not the opposite transistor's gate.
    # A_COM/B_COM/C_COM are active low PMOS; A_PWM/B_PWM/C_PWM are active high NMOS.
    for k,phase in enumerate('ABC'):
        y=211.0 + k*83.82; high=s(phase+'_COM'); low=s(phase+'_PWM')
        phase_net=s('PHASE_'+phase)
        hg=s('GATE_'+phase+'_H');lg=s('GATE_'+phase+'_L')
        # Per phase gate drive and reset default pullup/pulldown.
        add(f'Q{m}{k}1','P_MOS','AO3401A P-CH',x-22,y,{ '1':hg,'2':'VBAT','3':phase_net},PM,'AO3401A',notes='Full-production P-channel FET; 5A claim NOT approved. Source=pin 2, drain=pin 3.')
        add(f'Q{m}{k}2','N_MOS','IRLML6244 N-CH',x+28,y,{'1':lg,'2':'GND','3':phase_net},NM,'IRLML6244TRPBF',notes='Source=pin 2 GND, drain=pin 3 to phase; validate high-temperature loss.')
        add(f'R{m}{k}1','R','22R high gate',x-70,y-17.78,{'1':high,'2':hg},RFP)
        add(f'R{m}{k}2','R','22R low gate',x+67,y-17.78,{'1':low,'2':lg},RFP)
        add(f'R{m}{k}3','R','100k PMOS gate pullup',x-70,y+17.78,{'1':hg,'2':'VBAT'},RFP)
        add(f'R{m}{k}4','R','100k NMOS gate pulldown',x+67,y+17.78,{'1':lg,'2':'GND'},RFP)
        add(f'R{m}{k}5','R','33k BEMF series',x-65,y+35.56,{'1':phase_net,'2':s('BEMF_'+phase)},RFP)
        add(f'R{m}{k}6','R','10k BEMF return',x-18,y+35.56,{'1':s('BEMF_'+phase),'2':'GND'},RFP)
        add(f'C{m}{k}1','C','100pF BEMF filter DNP',x+27,y+35.56,{'1':s('BEMF_'+phase),'2':'GND'},CFP0402,omit=True,notes='Optional filter only after latency/comparator validation; default DNP.')
        add(f'TP{m}{k}0','TP',f'M{m} {phase} phase pad',x+70,y+35.56,{'1':phase_net},'WhoopAIO:Motor_Phase_Pad',mpn='PCB solder pad')
    add(f'R{m}90','R','33k neutral top',x-45,459.74,{'1':'VBAT','2':s('VNEUT')},RFP)
    add(f'R{m}91','R','10k neutral bottom',x,459.74,{'1':s('VNEUT'),'2':'GND'},RFP)
    add(f'C{m}90','C','100pF neutral DNP',x+44,459.74,{'1':s('VNEUT'),'2':'GND'},CFP0402,omit=True)
    for j,(net,t) in enumerate([(s('C2CK'),'C2CK'),(s('C2D'),'C2D'),(s('VDD'),'VDD'),('GND','GND')]):
        add(f'TP{m}9{j+2}','TP',f'E{m} {t} test',x-68+j*35,483.87,{'1':net},'TestPoint:TestPoint_Pad_D1.0mm','PCB testpad')

# KiCad symbol and schematic S-expressions
root=[f'(kicad_sch (version 20250114) (generator "eeschema") (uuid {RID}) (paper "A0")',
 f'(title_block (title "the1darkj WHOOP AIO - 4 x 1S ESC motor stages") (date "2026-12-05") (rev "A6 ENGINEERING")',
 ' (comment 1 "CONNECTED PRE-REVIEW CIRCUIT. NOT POWERED, FIRMWARE-TESTED, ROUTED, OR CURRENT-RATED.")',
 ' (comment 2 "Four EFM8BB51 BB51 layout A, P/N MOSFET bridges, BEMF and programmer pads"))',
 '(lib_symbols']
for name,v in symbols.items():root.append(v.replace('(symbol '+Q(name),'(symbol '+Q(LIB+':'+name),1))
root.append(')')
for ref,d in comp.items():
    sid=U('comp/'+ref);sym=d['symbol'];x=d['x'];y=d['y'];pp=pins[sym]
    root.append(f'(symbol (lib_id {Q(LIB+":"+sym)}) (at {x} {y} 0) (unit 1) (in_bom {"no" if d["dnp"] else "yes"}) (on_board yes) (dnp {"yes" if d["dnp"] else "no"}) (uuid {sid})')
    ry=y-max(p[4] for p in pp)-5.08
    for name,val,px,py,hide in [ ('Reference',emit_ref(ref),x,ry,False),('Value',d['value'],x,ry+2.54,False),('Footprint',d['fp'],x,y,True),('MPN',d['mpn'],x,y,True)]:
        root.append(f'(property {Q(name)} {Q(val)} (at {px} {py} 0) (effects (font (size 0.85 0.85)) {"(hide yes)" if hide else ""}))')
    for n,_,_,_,_,_ in pp:root.append(f'(pin {Q(n)} (uuid {U(ref+"/pin/"+n)}))')
    root.append(f'(instances (project {Q(BASE)} (path "/{RID}" (reference {Q(emit_ref(ref))}) (unit 1)))))')
    for n,pname,typ,px,py,a in pp:
        net=d['nets'][n];sx=round(x+px,4);sy=round(y-py,4)
        if net is None:
            root.append(f'(no_connect (at {sx} {sy}) (uuid {U(ref+"/NC/"+n)}))')
            continue
        dx,dy={0:(-5.08,0),180:(5.08,0),90:(0,5.08),270:(0,-5.08)}[a]
        ex=round(sx+dx,4);ey=round(sy+dy,4)
        root.append(f'(wire (pts (xy {sx} {sy}) (xy {ex} {ey})) (stroke (width 0) (type default)) (uuid {U(ref+"/wire/"+n)}))')
        just='right bottom' if dx<0 else 'left bottom'
        root.append(f'(label {Q(net)} (at {ex} {ey} 0) (effects (font (size 0.78 0.78)) (justify {just})) (uuid {U(ref+"/label/"+n)}))')
notes=[
 'ENGINEERING HOLD. Four MOSFET bridges are electrically defined but switching deadtime, regen spikes, power losses and current capability have not been measured.',
 'Bluejay EFM8BB51 layout A: P1.0/1.2/1.4=active-high low-side PWM, P1.1/1.3/1.5=active-low PMOS high-side, P0.5=DShot, P0.1/0.2/0.3=BEMF, P0.4=VNEUT.',
 'AO3401A max on resistance at VGS=-2.5V = 85mOhm. Its -4A marketing current is NOT a usable ESC continuous current rating.',
 'IRLML6244 max on resistance at VGS=+2.5V = 27mOhm. Both depend on real 1S voltage/temperature and copper.',
 'BB51 VDD is linked to VBAT, not fixed 3.3V, so the PMOS source/gate off voltage remains aligned as the battery changes.',
 'Pullups/pulldowns bias all 24 gates OFF while controller resets. P1 ports require software break-before-make interlock.',
 'BEMF resistor divisors are PROVISIONAL 33k/10k and neutral uses same ratio. Comparator operating range and back-EMF transients must be validated.',
 'NC pins represent intentionally unused inputs, not floating required power. Check EP exposed pad footprint vs datasheet.',
 'DShot bi-directional logic compatibility between 3.3V FC and VBAT ESC supply requires scope and min/max logic validation.',
 'Each motor has three PCB phase pads. No motor current rating or solderpad thermals are approved.',
 'No low-voltage cut-off or active-current limitation is implemented by the ESC schematic. Propeller-free first-article bench required.' ]
for i,n in enumerate(notes):
    root.append(f'(text {Q(n)} (at 20.32 {520+i*5.08} 0) (effects (font (size .9 .9)) (justify left)) (uuid {U("note"+str(i))}))')
root.append('(embedded_fonts no))')
(ROOT/(BASE+'.kicad_sch')).write_text('\n'.join(root)+'\n')
(ROOT/(LIB+'.kicad_sym')).write_text('(kicad_symbol_lib (version 20250114) (generator "kicad_symbol_editor")\n'+'\n'.join(symbols.values())+'\n)\n')
(ROOT/'sym-lib-table').write_text(f'(sym_lib_table (version 7) (lib (name {Q(LIB)}) (type "KiCad") (uri "${{KIPRJMOD}}/{LIB}.kicad_sym") (options "") (descr "Rev A6 four channel ESC symbols")))\n')
(ROOT/'fp-lib-table').write_text('(fp_lib_table (version 7))\n')
(ROOT/(BASE+'.kicad_pro')).write_text(json.dumps({'meta':{'filename':BASE+'.kicad_pro','version':1}},indent=2))
with (ROOT/'esc4-bom.csv').open('w',newline='') as f:
    w=csv.writer(f);w.writerow(['Reference','Value','MPN','Footprint','Fitted','Four-board instances','Design note'])
    for ref,d in sorted(comp.items()):w.writerow([emit_ref(ref),d['value'],d['mpn'],d['fp'],not d['dnp'],4 if not d['dnp'] else 0,d['notes']])
with (ROOT/'esc4-netlist-intent.csv').open('w',newline='') as f:
    w=csv.writer(f);w.writerow(['Reference','Symbol pin','Pin name','Net'])
    for ref,d in sorted(comp.items()):
        for n,name,*_ in pins[d['symbol']]:w.writerow([emit_ref(ref),n,name,d['nets'][n] or 'NO_CONNECT'])
checks={}
checks['part_count']=len(comp);checks['fitted']=sum(not d['dnp'] for d in comp.values());checks['fets']=sum(d['symbol'] in ('P_MOS','N_MOS') for d in comp.values());checks['mcu']=sum(d['symbol']=='BB51' for d in comp.values())
checks['each_esc_3_high_3_low']=all(sum(1 for ref,d in comp.items() if ref.startswith(f'Q{i}') and d['symbol']=='P_MOS')==3 and sum(1 for ref,d in comp.items() if ref.startswith(f'Q{i}') and d['symbol']=='N_MOS')==3 for i in range(1,5))
checks['bridge_off_pullups_pulldowns']=all(comp[f'R{m}{k}3']['nets']['2']=='VBAT' and comp[f'R{m}{k}4']['nets']['2']=='GND' for m in range(1,5) for k in range(3))
checks['all_phase_nets_have_2_switches_1_pad']=all(sum(s(f'PHASE_{p}') in d['nets'].values() for d in comp.values() if d['symbol'] in ('P_MOS','N_MOS'))==2 and any(d['symbol']=='TP' and s(f'PHASE_{p}') in d['nets'].values() for d in comp.values()) for m in range(1,5) for p in 'ABC' for s in [lambda t,mm=m:f'E{mm}_{t}'])
checks['four_independent_dshot']=all(comp[f'R{i}61']['nets']['1']==f'DSHOT{i}' for i in range(1,5))
checks['no_duplicate_pin_map']=len({p[0] for p in pins['BB51']})==len(pins['BB51'])
checks['balanced_parentheses']=sum(1 for c in ''.join(root) if c=='(')==sum(1 for c in ''.join(root) if c==')')
checks['whole_board_ERC']='NOT RUN: KiCad executable unavailable; subsection interface model checks only'
checks['thermal_current_rating']='NOT APPROVED'
(ROOT/'static-esc-checks.json').write_text(json.dumps(checks,indent=2)+'\n')
assert all(v for v in checks.values() if isinstance(v,bool)),checks
print(json.dumps(checks,indent=2))
