#!/usr/bin/env python3
"""Rev A7 pin-level GNSS, lean CVBS wiring, and pogo-debug connection sheets.
Not a substitute for KiCad ERC or routed RF/USB electrical verification.
"""
import json,uuid
from pathlib import Path
P=Path(__file__).resolve().parent
U=lambda s:str(uuid.uuid5(uuid.NAMESPACE_URL,'the1darkj/A7/io/'+s))
Q=lambda s:json.dumps(str(s),ensure_ascii=False)
LIB='the1darkj-A7-IO'

def make_sym(name,left,right,width=14.0,ref='U'):
    n=max(len(left),len(right));top= (n-1)*1.27+3.81;bot=-top
    pins=[]
    s=[f'(symbol {Q(name)} (pin_names (offset 0.508)) (in_bom yes) (on_board yes)',
       f'(property "Reference" {Q(ref)} (at 0 {top+3.81} 0) (effects (font (size 1.27 1.27))))',
       f'(property "Value" {Q(name)} (at 0 {top+1.27} 0) (effects (font (size 1.27 1.27))))',
       f'(symbol {Q(name+"_0_1")} (rectangle (start {-width} {top}) (end {width} {bot}) (stroke (width 0.254) (type default)) (fill (type background))))',
       f'(symbol {Q(name+"_1_1")}']
    for side,items in [('L',left),('R',right)]:
        for i,(pn,nm,typ) in enumerate(items):
            x=-(width+2.54) if side=='L' else width+2.54
            y=(n-1)*1.27-i*2.54;deg=0 if side=='L' else 180
            s.append(f'(pin {typ} line (at {x} {y} {deg}) (length 2.54) (name {Q(nm)} (effects (font (size 0.8 0.8)))) (number {Q(pn)} (effects (font (size 0.8 0.8)))))')
            pins.append((str(pn),nm,typ,x,y,deg))
    s.append('))')
    return ('\n'.join(s),pins)
S={}
def add(name,l,r,w=14,ref='U'):S[name]=make_sym(name,l,r,w,ref)
add('PAD3',[('1','PWR','passive'),('2','GND','passive')],[('3','VIDEO','passive')],7.62,'J')
add('PAD4',[('1','PWR','passive'),('2','GND','passive')],[('3','VIDEO','passive'),('4','CONTROL','passive')],7.62,'J')
add('PAD5',[('1','SWDIO','passive'),('2','SWCLK','passive'),('3','RESET','passive')],[('4','VREF','passive'),('5','GND','passive')],7.62,'J')
add('PAD4_USB',[('1','USB_D+','passive'),('2','USB_D-','passive')],[('3','GND','passive'),('4','VBUS_DETECT_ONLY','passive')],7.62,'J')
add('R',[('1','A','passive')],[('2','B','passive')],2.54,'R')
add('C',[('1','A','passive')],[('2','B','passive')],2.54,'C')
add('FB',[('1','A','passive')],[('2','B','passive')],2.54,'FB')
add('UFL',[('1','RF_50','passive')],[('2','GND','passive'),('3','GND','passive')],7.62,'J')

GND=['A1','A2','A3','A8','A9','B2','B8','C3','C9','E3','E4','E9','F1','F3','F4','G3','G4','G5','G6','H8','J8','J9']
Gpins={x:'GND' for x in GND}
Gpins.update({'A4':'RTC_I','A5':'RTC_O','A6':'EXTINT','A7':'TIMEPULSE','B1':'VCC','B9':'RF_IN',
 'C1':'Reserved','C4':'RESET_N','C5':'Reserved','C6':'VCC_RF','C7':'SAFEBOOT_N',
 'D1':'SDA','D2':'Reserved','D9':'Reserved','E1':'SCL','E2':'Reserved','E7':'Reserved',
 'F7':'PIO6','F9':'Reserved','G1':'TX','G7':'Reserved','G9':'Reserved','H1':'RX','H9':'LNA_EN',
 'J1':'Reserved','J2':'Reserved','J3':'Reserved','J4':'V_IO','J5':'V_BCKP','J6':'VIO_SEL','J7':'Reserved'})
# 53 physical manufacturer pads listed in MIA-M10Q reference; package land pattern remains fabrication blocker.
assert len(Gpins)==len(set(Gpins))
ball_order=sorted(Gpins,key=lambda b:('ABCDEFGHJ'.index(b[0]),int(b[1:])))
left=[(b,Gpins[b],'power_in' if Gpins[b] in ['VCC','V_IO','V_BCKP'] else 'passive' if Gpins[b]=='GND' else 'bidirectional') for b in ball_order[::2]]
right=[(b,Gpins[b],'power_in' if Gpins[b] in ['VCC','V_IO','V_BCKP'] else 'passive' if Gpins[b]=='GND' else 'bidirectional') for b in ball_order[1::2]]
add('MIA_M10Q',left,right,25.4,'U')

# net=None means deliberately unused pin, explicitly marked no-connect.
C={}
def c(ref,symbol,value,x,y,nets,fp='',note='',dnp=False):
 nets={str(k):v for k,v in nets.items()}; known={v[0] for v in S[symbol][1]}
 assert set(nets)==known,(ref,known-set(nets),set(nets)-known)
 C[ref]=dict(sym=symbol,value=value,x=x,y=y,nets=nets,fp=fp,note=note,dnp=dnp)

def reset():C.clear()
def generate(filename,title,notes):
 root=U(filename)
 arr=[f'(kicad_sch (version 20250114) (generator "eeschema") (uuid {root}) (paper "A2")',
      f'(title_block (title {Q(title)}) (rev "A7 REVIEW") (date "2026-12-05") (comment 1 "ELECTRICAL DRAFT / NOT FOR FABRICATION"))','(lib_symbols']
 for name,(symbol,_) in S.items():arr.append(symbol.replace('(symbol '+Q(name),'(symbol '+Q(LIB+':'+name),1))
 arr.append(')')
 for ref,v in C.items():
  # Pins are defined on the 50 mil grid relative to this origin.
  x, y = (round(round(v[axis] / 1.27) * 1.27, 2) for axis in ('x', 'y'))
  pins=S[v['sym']][1]; sid=U(filename+'/'+ref)
  arr.append(f'(symbol (lib_id {Q(LIB+":"+v["sym"])}) (at {x} {y} 0) (unit 1) (in_bom {"no" if v["dnp"] else "yes"}) (on_board yes) (dnp {"yes" if v["dnp"] else "no"}) (uuid {sid})')
  basey=y-max(p[4] for p in pins)-6.35
  for prop,val,px,py,hide in [('Reference',ref,x,basey,False),('Value',v['value'],x,basey+2.54,False),('Footprint',v['fp'],x,y,True)]:
   arr.append(f'(property {Q(prop)} {Q(val)} (at {px} {round(py,2)} 0) (effects (font (size 0.9 0.9)) {"(hide yes)" if hide else ""}))')
  for no,*_ in pins:arr.append(f'(pin {Q(no)} (uuid {U(filename+"/"+ref+"/pin/"+no)}))')
  arr.append(f'(instances (project "the1darkj-whoop-aio-a7" (path "/{root}" (reference {Q(ref)}) (unit 1)))))')
  for pn,nm,t,px,py,deg in pins:
   net=v['nets'][pn];sx,sy=round(x+px,2),round(y-py,2)
   if net is None:
    arr.append(f'(no_connect (at {sx} {sy}) (uuid {U(filename+"/"+ref+"/nc/"+pn)}))');continue
   dx=-5.08 if deg==0 else 5.08; ex=round(sx+dx,2)
   arr.append(f'(wire (pts (xy {sx} {sy}) (xy {ex} {sy})) (stroke (width 0) (type default)) (uuid {U(filename+"/"+ref+"/wire/"+pn)}))')
   arr.append(f'(global_label {Q(net)} (shape passive) (at {ex} {sy} 0) (effects (font (size 0.65 0.65)) (justify {"right bottom" if dx<0 else "left bottom"})) (uuid {U(filename+"/"+ref+"/label/"+pn)}))')
 for i,t in enumerate(notes):
  arr.append(f'(text {Q(t)} (at 14 {320+i*4.3} 0) (effects (font (size 0.9 0.9)) (justify left)) (uuid {U(filename+"/note/"+str(i))}))')
 arr.append('(embedded_fonts no))')
 (P/(filename+'.kicad_sch')).write_text('\n'.join(arr)+'\n')
 return {'filename':filename+'.kicad_sch','parts':len(C),'ball_pins':len(S['MIA_M10Q'][1]) if 'gnss' in filename else None,
         'pins':sum(len(S[v['sym']][1]) for v in C.values()),'references':sorted(C),'fitted_count':sum(not v['dnp'] for v in C.values()),
         'missing_footprints':[r for r,v in C.items() if not v['fp'] or v['fp'].startswith('DRAFT')],
         'global_labels':sorted(set(n for v in C.values() for n in v['nets'].values() if n))}

results=[]
reset()
# Rev A8: selectable analogue-camera voltage. Keep 5V populated by default until
# the actual camera has been checked. Fitting R905 and R906 together is a hard
# 5V-to-3V3 SHORT and must be prevented by the assembly configuration test.
c('J901','PAD3','FPV CAM 3 pads',65,75,{'1':'CAM_PWR_SELECTED','2':'GND','3':'CAM_CVBS'},'WhoopAIO:Camera_3_Pads_DRAFT','Camera supply is assembly selectable; do not assume the installed camera accepts 3V3')
c('R905','R','0R 5V CAM DEFAULT / FIT',65,111,{'1':'+5V_VIDEO','2':'CAM_PWR_SELECTED'},'Resistor_SMD:R_0402_1005Metric','Fit R905 only for 5V camera',dnp=False)
c('R906','R','0R 3V3 CAM OPTION / DNP',110,111,{'1':'3V3_CAM_FILTERED','2':'CAM_PWR_SELECTED'},'Resistor_SMD:R_0402_1005Metric','Fit R906 only after confirming camera 3V3 compatibility; never fit with R905',dnp=True)
c('FB903','FB','3V3 camera ferrite OPTIONAL DNP',160,111,{'1':'+3V3_FC','2':'3V3_CAM_FILTERED'},'Inductor_SMD:L_0805_2012Metric','Optional 3V3 camera filter: must validate flight regulator transient immunity',dnp=True)
c('C903','C','10uF local camera / DNP',200,111,{'1':'3V3_CAM_FILTERED','2':'GND'},'Capacitor_SMD:C_0603_1608Metric','3V3 camera option filter',dnp=True)
c('C904','C','100nF local camera / DNP',250,111,{'1':'3V3_CAM_FILTERED','2':'GND'},'Capacitor_SMD:C_0402_1005Metric','3V3 camera option bypass',dnp=True)
c('J902','PAD4','ANALOG VTX 4 pads',160,75,{'1':'+5V_VIDEO','2':'GND','3':'VTX_CVBS','4':'VTX_CTRL'},'DRAFT:VTX_4pads','FPV transmitter external, 5V boost load verification mandatory')
c('R901','R','0R VIDEO BYPASS',225,75,{'1':'PILOT_TO_OSD','2':'VTX_CVBS'},'Resistor_SMD:R_0402_1005Metric','No obsolete MAX7456; direct buffered video to VTX')
results.append(generate('09-analogue-video','the1darkj A7 - camera and VTX video bypass',[
 'Analogue FPV video is buffered in sheet 05; this sheet joins pilot output to VTX with an unpopulated 0R option if OSD returns.',
 'No onboard analogue OSD in the A7 base build. Reduces space, part-obsolescence and power. Video path to VTX stays active without AI.',
 'Rev A8 low-power option: R905=FIT and R906/FB903/C903/C904=DNP for default 5V; verify camera 3V3 spec before setting R905=DNP and the others FIT.',
 'NEVER fit both R905 and R906. A 3V3 camera can reduce camera watts but adds flight-rail load; verify regulator headroom and FPV noise.',
 'CVBS impedance, separation and terminations require powered validation. External video transmitter and camera power budget unapproved.']))
reset()
gnss={b:'GND' if Gpins[b]=='GND' else None for b in ball_order}
gnss.update({'B1':'+3V3_GPS','J4':'+3V3_GPS','G1':'FC_GPS_RX','H1':'FC_GPS_TX','B9':'GPS_RF_IN',
             'C4':'GPS_RESET_N','A5':'GND'})
c('U1101','MIA_M10Q','MIA-M10Q',160,158,gnss,'DRAFT:UBLOX_MIA-M10Q_LGA','Pin map from official ublox MIA-M10Q; BGA footprint not qualified')
c('FB1101','FB','GNSS VCC ferrite low DCR',72,92,{'1':'+3V3_FC','2':'+3V3_GPS'},'Inductor_SMD:L_0805_2012Metric','Ensure DC resistance <0.2 ohm as required by u-blox',dnp=False)
c('C1101','C','4.7uF GNSS decouple',105,92,{'1':'+3V3_GPS','2':'GND'},'Capacitor_SMD:C_0603_1608Metric')
c('C1102','C','100nF GNSS decouple',132,92,{'1':'+3V3_GPS','2':'GND'},'Capacitor_SMD:C_0402_1005Metric')
c('R1101','R','10k RESET_N pullup',225,95,{'1':'+3V3_GPS','2':'GPS_RESET_N'},'Resistor_SMD:R_0402_1005Metric')
c('R1102','R','0R GNSS RF serial',225,115,{'1':'GPS_RF_IN','2':'GPS_RF_COAX'},'Resistor_SMD:R_0402_1005Metric','RF line requires 50 ohm controlled impedance and antenna matching inspection')
c('J1101','UFL','GPS PASSIVE ANT',280,145,{'1':'GPS_RF_COAX','2':'GND','3':'GND'},'DRAFT:UFL_RF_COAX','Passive GPS antenna above canopy with correct ground plane')
results.append(generate('11-gnss','the1darkj A7 - integrated MIA-M10Q GNSS pin-level draft',[
 'MIA-M10Q 3.3 V, VCC=V_IO; VIO_SEL=OPEN; V_BCKP=OPEN (no backup), per u-blox reference documentation.',
 'RTC_O tied to GND; reserved balls deliberately unconnected. Passive GNSS antenna connected by short 50ohm coax.',
 'RF matching, crystal/options, LGA land pattern and reset IO must be reviewed against official vendor reference.',
 'Module is on AIO schematic, but native ERC, PCB routing and GPS RF performance are still UNTESTED.']))
reset()
c('J1201','PAD4_USB','USB POGO TEST',65,85,{'1':'USB_DP','2':'USB_DM','3':'GND','4':None},'DRAFT:USB_POGO_3P','No board-supplied VBUS; USB data only, with external battery/bench supply during programming')
c('J1202','PAD5','FLIGHT SWD 5 pads',160,85,{'1':'SWDIO','2':'SWCLK','3':'FC_NRST','4':'+3V3_FC','5':'GND'},'DRAFT:SWD_POGO_5P','+3V3 sense pad: do not drive from programming jig without reverse-current qualification')
results.append(generate('12-usb-swd','the1darkj A7 - USB and SWD manufacturing access',[
 'USB is exposed as short test pads only; no USB-C connector, VBUS path or onboard charging.',
 'Battery must power flight regulator during USB programming; VBUS detection and USB FS ESD protection need verification.',
 'SWDIO/SWCLK/RESET and VREF/GND pogo access for recovery, fly with pads insulated and battery polarity verified.']))
(P/'rev-a7-io-build.json').write_text(json.dumps({'subsections':results,'date':'2026-12-05','scope':'connected schematic subsections, not electrical or RF signoff'},indent=2)+'\n')
print(json.dumps(results,indent=2))
