#!/usr/bin/python3
"""Generate the connected A4 sensor subsection. No main-board routing is implied."""
from pathlib import Path
import json, uuid, re, csv, shutil, math

ROOT=Path(__file__).resolve().parent
BASE='whoop-aio-a4-sensors'
LIB='Whoop_Sensors'
U=lambda s:str(uuid.uuid5(uuid.NAMESPACE_URL,BASE+'/'+s))
Q=lambda s:json.dumps(str(s),ensure_ascii=False)
RID=U('root')

def symbol(name, pins, width=15.24):
    """pins are number,name,type,x,y,angle; coordinates in mm."""
    out=[f'(symbol {Q(name)} (pin_names (offset 0.508)) (in_bom yes) (on_board yes)',
         '(property "Reference" "U" (at 0 0 0) (effects (font (size 1.27 1.27))))',
         f'(property "Value" {Q(name)} (at 0 -2.54 0) (effects (font (size 1.27 1.27))))']
    ys=[p[4] for p in pins]
    out.append(f'(symbol {Q(name+"_0_1")} (rectangle (start {-width} {max(ys)+2.54}) (end {width} {min(ys)-2.54}) (stroke (width 0.254) (type default)) (fill (type background))))')
    out.append(f'(symbol {Q(name+"_1_1")}')
    for num,n,typ,x,y,a in pins:
        out.append(f'(pin {typ} line (at {x} {y} {a}) (length 5.08) (name {Q(n)} (effects (font (size 1.0 1.0)))) (number {Q(num)} (effects (font (size 1.0 1.0)))))')
    return '\n'.join(out)+'))'

def sides(items, width=15.24):
    a=[]
    split=(len(items)+1)//2
    for idx,(num,n,typ) in enumerate(items):
        side=idx//split; row=idx%split
        a.append((str(num),n,typ,(-1 if side==0 else 1)*(width+5.08), 2.54*(split-1)/2-row*2.54, 0 if side==0 else 180))
    # Every endpoint stays on a 1.27 mm grid.
    return a

pmw_items=[(2,'VDD','power_in'),(3,'VDDIO','power_in'),(4,'VREG','power_out'),(1,'GND1','power_in'),(21,'GND21','power_in'),(29,'EP_GND','power_in'),(7,'NRESET','input'),(19,'NCS','input'),(17,'SCLK','input'),(16,'MOSI','input'),(18,'MISO','tri_state'),(15,'MOTION_N','output'),(20,'LED_N','input')]
pmw_items += [(i,'NC','no_connect') for i in [5,6,8,9,10,11,12,13,14,22,23,24,25,26,27,28]]
tof_items=[(1,'AVDDVCSEL','power_in'),(11,'AVDD','power_in'),(2,'AVSSVCSEL','power_in'),(3,'GND','power_in'),(4,'GND2','power_in'),(6,'GND3','power_in'),(12,'GND4','power_in'),(5,'XSHUT','input'),(7,'GPIO1','open_collector'),(8,'DNC','no_connect'),(9,'SDA','bidirectional'),(10,'SCL','input')]
ldo_pins=[('1','IN','power_in',-12.7,5.08,0),('3','EN','input',-12.7,0,0),('2','GND','power_in',-12.7,-5.08,0),('5','OUT','power_out',12.7,5.08,180),('4','NC','no_connect',12.7,-5.08,180)]
host_items=[(1,'+3V3_FC','power_out'),(2,'GND','power_out'),(3,'SPI2_SCK','output'),(4,'SPI2_MOSI','output'),(5,'SPI2_MISO','input'),(6,'PMW_CS_N','output'),(7,'PMW_RESET_N','output'),(8,'PMW_MOTION_N','input'),(9,'I2C2_SCL','open_collector'),(10,'I2C2_SDA','bidirectional'),(11,'TOF_DOWN_XSHUT','open_collector'),(12,'TOF_FRONT_XSHUT','open_collector')]
head_items=[(1,'2V8','passive'),(2,'GND','passive'),(3,'SCL','passive'),(4,'SDA','passive'),(5,'GPIO1_NC','passive'),(6,'XSHUT','passive')]
pin_sets={'PMW3901MB_TXQT':sides(pmw_items),'VL53L1CXV0FY1':sides(tof_items),'TPS7A02_DBV':ldo_pins,'HOST_BOUNDARY':sides(host_items),'FRONT_PADS':sides(head_items,10.16)}
symbols={n:symbol(n,p,7.62 if n=='TPS7A02_DBV' else 10.16 if n=='FRONT_PADS' else 15.24) for n,p in pin_sets.items()}

def extract(lib,name):
    t=(Path('/usr/share/kicad/symbols')/(lib+'.kicad_sym')).read_text()
    start=t.index('(symbol '+Q(name)+'\n'); depth=0; string=False; esc=False
    for i in range(start,len(t)):
        c=t[i]
        if string:
            if esc:esc=False
            elif c=='\\':esc=True
            elif c=='"':string=False
        elif c=='"':string=True
        elif c=='(':depth+=1
        elif c==')':
            depth-=1
            if depth==0:return t[start:i+1]
    raise ValueError(name)

for name in ['R','C']:
    symbols[name]=extract('Device',name)
    pin_sets[name]=[(num,num,typ,float(x),float(y),int(a)) for typ,x,y,a,rest,num in re.findall(r'\(pin ([\w_]+) \w+\s+\(at ([\d.\-]+) ([\d.\-]+) ([\d.\-]+)\)(.*?)\(number "([^\"]+)"',symbols[name],re.S)]
symbols['PWR_FLAG']=extract('power','PWR_FLAG')
pin_sets['PWR_FLAG']=[('1','PWR_FLAG','power_out',0,0,90)]

comp={}
def add(ref,sym,value,x,y,nets,fp='',mpn='',dnp=False,board=True):
    comp[ref]=dict(sym=sym,value=value,x=x,y=y,nets={str(k):v for k,v in nets.items()},fp=fp,mpn=mpn,dnp=dnp,board=board)
add('IF1','HOST_BOUNDARY','FC interface — not a fitted part',50.8,60.96,{n:name for n,name,t in host_items},board=False)
add('U501','TPS7A02_DBV','TPS7A0220PDBVR',119.38,40.64,{1:'+3V3_FC',2:'GND',3:'+3V3_FC',4:None,5:'+2V0_FLOW'},'Package_TO_SOT_SMD:SOT-23-5','TPS7A0220PDBVR')
add('U502','TPS7A02_DBV','TPS7A0228PDBVR',264.16,40.64,{1:'+3V3_FC',2:'GND',3:'+3V3_FC',4:None,5:'+2V8_TOF'},'Package_TO_SOT_SMD:SOT-23-5','TPS7A0228PDBVR')
pmw_nets={i:None for i,n,t in pmw_items}
pmw_nets.update({1:'GND',2:'PMW_CORE',3:'+3V3_FC',4:'PMW_VREG',7:'PMW_RESET_N',15:'PMW_MOTION_N',16:'SPI2_MOSI',17:'SPI2_SCK',18:'SPI2_MISO',19:'PMW_CS_N',21:'GND',29:'GND'})
add('U503','PMW3901MB_TXQT','PMW3901MB-TXQT + L214-ZSZ',124.46,116.84,pmw_nets,'Whoop_Sensors:PMW3901MB_LGA28_EP_6x6mm','PMW3901MB-TXQT')
add('U504','VL53L1CXV0FY1','VL53L1CXV0FY/1',266.70,116.84,{1:'+2V8_TOF',11:'+2V8_TOF',2:'GND',3:'GND',4:'GND',6:'GND',12:'GND',5:'TOF_DOWN_XSHUT',7:None,8:None,9:'I2C2_SDA',10:'I2C2_SCL'},'Sensor_Distance:ST_VL53L1x','VL53L1CXV0FY/1')
add('J501','FRONT_PADS','Optional front head — no head in baseline',345.44,116.84,{1:'+2V8_TOF',2:'GND',3:'I2C2_SCL',4:'I2C2_SDA',5:None,6:'TOF_FRONT_XSHUT'},'Whoop_Sensors:Front_ToF_6_Pads')

def cap(ref,val,x,y,net,package='0603'):
    add(ref,'C',val,x,y,{1:net,2:'GND'},f'Capacitor_SMD:C_{package}_{"1608" if package=="0603" else "1005" if package=="0402" else "2012"}Metric')
def resistor(ref,val,x,y,a,b):add(ref,'R',val,x,y,{1:a,2:b},'Resistor_SMD:R_0402_1005Metric')
cap('C501','2.2uF / 10V',88.9,40.64,'+3V3_FC')
cap('C502','2.2uF / 10V',157.48,40.64,'+2V0_FLOW')
cap('C503','2.2uF / 10V',226.06,40.64,'+3V3_FC')
cap('C504','2.2uF / 10V',307.34,40.64,'+2V8_TOF')
resistor('R501','3R / 1%',83.82,111.76,'+2V0_FLOW','PMW_CORE')
cap('C505','22uF / 10V',35.56,106.68,'PMW_CORE','0805')
cap('C506','22uF / 10V',53.34,106.68,'PMW_CORE','0805')
cap('C507','100nF / 10V',71.12,134.62,'PMW_CORE','0402')
cap('C508','10uF / 10V',35.56,134.62,'+3V3_FC')
cap('C509','100nF / 10V',53.34,134.62,'+3V3_FC','0402')
cap('C510','4.7uF / 10V',35.56,162.56,'PMW_VREG')
cap('C511','100nF / 10V',53.34,162.56,'PMW_VREG','0402')
for ref,net,x in [('R502','SPI2_SCK',88.90),('R503','SPI2_MISO',116.84),('R504','PMW_RESET_N',144.78),('R505','PMW_CS_N',172.72)]:
    resistor(ref,'10k',x,165.10,'+3V3_FC',net)
for ref,net,x in [('R506','I2C2_SCL',226.06),('R507','I2C2_SDA',254.00)]:resistor(ref,'3.6k / initial',x,165.1,'+2V8_TOF',net)
for ref,net,x in [('R508','TOF_DOWN_XSHUT',292.10),('R509','TOF_FRONT_XSHUT',332.74)]:resistor(ref,'10k',x,165.1,'+2V8_TOF',net)
cap('C512','100nF / 10V',228.60,116.84,'+2V8_TOF','0402')
cap('C513','4.7uF / 10V',208.28,116.84,'+2V8_TOF')
add('#FLG501','PWR_FLAG','PWR_FLAG',88.90,144.78,{1:'PMW_CORE'},board=False)

out=[f'(kicad_sch (version 20250114) (generator "eeschema") (uuid {RID}) (paper "A3")',
 '(title_block (title "WHOOP AIO — lean flow and range subsection") (date "2026-12-04") (rev "A4/P1") (comment 1 "CONNECTED SUBSECTION; NOT A COMPLETE AIO; NOT RELEASED FOR FABRICATION"))', '(lib_symbols']
for n,s in symbols.items():out.append(s.replace('(symbol '+Q(n),'(symbol '+Q(LIB+':'+n),1))
out.append(')')
for ref,c in comp.items():
    x,y=c['x'],c['y']; n=c['sym']; sid=U(ref)
    bom=c['board'] and ref!='J501'
    out.append(f'(symbol (lib_id {Q(LIB+":"+n)}) (at {x} {y} 0) (unit 1) (in_bom {"yes" if bom else "no"}) (on_board {"yes" if c["board"] else "no"}) (dnp {"yes" if c["dnp"] else "no"}) (uuid {sid})')
    maxy=max(p[4] for p in pin_sets[n]); label_y=y-maxy-6.35
    for key,val,xx,yy,hide in [('Reference',ref,x,label_y,ref.startswith('#')),('Value',c['value'],x,label_y+2.54,ref.startswith('#')),('Footprint',c['fp'],x,y,True),('MPN',c['mpn'],x,y,True)]:
        align=''
        if n in ('R','C') and key in ('Reference','Value'):
            xx=x+3.81;yy=y+(-1.27 if key=='Reference' else 1.27);align='(justify left)'
        out.append(f'(property {Q(key)} {Q(val)} (at {xx} {yy} 0) (effects (font (size 1.0 1.0)) {align} {"(hide yes)" if hide else ""}))')
    for num,_,_,_,_,_ in pin_sets[n]:out.append(f'(pin {Q(num)} (uuid {U(ref+"/pin/"+num)}))')
    out.append(f'(instances (project {Q(BASE)} (path "/{RID}" (reference {Q(ref)}) (unit 1)))))')
    for num,pname,typ,px,py,a in pin_sets[n]:
        net=c['nets'][num]; sx,sy=x+px,y-py
        if net is None:
            if typ!='no_connect':out.append(f'(no_connect (at {sx} {sy}) (uuid {U(ref+"/nc/"+num)}))')
            continue
        dx,dy={0:(-5.08,0),90:(0,5.08),180:(5.08,0),270:(0,-5.08)}[a]
        ex,ey=sx+dx,sy+dy
        out.append(f'(wire (pts (xy {sx} {sy}) (xy {ex} {ey})) (stroke (width 0) (type default)) (uuid {U(ref+"/wire/"+num)}))')
        # Text extends away from the pin to keep it out of the symbol body.
        justify='right bottom' if dx<0 else 'left bottom'
        out.append(f'(label {Q(net)} (at {ex} {ey} 0) (effects (font (size 0.9 0.9)) (justify {justify})) (uuid {U(ref+"/label/"+num)}))')

notes=[
 'STATUS: Sensor circuit only. Main MCU, ESCs, radio, GPS, AI, video and main regulators are separate work.',
 'IF1 is a logical boundary, not a purchased connector. +3V3_FC is a regulated input from the main power design.',
 'PMW3901 pin map / support network: PixArt Rev1.40, 28 Jan2019, pp2,8,9-11. LED_N is unused; verify its required bias with PixArt before release.',
 'Flow optics: L214-ZSZ. Do not substitute the older LN03 lens. Validate solder process, optical alignment and unblocked underside view.',
 'U501 and U502 are always enabled from the FC supply. AI_EN must not interrupt these rails. No reverse-current protection is assumed.',
 'For U503 check both rail rise times and shutdown sequencing. PMW_CORE derives through R501; its power flag only describes that known path.',
 'U504 and the optional front head use a 2.8V I2C domain. MCU uses open-drain pins, with internal 3.3V pull-ups disabled.',
 'J501 pads: 1=2.8V, 2=GND, 3=SCL, 4=SDA, 5=unused GPIO1, 6=front XSHUT. Baseline contains no remote front head.',
 'On reset, assert both XSHUT lines low before I2C discovery. Bring up one sensor at a time and change its 7-bit address from0x29.',
 'Use ST 2V8 I/O initialization. Sensor DNC pin8 has no net. Unused GPIO1 remains open. Never fit duplicate harness bus pull-ups.',
 'Initial3.6k pull-ups assume a short bus; measure capacitance and rise time with the actual optional cable. Keep cables away from motor phase wires.',
 'Capacitor values are nominal. Exact passive MPNs, DC bias, body height and production optical assembly remain release gates.',
 'No claim of stock Betaflight PMW3901 support: driver, orientation, range scaling, timestamps, invalid-data handling and timing still require validation.',
 'Fit four copies of this subsection for four AIOs:4 flow sensors,4 lenses,4 downward ToFs; optional front heads remain0 by default.'
]
for i,t in enumerate(notes):out.append(f'(text {Q(t)} (at 20.32 {198.12+i*4.445} 0) (effects (font (size 1.1 1.1)) (justify left)) (uuid {U("note/"+str(i))}))')
out.append('(embedded_fonts no))')
(ROOT/(BASE+'.kicad_sch')).write_text('\n'.join(out)+'\n')
(ROOT/(LIB+'.kicad_sym')).write_text('(kicad_symbol_lib (version 20250114) (generator "kicad_symbol_editor")\n'+'\n'.join(symbols.values())+'\n)')
(ROOT/'sym-lib-table').write_text(f'(sym_lib_table (version 7) (lib (name {Q(LIB)}) (type "KiCad") (uri "${{KIPRJMOD}}/{LIB}.kicad_sym") (options "") (descr "A4 connected sensor subsection")))\n')
(ROOT/(BASE+'.kicad_pro')).write_text(json.dumps({'meta':{'filename':BASE+'.kicad_pro','version':1}},indent=2)+'\n')

# Footprint created from numeric manufacturer land pattern, not another board's artwork.
pretty=ROOT/(LIB+'.pretty');pretty.mkdir(exist_ok=True)
fp=['(footprint "PMW3901MB_LGA28_EP_6x6mm" (version 20260206) (generator "pcbnew") (layer "F.Cu") (attr smd)',
 '(descr "PMW3901MB-TXQT Rev1.40 Fig3; L214 optics; paste recipe and assembly process NOT released")',
 '(property "Reference" "REF**" (at 0 -3.8) (layer "F.SilkS") (effects (font (size 0.8 0.8) (thickness 0.12))))',
 '(property "Value" "PMW3901MB_TXQT" (at 0 3.8) (layer "F.Fab") (effects (font (size 0.8 0.8) (thickness 0.12))))',
 '(fp_rect (start -3 -3) (end 3 3) (stroke (width 0.1) (type solid)) (fill none) (layer "F.Fab"))',
 '(fp_rect (start -3.25 -3.25) (end 3.25 3.25) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd"))',
 '(fp_circle (center -3.4 -1.95) (end -3.25 -1.95) (stroke (width 0.1) (type solid)) (fill solid) (layer "F.SilkS"))']
for i in range(28):
    side,row=divmod(i,7);v=-1.95+row*.65
    x,y,w,h=[(-2.65,v,.70,.35),(v,2.65,.35,.70),(2.65,-v,.70,.35),(-v,-2.65,.35,.70)][side]
    fp.append(f'(pad "{i+1}" smd roundrect (at {x:.4f} {y:.4f}) (size {w} {h}) (layers "F.Cu" "F.Paste") (roundrect_rratio 0.25))')
    # Figure3 requires anisotropic expansion: 0.70x0.35 copper,0.75x0.45 mask.
    # KiCad's pad-level mask margin is scalar; separate mask polygons retain both dimensions.
    mw,mh=(.75,.45) if side in (0,2) else (.45,.75)
    radius=.1; points=[]
    for cx,cy,start in [(x+mw/2-radius,y+mh/2-radius,0),(x-mw/2+radius,y+mh/2-radius,90),(x-mw/2+radius,y-mh/2+radius,180),(x+mw/2-radius,y-mh/2+radius,270)]:
        for deg in range(start,start+91,15):
            a=math.radians(deg);points.append(f'(xy {cx+radius*math.cos(a):.5f} {cy+radius*math.sin(a):.5f})')
    fp.append('(fp_poly (pts '+' '.join(points)+') (stroke (width 0) (type solid)) (fill solid) (layer "F.Mask"))')
fp+=['(pad "29" smd rect (at 0 0) (size 2.4 1.9) (layers "F.Cu" "F.Mask") (solder_mask_margin 0))']
for x in [-.625,.625]:
    for y in [-.5,.5]:fp.append(f'(pad "" smd rect (at {x} {y}) (size .95 .70) (layers "F.Paste"))')
fp+=['(fp_circle (center -0.25 -0.382) (end 0.25 -0.382) (stroke (width 0.05) (type solid)) (fill none) (layer "F.Fab"))',')']
(pretty/'PMW3901MB_LGA28_EP_6x6mm.kicad_mod').write_text('\n'.join(fp)+'\n')
padfp=['(footprint "Front_ToF_6_Pads" (version 20260206) (generator "pcbnew") (layer "F.Cu") (attr smd exclude_from_bom exclude_from_pos_files)',
 '(property "Reference" "J501" (at 0 -1.3) (layer "F.Fab") (effects (font (size .7 .7) (thickness .1))))',
 '(property "Value" "FRONT_TOF" (at 0 1.3) (layer "F.Fab") (effects (font (size .7 .7) (thickness .1))))']
for i in range(6):padfp.append(f'(pad "{i+1}" smd roundrect (at {i-2.5} 0) (size .7 1.0) (layers "F.Cu" "F.Mask") (roundrect_rratio .2))')
padfp.append(')');(pretty/'Front_ToF_6_Pads.kicad_mod').write_text('\n'.join(padfp)+'\n')
vendor=ROOT/'vendor';vendor.mkdir(exist_ok=True)
fpt=[f'(fp_lib_table (version 7) (lib (name {Q(LIB)}) (type "KiCad") (uri "${{KIPRJMOD}}/{LIB}.pretty") (options "") (descr "Custom sensor land patterns"))']
used={c['fp'] for c in comp.values() if c['fp'] and not c['fp'].startswith(LIB+':')}
for f in sorted(used):
    lib,n=f.split(':');d=vendor/(lib+'.pretty');d.mkdir(exist_ok=True)
    shutil.copyfile(Path('/usr/share/kicad/footprints')/(lib+'.pretty')/(n+'.kicad_mod'),d/(n+'.kicad_mod'))
for lib in sorted({f.split(':')[0] for f in used}):fpt.append(f'(lib (name {Q(lib)}) (type "KiCad") (uri "${{KIPRJMOD}}/vendor/{lib}.pretty") (options "") (descr "KiCad upstream footprint snapshot"))')
fpt.append(')');(ROOT/'fp-lib-table').write_text('\n'.join(fpt)+'\n')
with (ROOT/'sensor-bom.csv').open('w',newline='') as f:
    w=csv.writer(f);w.writerow(['Reference','Value','MPN','Footprint','Qty per AIO','Qty for four','Release status'])
    for ref,c in comp.items():
        if not c['board'] or ref=='J501':continue
        w.writerow([ref,c['value'],c['mpn'],c['fp'],1,4,'Candidate, untested' if c['mpn'] else 'Exact passive MPN / effective capacitance open'])
    w.writerow(['LENS503','Matched optical assembly','L214-ZSZ','Mechanical assembly on U503',1,4,'Supplier / lens assembly process open'])
(ROOT/'expected-pin-nets.json').write_text(json.dumps({r:c['nets'] for r,c in comp.items() if c['board']},indent=2)+'\n')
print('Generated connected sensor circuit, local libraries, source reproducibility and BOM.')
