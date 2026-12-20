#!/usr/bin/env python3
"""Draft 1mOhm 1S high-side current sense: battery pad -> shunt -> all load VBAT.
Source of INA180A3 SOT23-5 A pinout: TI datasheet Rev H, pins 1 OUT,2 GND,3 IN+,4 IN-,5 VS.
Not a native KiCad ERC or a manufactured-current validation.
"""
from pathlib import Path
import uuid,json,csv
DIR=Path(__file__).resolve().parent
LIB='The1DarkJ_Current';BASE='whoop-current-monitor-a6'
U=lambda v:str(uuid.uuid5(uuid.NAMESPACE_URL,'the1darkj/a6/currentsense/'+v))
Q=lambda s:json.dumps(str(s))
# Electrical pin endpoints use the 50 mil schematic grid.
PINS={
 'INA180A3': [('1','OUT','output',-16.51,5.08,0),('2','GND','power_in',0,-16.51,90),('3','IN+','input',-16.51,-5.08,0),('4','IN-','input',16.51,-5.08,180),('5','VS','power_in',0,16.51,270)],
 'R':[('1','1','passive',-12.7,0,0),('2','2','passive',12.7,0,180)],
 'C':[('1','1','passive',-12.7,0,0),('2','2','passive',12.7,0,180)]}

def libsym(n,p):
 s=[f'(symbol {Q(n)} (pin_names (offset .508)) (in_bom yes) (on_board yes)',
 '(property "Reference" "U" (at 0 0 0) (effects (font (size 1.27 1.27))))',
 f'(property "Value" {Q(n)} (at 0 -2.54 0) (effects (font (size 1.27 1.27))))',
 f'(symbol {Q(n+"_0_1")} (rectangle (start -8 10) (end 8 -10) (stroke (width .25) (type default)) (fill (type background))))',f'(symbol {Q(n+"_1_1")}']
 for num,label,typ,x,y,a in p:
  s.append(f'(pin {typ} line (at {x} {y} {a}) (length 5.08) (name {Q(label)} (effects (font (size .9 .9)))) (number {Q(num)} (effects (font (size .9 .9)))))')
 return '\n'.join(s)+'))'
entries={
 'R801':('R','1mR 1% 2W shunt',{'1':'BAT_CELL','2':'VBAT'},'Resistor_SMD:R_2512_6332Metric','VERIFY: selected 4-terminal/Kelvin construction, burst temperature, PCB copper and layout'),
 'U801':('INA180A3','INA180A3IDBVR',{'1':'MONITOR_OUT','2':'GND','3':'BAT_CELL','4':'VBAT','5':'+3V3_FC'},'Package_TO_SOT_SMD:SOT-23-5','100V/V high-side amplifier SOT23 pinout A; IN+ battery side, IN- load side'),
 'R802':('R','1k ADC isolation',{'1':'MONITOR_OUT','2':'CURR_ADC'},'Resistor_SMD:R_0402_1005Metric','RC filter and protect FC ADC input'),
 'C802':('C','10n 10V X7R',{'1':'CURR_ADC','2':'GND'},'Capacitor_SMD:C_0402_1005Metric','Output filter before AT32 ADC; settle at sample time'),
 'C801':('C','100n 10V X7R',{'1':'+3V3_FC','2':'GND'},'Capacitor_SMD:C_0402_1005Metric','Amplifier supply bypass; place at pin5')}
assert set(entries['U801'][2].values())>= {'MONITOR_OUT','GND','BAT_CELL','VBAT','+3V3_FC'}
root_id=U('root');items=[f'(kicad_sch (version 20250114) (generator "eeschema") (uuid {root_id}) (paper "A4")',
 '(title_block (title "the1darkj WHOOP AIO - 1S high-side current monitor") (date "2026-12-05") (rev "A6 / NOT RELEASED") (comment 1 "Shunt between battery pad positive and VBAT; current sense for Betaflight; not qualified for high-current use"))',
 '(lib_symbols']
for name,pins in PINS.items():items.append(libsym(name,pins).replace('(symbol '+Q(name),'(symbol '+Q(LIB+':'+name),1))
items.append(')')
for i,(ref,(sym,val,nets,fp,note)) in enumerate(entries.items()):
 x=round(50.8+i%3*69.85,2);y=round(66.04+i//3*60.96,2)
 sid=U(ref);items.append(f'(symbol (lib_id {Q(LIB+":"+sym)}) (at {x} {y} 0) (unit 1) (in_bom yes) (on_board yes) (dnp no) (uuid {sid})')
 for field,value,hidden in [('Reference',ref,False),('Value',val,False),('Footprint',fp,True),('DesignNote',note,True)]:
  items.append(f'(property {Q(field)} {Q(value)} (at {x} {y-12} 0) (effects (font (size 0.85 0.85)) {"(hide yes)" if hidden else ""}))')
 for pin,label,typ,px,py,a in PINS[sym]:items.append(f'(pin {Q(pin)} (uuid {U(ref+"/"+pin)}))')
 items.append(f'(instances (project {Q(BASE)} (path "/{root_id}" (reference {Q(ref)}) (unit 1)))))')
 for pin,label,typ,px,py,a in PINS[sym]:
  sx,sy=x+px,y-py
  dx,dy={0:(-5.08,0),180:(5.08,0),90:(0,5.08),270:(0,-5.08)}[a]
  ex,ey=sx+dx,sy+dy
  items.append(f'(wire (pts (xy {sx:.4f} {sy:.4f}) (xy {ex:.4f} {ey:.4f})) (stroke (width 0) (type default)) (uuid {U(ref+"w"+pin)}))')
  items.append(f'(global_label {Q(nets[pin])} (shape passive) (at {ex:.4f} {ey:.4f} 0) (effects (font (size .85 .85)) (justify left bottom)) (uuid {U(ref+"l"+pin)}))')
notes=['BAT_CELL is the raw external battery+ pad, VBAT is after the shunt to the power/ESC rail.',
 'Battery-entry J601 pin2 must be relabeled BAT_CELL; reservoir capacitors C601-C603 remain VBAT to GND.',
 'INA180A3 pinout A: OUT=1,GND=2,IN+=3,IN-=4,VS=5; gain nominal 100; 2.7-5.5V supply.',
 '1mOhm x 20A = 20mV, amplifier approx 2.0V, shunt approx 0.4W; 30A -> 3.0V, 0.9W.',
 'This is a notional 2W 1mOhm shunt footprint, Kelvin sense and transient stability require component-specific layout.',
 'INPUT SERIES Shunt bypass or mistaken 0-ohm link would defeat current measurement; run a full continuity test.',
 'No charger or reverse-battery protection. Do not assume ESC continuous current from nominal shunt resistor rating.']
for i,t in enumerate(notes):items.append(f'(text {Q(t)} (at 23 {195+i*8} 0) (effects (font (size 1.2 1.2)) (justify left)) (uuid {U(str(i))}))')
items.append('(embedded_fonts no))')
(DIR/(BASE+'.kicad_sch')).write_text('\n'.join(items)+'\n')
(DIR/(LIB+'.kicad_sym')).write_text('(kicad_symbol_lib (version 20250114) (generator "kicad_symbol_editor")\n'+'\n'.join(libsym(n,p) for n,p in PINS.items())+'\n)\n')
(DIR/'sym-lib-table').write_text(f'(sym_lib_table (version 7) (lib (name "{LIB}") (type "KiCad") (uri "${{KIPRJMOD}}/{LIB}.kicad_sym") (options "") (descr "Current shunt monitor")))\n')
(DIR/(BASE+'.kicad_pro')).write_text(json.dumps({'meta':{'filename':BASE+'.kicad_pro','version':1}},indent=2)+'\n')
with (DIR/'current-monitor-bom.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['Reference','Value','Footprint','Four-board quantity','Qualification note'])
 for ref,(sym,val,nets,fp,note) in entries.items():w.writerow([ref,val,fp,4,note])
status={'components':len(entries),'monitor_supply':'+3V3_FC','battery_pre_shunt_net':'BAT_CELL','battery_after_shunt_net':'VBAT','adc_net':'CURR_ADC','pinout_ina180_A':entries['U801'][2], 'calc_20A':{'voltage_out_v':20*0.001*100,'shunt_loss_w':20*20*0.001},'qualification':'NOT VALIDATED','native_erc':'NOT RUN'}
assert status['pinout_ina180_A']=={'1':'MONITOR_OUT','2':'GND','3':'BAT_CELL','4':'VBAT','5':'+3V3_FC'}
(DIR/'current-monitor-checks.json').write_text(json.dumps(status,indent=2)+'\n')
print('Generated monitor',status)
