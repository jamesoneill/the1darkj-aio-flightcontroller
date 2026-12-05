#!/usr/bin/env python3
"""Generate native KiCad engineering subsections and verified pin/source tables.
These files are NOT a complete AIO or an approved fabrication release.
"""
from pathlib import Path
import csv,json,uuid,math
R=Path(__file__).resolve().parent
V=R/'native';V.mkdir(exist_ok=True)
def uid(x):return str(uuid.uuid5(uuid.NAMESPACE_URL,'whoop-aio-a4-vision/'+x))
def q(x):return json.dumps(str(x))
def dumpcsv(name,rows):
 with (R/name).open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

pin=[]
def assign(net,port,ball,af,domain,other,notes='',page='Table 18; Table 21'):
 pin.append(dict(net=net,mcu='STM32N657Z0H3Q',package='VFBGA142',ball=ball,gpio=port,function=other,alternate_function=af,io_domain=domain,proposed_voltage_V='3.3',source='S1 '+page,status='DATASHEET_PIN_VERIFIED; board implementation unvalidated',notes=notes))
for d,port,ball,domain,af in [(0,'PA9','P11','VDD','AF9'),(1,'PA10','R11','VDD','AF9'),(2,'PC8','A8','VDDIO4','AF9'),(3,'PC9','B8','VDDIO4','AF9'),(4,'PB0','C14','VDD','AF9'),(5,'PN9','G14','VDDIO3','AF10'),(6,'PB6','D15','VDD','AF9'),(7,'PB7','E12','VDD','AF9')]:
 assign('CAM_D'+str(d),port,ball,af,domain,'DCMIPP_D'+str(d),'D5 consumes XSPIM_P2_IO5: QUAD NOR ONLY.' if d==5 else '')
assign('CAM_PCLK','PA6','P13','AF9','VDD','DCMIPP_PIXCLK','Also BOOT1. Default-disabled external clock buffer and pulldown mandatory.')
assign('CAM_HSYNC','PF4','K1','AF9','VDD','DCMIPP_HSYNC','Route discrete sync as fallback; capture mode firmware not yet tested.')
assign('CAM_FID_OPTION','PF2','L1','GPIO','VDD','GPIO input','Optional TVP odd/even field indication for discrete-sync acquisition; timing still unvalidated.')
assign('CAM_VSYNC','PB4','L14','AF9','VDD','DCMIPP_VSYNC','Consumes NJTRST; use two-wire SWD, not full JTAG.')
for net,port,ball,func in [('FLASH_nCS','PN1','D14','XSPIM_P2_NCS1'),('FLASH_CLK','PN6','G15','XSPIM_P2_CLK'),('FLASH_IO0','PN2','H15','XSPIM_P2_IO0'),('FLASH_IO1','PN3','K15','XSPIM_P2_IO1'),('FLASH_IO2','PN4','E14','XSPIM_P2_IO2'),('FLASH_IO3','PN5','F15','XSPIM_P2_IO3')]:
 assign(net,port,ball,'AF9','VDDIO3',func,'XSPI1 mapped to port 2. BootROM uses single SPI; runtime quad after FSBL.')
assign('DEC_SCL','PC10','A9','AF11','VDDIO4','I2C4_SCL','Dedicated decoder bus; keep idle until reset timing complete.')
assign('DEC_SDA','PC11','B9','AF11','VDDIO4','I2C4_SDA')
assign('AI_UART_TX','PA0','R14','AF8','VDD','UART4_TX','To FC RX through power-off isolation; interface circuit still open.')
assign('AI_UART_RX','PA1','P14','AF8','VDD','UART4_RX','From FC TX through power-off isolation; interface circuit still open.')
assign('DEC_RESET_N','PE0','A14','GPIO','VDD','GPIO output','10k pulldown. Wait >=20 ms from decoder rails active, >=500 ns reset pulse, >=200 us before I2C.')
assign('DEC_PDN','PE1','B14','GPIO','VDD','GPIO output','10k pullup to decoder 3V3 rail. PDN=0 AND RESET_N=0 is RESERVED, not a valid shutdown state.')
assign('AI_TAP_DISABLE','PE2','B15','GPIO','VDD','GPIO output','100k pullup to 3V3_AI_AUX; high disconnects AI-only analog path.')
assign('CAM_CLK_DISABLE','PE3','C15','GPIO','VDD','GPIO output','10k pullup to 3V3_AI_MAIN. High isolates PA6 until post-boot configuration.')
assign('SWDIO','PA13','R9','AF0','VDD','SWDIO','Debug probe must not backpower AI-off domain.')
assign('SWCLK','PA14','R8','AF0','VDD','SWCLK','Debug probe must not backpower AI-off domain.')
assign('SWO_OPTION','PB5','M15','AF0','VDD','JTDO/TRACESWO','Optional pad only.')
for net,ball,func in [('AI_PWR_ON','D2','PWR_ON'),('N6_RESET_N','C2','NRST'),('BOOT0','B2','BOOT0')]:
 assign(net,'dedicated',ball,'fixed','VDD',func,'PWR_ON drives a sequencer request, not a battery net.' if func=='PWR_ON' else '')
assert len({x['ball'] for x in pin})==len(pin)
dumpcsv('n6-pin-allocation.csv',pin)

rails=[]
def rail(name,balls,net,seq,dec,notes=''):
 for b in balls.split():rails.append(dict(ball=b,pin_name=name,proposed_net=net,sequence_group=seq,decoupling=dec,source='S1 Table18; S2 sections3.5-3.9',status='PIN_VERIFIED; power tree integration OPEN',notes=notes))
rail('VDD','F12 G12 H12','3V3_AI_MAIN','MAIN','100nF at each ball')
rail('VBAT','D1','3V3_AI_MAIN','MAIN','100nF unless tied directly to VDD','No independent backup cell in baseline.')
rail('VDDA18AON','E4','1V8_AI_AON','MAIN','100nF','Track VDD sequencing: <=250us threshold delay; must not exceed VDD+50mV above 0.6V.')
rail('PDR_ON','A1','1V8_AI_AON','MAIN','direct tie','Not a GPIO. ST requires tie to VDDA18AON.')
rail('VDDIO3','K12 L12','3V3_AI_AUX','AUX','100nF at each ball','Port N includes FLASH and camera D5; must remain 3.3V for this unshifted decoder bus.')
rail('VDDIO4','D8','3V3_AI_AUX','AUX','100nF','PC8/9 camera and PC10/11 I2C4.')
rail('VDDSMPS','J1 J2 J3','1V8_AI_AUX','AUX','2x10uF + 2x1uF + 2x100nF','Internal SMPS selected provisionally, input not directly connected to 1S.')
rail('VDDA18PMU','F1','1V8_AI_QUIET','AUX','100nF','Filtering and noise qualification open.')
rail('VDDA18PLL','K4','1V8_AI_QUIET','AUX','100nF')
rail('VDDA18ADC','R3','1V8_AI_QUIET','AUX','100nF','Unused-domain treatment must follow S2.')
rail('VDDA18USB','D4','1V8_AI_QUIET','AUX','100nF','USB not used in baseline; final unused-domain review open.')
rail('VDD33USB','B6','3V3_AI_AUX','AUX','1uF','USB not used in baseline; final unused-domain review open.')
rail('VDDA18CSI','R7','1V8_AI_QUIET','AUX','100nF','CSI unused; connect per ST unused-domain rules.')
rail('VDDCSI','P8','N6_VDDCORE','AUX','1uF','CSI unused; S2 usually connects to VDDCORE.')
rail('VDDCORE','M5 M6 M7 M8 M9','N6_VDDCORE','AUX','1uF at each ball plus SMPS bulk','Internal SMPS output 0.81/0.89V controlled by MCU.')
rail('VLXSMPS','H1 H2 H3','N6_SMPS_SW','AUX','1uH output inductor; 2ohm + 2.2nF snubber; 4x15uF core bulk','Power loop must follow S2 layout; not implemented in native subsection.')
rail('VFBSMPS','F3','N6_VDDCORE','AUX','Kelvin feedback per ST','Do not tie to battery.')
rail('V08CAP','E1','N6_V08CAP','INTERNAL','4.7uF','Internal regulator output; no external loads.')
rail('VREF+','P2','1V8_AI_QUIET','AUX','1uF + 100nF','ADC unused; confirm final VREF policy.')
for n,b in [('VREF-','R2'),('VSSA','P3'),('VSSAON','F4'),('VSSAPMU','F2'),('VSSSMPS','G1 G2 G3'),('VSS','A15 D9 J12 M4 M10 M12 R1 R15')]:rail(n,b,'GND','GROUND','direct to plane')
dumpcsv('n6-power-ball-review.csv',rails)

# Simple self-contained symbol generation. Names, pin numbers and types are explicitly reviewed in source register.
symbols={}
def box(name,left,right,width=15.24):
 n=max(len(left),len(right));top=(n-1)*1.27+2.54;bottom=-top
 a=[f'(symbol {q(name)} (pin_names (offset 0.508)) (in_bom yes) (on_board yes)',f'(property "Reference" "U" (at 0 {top+3.81} 0) (effects (font (size 1.27 1.27))))',f'(property "Value" {q(name)} (at 0 {top+1.27} 0) (effects (font (size 1.27 1.27))))',f'(symbol {q(name+"_0_1")} (rectangle (start {-width} {top}) (end {width} {bottom}) (stroke (width 0.254) (type default)) (fill (type background))))',f'(symbol {q(name+"_1_1")}']
 pins=[]
 for side,items in [('L',left),('R',right)]:
  for i,(num,pname,typ) in enumerate(items):
   x=-(width+2.54) if side=='L' else width+2.54;y=(n-1)*1.27-i*2.54;ang=0 if side=='L' else 180
   a.append(f'(pin {typ} line (at {x} {y} {ang}) (length 2.54) (name {q(pname)} (effects (font (size 1.0 1.0)))) (number {q(num)} (effects (font (size 1.0 1.0)))))')
   pins.append((str(num),x,y,ang,typ))
 a.append('))');symbols[name]=('\n'.join(a),pins)
box('TVP5150AM1PBS',[(1,'AIP1A','input'),(2,'AIP1B','input'),(5,'XTAL1','input'),(6,'XTAL2','output'),(8,'RESETB','input'),(28,'PDN','input'),(21,'SCL','bidirectional'),(22,'SDA','bidirectional'),(4,'PLL_AVDD','power_in'),(32,'CH_AVDD','power_in'),(20,'DVDD','power_in'),(10,'IO_DVDD','power_in'),(3,'PLL_AGND','power_in'),(7,'AGND','power_in'),(19,'DGND','power_in'),(31,'CH_AGND','power_in')],[(18,'YOUT0','output'),(17,'YOUT1','output'),(16,'YOUT2','output'),(15,'YOUT3','output'),(14,'YOUT4','output'),(13,'YOUT5','output'),(12,'YOUT6','output'),(11,'YOUT7/I2CSEL','bidirectional'),(9,'SCLK','output'),(25,'HSYNC','output'),(24,'VSYNC','output'),(23,'FID','output'),(26,'AVID','output'),(27,'INTREQ','output'),(29,'REFP','passive'),(30,'REFM','passive')],17.78)
box('THS7314D',[(1,'CH1_IN','input'),(2,'CH2_IN','input'),(3,'CH3_IN','input'),(4,'VS+','power_in')],[(8,'CH1_OUT','output'),(7,'CH2_OUT','output'),(6,'CH3_OUT','output'),(5,'GND','power_in')])
box('TMUX1072RUT',[(11,'COM1','passive'),(7,'COM2','passive'),(1,'SEL1','input'),(5,'SEL2','input'),(6,'OE_N','input'),(9,'VCC','power_in')],[(10,'NC1','passive'),(2,'NO1','passive'),(8,'NC2','passive'),(4,'NO2','passive'),(12,'FAULT_N','open_collector'),(3,'GND','power_in')])
box('SN74LVC1G125DCK',[(2,'A','input'),(1,'OE_N','input'),(5,'VCC','power_in')],[(4,'Y','tri_state'),(3,'GND','power_in')],10.16)
box('TPS62823DLC',[(7,'VIN','power_in'),(1,'EN','input'),(3,'AGND','power_in'),(5,'PGND','power_in')],[(6,'SW','power_out'),(2,'FB','input'),(8,'PG','open_collector'),(4,'NC','no_connect')])
box('W25Q256JV_WSON8',[(1,'CS_N','input'),(6,'CLK','input'),(5,'IO0','bidirectional'),(2,'IO1','bidirectional')],[(3,'IO2','bidirectional'),(7,'IO3','bidirectional'),(8,'VCC','power_in'),(4,'GND','power_in')])
# Two-pin passive symbols preserve pin numbering 1/2; external orderable footprint open for crystal.
for typ,shape in [('R','R'),('C','C'),('L','L'),('Crystal','Y')]:
 box(typ,[(1,'1','passive')],[(2,'2','passive')],2.54)

connections=[];bom=[]
def make_sheet(base,title,components,notes,powerflags):
 rid=uid(base);used={c['lib'] for c in components}
 out=[f'(kicad_sch (version 20250114) (generator "eeschema") (uuid {rid}) (paper "A2")',f'(title_block (title {q(title)}) (date "2026-12-04") (rev "A4-DRAFT") (comment 1 "ENGINEERING SUBSECTION ONLY - NOT FABRICATION RELEASE") (comment 2 "Source-checked pins; external N6/rail sequencer and full PCB integration remain open."))','(lib_symbols']
 for name in sorted(used):out.append(symbols[name][0].replace('(symbol '+q(name),'(symbol '+q('WhoopVision:'+name),1))
 out.append(')')
 for c in components:
  ref=c['ref'];x=round(round(c['x']/1.27)*1.27,4);y=round(round(c['y']/1.27)*1.27,4);name=c['lib'];nets={str(k):v for k,v in c['nets'].items()};s,pins=symbols[name]
  out.append(f'(symbol (lib_id {q("WhoopVision:"+name)}) (at {x} {y} 0) (unit 1) (in_bom yes) (on_board yes) (dnp no) (uuid {uid(base+ref)}))'[:-1])
  for f,val,yy,h in [('Reference',ref,y-((max(len(pins)//2,1)-1)*1.27+7),False),('Value',c['value'],y-((max(len(pins)//2,1)-1)*1.27+4.5),False),('Footprint',c.get('fp',''),y,True),('Datasheet',c.get('url',''),y,True)]:
   out.append(f'(property {q(f)} {q(val)} (at {x} {yy} 0) (effects (font (size {1.2 if not h else 1} {1.2 if not h else 1})) {"(hide yes)" if h else ""}))')
  for num,px,py,ang,typ in pins:out.append(f'(pin {q(num)} (uuid {uid(base+ref+num)}))')
  out.append(f'(instances (project {q(base)} (path "/{rid}" (reference {q(ref)}) (unit 1)))))')
  for num,px,py,ang,typ in pins:
   sx,sy=round(x+px,4),round(y-py,4);net=nets.get(num)
   if net is None:
    if typ!='no_connect':out.append(f'(no_connect (at {sx} {sy}) (uuid {uid(base+ref+num+"nc")}))')
    continue
   ex=round(sx+(-5.08 if ang==0 else 5.08),4)
   out.append(f'(wire (pts (xy {sx} {sy}) (xy {ex} {sy})) (stroke (width 0) (type default)) (uuid {uid(base+ref+num+"w")}))')
   # left nets extend left; right nets extend right to keep names clear of symbols.
   out.append(f'(label {q(net)} (at {ex} {sy} 0) (effects (font (size 1.0 1.0)) (justify {"right" if ang==0 else "left"} bottom)) (uuid {uid(base+ref+num+"l")}))')
   connections.append(dict(sheet=base,reference=ref,mpn_or_value=c['value'],pin=num,net=net,source=c.get('source',''),status=c.get('status','DRAFT; not hardware tested')))
  bom.append(dict(sheet=base,reference=ref,quantity_per_aio=1,quantity_four_aio=4,mpn_or_value=c['value'],footprint=c.get('fp',''),status=c.get('status','DRAFT; not hardware tested'),source=c.get('source','')))
 for i,n in enumerate(notes):out.append(f'(text {q(n)} (at 20 {330+i*5.2} 0) (effects (font (size 1.25 1.25)) (justify left)) (uuid {uid(base+"note"+str(i))}))')
 out.append('(embedded_fonts no))')
 (V/(base+'.kicad_sch')).write_text('\n'.join(out)+'\n')
 (V/(base+'.kicad_pro')).write_text(json.dumps({'meta':{'filename':base+'.kicad_pro','version':1}},indent=2))

def c(ref,lib,value,x,y,nets,fp='',source='',status='PIN/REFERENCE-CIRCUIT CHECKED; layout and bench validation open',url=''):
 return dict(ref=ref,lib=lib,value=value,x=x,y=y,nets=nets,fp=fp,source=source,status=status,url=url)
D='https://www.ti.com/lit/ds/symlink/'
C=[]
C.append(c('U301','THS7314D','THS7314D',85,55,{1:'TAP_PILOT_IN',2:'TAP_AI_IN',3:'GND',4:'3V3_VIDEO',5:'GND',6:None,7:'AI_BUFFER_OUT',8:'PILOT_BUFFER_OUT'},'Package_SO:SOIC-8_3.9x4.9mm_P1.27mm','S5 pp3-4,13-14',url=D+'ths7314.pdf'))
C.append(c('U302','TMUX1072RUT','TMUX1072RUTR',225,60,{11:'AI_BUFFER_SOURCE',10:'AI_CVBS_CONNECTED',2:None,7:None,8:None,4:None,1:'GND',5:'GND',6:'AI_TAP_DISABLE',9:'3V3_AI_AUX',12:None,3:'GND'},'', 'S6 pp3,15-16','PIN CHECKED; RUT land pattern not yet committed',D+'tmux1072.pdf'))
C.append(c('U303','TVP5150AM1PBS','TVP5150AM1IPBS',420,125,{1:'DEC_AIP1A',2:'DEC_AIP1B',3:'GND',4:'1V8_DEC_PLL',5:'DEC_XTAL1',6:'DEC_XTAL2',7:'GND',8:'DEC_RESET_N',9:'DEC_SCLK',10:'3V3_AI_AUX',11:'CAM_D7',12:'CAM_D6',13:'CAM_D5',14:'CAM_D4',15:'CAM_D3',16:'CAM_D2',17:'CAM_D1',18:'CAM_D0',19:'GND',20:'1V8_AI_AUX',21:'DEC_SCL',22:'DEC_SDA',23:'CAM_FID_OPTION',24:'CAM_VSYNC',25:'CAM_HSYNC',26:None,27:'DEC_INT_DISABLED',28:'DEC_PDN',29:'DEC_REFP',30:'DEC_REFM',31:'GND',32:'1V8_DEC_ANA'},'Package_QFP:TQFP-32_5x5mm_P0.5mm','S4 pp7-9,24-26,74-75,80',url=D+'tvp5150am1.pdf'))
C.append(c('U304','SN74LVC1G125DCK','SN74LVC1G125DCKR',225,130,{1:'CAM_CLK_DISABLE',2:'DEC_SCLK',3:'GND',4:'CAM_PCLK',5:'3V3_AI_MAIN'},'Package_TO_SOT_SMD:SOT-353_SC-70-5','S7 pp1,3',url=D+'sn74lvc1g125.pdf'))
# Passives laid out as functional rows; the same named labels are real KiCad nets.
passives=[
('R301','R','75R 1%', 'CAM_CVBS','GND'),('C301','C','100nF','CAM_CVBS','TAP_PILOT_IN'),('C302','C','100nF','CAM_CVBS','TAP_AI_IN'),
('R302','R','75R 1%','PILOT_BUFFER_OUT','PILOT_TO_OSD'),('R303','R','75R 1%','PILOT_TO_OSD','GND'),('R304','R','75R 1%','AI_BUFFER_OUT','AI_BUFFER_SOURCE'),
('R305','R','37.4R 1%','AI_CVBS_CONNECTED','AI_CVBS_DIV'),('R306','R','37.4R 1%','AI_CVBS_DIV','GND'),('C303','C','100nF','AI_CVBS_DIV','DEC_AIP1A'),
('C304','C','100nF','DEC_AIP1B','GND'),('R307','R','100k','AI_TAP_DISABLE','3V3_AI_AUX'),('R308','R','10k','CAM_CLK_DISABLE','3V3_AI_MAIN'),
('R309','R','10k BOOT1','CAM_PCLK','GND'),('R310','R','10k','DEC_RESET_N','GND'),('R311','R','10k','DEC_PDN','3V3_AI_AUX'),
('R312','R','2.2k','DEC_SCL','3V3_AI_AUX'),('R313','R','2.2k','DEC_SDA','3V3_AI_AUX'),('R314','R','10k I2C=0x5C','CAM_D7','GND'),
('R315','R','10k','DEC_INT_DISABLED','GND'),('C305','C','1uF','DEC_REFP','GND'),('C306','C','1uF','DEC_REFM','GND'),
('C307','C','1uF','DEC_REFP','DEC_REFM'),('C308','C','100nF','3V3_AI_AUX','GND'),('C309','C','100nF','1V8_AI_AUX','GND'),
('C310','C','100nF','1V8_DEC_PLL','GND'),('C311','C','100nF','1V8_DEC_ANA','GND'),('C312','C','100nF','3V3_VIDEO','GND'),
('C313','C','100nF','3V3_AI_MAIN','GND'),('C314','C','100nF','3V3_AI_AUX','GND'),('R316','R','0R / filter option','1V8_AI_AUX','1V8_DEC_PLL'),
('R317','R','0R / filter option','1V8_AI_AUX','1V8_DEC_ANA'),('C315','C','10uF','3V3_VIDEO','GND'),('C316','C','1uF','1V8_DEC_PLL','GND'),
('C317','C','1uF','1V8_DEC_ANA','GND'),('Y301','Crystal','14.31818MHz TOTAL +/-50ppm','DEC_XTAL1','DEC_XTAL2'),('R318','R','100k','DEC_XTAL1','DEC_XTAL2'),
('C318','C','LOAD_C1 TBD','DEC_XTAL1','GND'),('C319','C','LOAD_C2 TBD','DEC_XTAL2','GND')]
for i,(ref,lib,value,n1,n2) in enumerate(passives):
 col=i%6;row=i//6;x=48+col*91;y=187+row*19
 fp={'R':'Resistor_SMD:R_0402_1005Metric','C':'Capacitor_SMD:C_0402_1005Metric'}.get(lib,'')
 if ref=='C315': fp='Capacitor_SMD:C_0603_1608Metric'
 status='PROVISIONAL passive value; exact MPN/DC-bias/derating review open'
 if ref in ('Y301','C318','C319'):status='OPEN: exact crystal/load capacitor selection and oscillator margin required'
 C.append(c(ref,lib,value,x,y,{1:n1,2:n2},fp,'S4/S5/S6/S7; review notes',status))
make_sheet('vision-capture','Shared camera capture and AI-off isolation',C,[
'All blocks belong on the MAIN AIO. N6 processor pins are in n6-pin-allocation.csv; N6 itself is intentionally absent pending full power/clock design.',
'CAM_CVBS: ONE 75R termination at R301. Camera must be a normal 75R source. U301 remains powered whenever pilot camera/video is on.',
'PILOT_TO_OSD: local 75R termination R303 is already provided. Do not duplicate it in the OSD sheet. OSD input AC coupling is outside this subsection.',
'AI input: U301 gain 2; 75R source + TMUX Ron + 37.4R + 37.4R attenuate nominal 1Vpp camera input to about 0.48Vpp at decoder.',
'TMUX is powered only by AI auxiliary 3V3. High OE disconnects AI tap. Powered-off I/O protection prevents live pilot-video drive into an unpowered decoder.',
'PA6 is BOOT1. CAM_CLK_DISABLE must remain HIGH during every N6 boot/reset; R309 straps PA6 low while U304 is disabled. Gate timing needs hardware validation.',
'Decoder reset: PDN=HIGH, RESET_N=LOW; wait >=20ms from valid rails, pulse >=500ns, then >=200us before I2C. No I2C transitions during reset.',
'Clock crystal and loads are OPEN. R316/R317 are filter tuning positions; 1V8 noise, reset behaviour, and PAL/NTSC interlaced capture still require bench validation.',
'Supplies are external to this subsection. No N6 rail-sequencing circuit, FC UART isolation or complete AIO ERC/DRC sign-off is implied.'
],[])

P=[c('U320','TPS62823DLC','TPS62823DLCR',100,65,{1:'AI_AUX_ENABLE_FROM_SEQUENCER',2:'AI_1V8_FB',3:'GND',4:None,5:'GND',6:'AI_1V8_SW',7:'VBAT_FILTERED',8:'AI_1V8_PG'},'Package_SON:Texas_VSON-HR-8_1.5x2mm_P0.5mm','S8 pp3,10-13','REFERENCE BUCK ONLY; sequencer and load validation OPEN',D+'tps62823.pdf'),c('U321','W25Q256JV_WSON8','W25Q256JVEIQ PROTOTYPE ONLY',350,65,{1:'FLASH_nCS',2:'FLASH_IO1',3:'FLASH_IO2',4:'GND',5:'FLASH_IO0',6:'FLASH_CLK',7:'FLASH_IO3',8:'3V3_AI_AUX'},'','S9 pp6,39,92; S10 lifecycle','ELECTRICAL CANDIDATE; NRND found; production substitution OPEN','https://www.winbond.com/resource-files/W25Q256JV%20SPI%20RevR%2005042026%20Plus.pdf')]
ps=[('L320','L','470nH TFM201610ALM-R47MTAA','AI_1V8_SW','1V8_AI_AUX'),('C320','C','4.7uF 6.3V X7R','VBAT_FILTERED','GND'),('C321','C','10uF 10V X7R','1V8_AI_AUX','GND'),('C322','C','10uF 10V X7R','1V8_AI_AUX','GND'),('R320','R','200k 0.1%','1V8_AI_AUX','AI_1V8_FB'),('R321','R','100k 0.1%','AI_1V8_FB','GND'),('C323','C','120pF C0G','1V8_AI_AUX','AI_1V8_FB'),('R322','R','100k','AI_1V8_PG','3V3_AI_MAIN'),('R323','R','470k','AI_AUX_ENABLE_FROM_SEQUENCER','GND'),('C324','C','100nF','3V3_AI_AUX','GND'),('C325','C','1uF','3V3_AI_AUX','GND'),('R324','R','10k','FLASH_nCS','3V3_AI_AUX'),('R325','R','10k','FLASH_IO2','3V3_AI_AUX'),('R326','R','10k','FLASH_IO3','3V3_AI_AUX')]
for i,(ref,lib,value,n1,n2) in enumerate(ps):
 P.append(c(ref,lib,value,60+(i%4)*137,150+(i//4)*30,{1:n1,2:n2},'','S8 pp10-13 / S9','PROVISIONAL value and footprint; specific MPNs listed in BOM notes'))
make_sheet('vision-power-memory','1S-compatible auxiliary buck and quad boot memory',P,[
'This is an engineering power/memory SUBSECTION. It does not contain the N6 processor, its internal-SMPS passives, MAIN/AON supply pair or rail sequencer.',
'TPS62823 input range is 2.4-5.5V; this branch can run from 1S without boosting to 5V. Respect cell cutoff and motor transient suppression.',
'R320/R321 set nominal 1.8V from 0.6V feedback reference. Use 0.1% resistors and qualify delivered rail at package balls.',
'470nH / 2x10uF / 120pF follows TI guidance. Total distributed N6/decoder capacitance and load steps still require stability/transient checks.',
'AI_AUX_ENABLE_FROM_SEQUENCER is NOT a completed sequencer. MAIN must remain valid until all AUX rails actively discharge below 0.6V.',
'Prototype memory is W25Q256JVEIQ, verified 32MiB/3.3V/quad/legacy 0x0B support. Manufacturer currently marks IQ NRND: production BOM substitution remains OPEN.',
'Startup FSBL must be below 16MiB and use legacy 24-bit read. Use dedicated 4-byte quad-read opcodes for upper addresses; do not leave NOR in global 4-byte or QPI mode across reset.',
'No optional PSRAM footprint is committed. Octal memory on this package collides with camera D5/PN9. Flash programmer/loader and repeated warm-reset tests are required.'
],[])

dumpcsv('vision-connection-table.csv',connections);dumpcsv('vision-bom.csv',bom)
# Local symbols are exact snapshots generated above. No inherited external libraries are required to open the schematic.
(V/'WhoopVision.kicad_sym').write_text('(kicad_symbol_lib (version 20250114) (generator "kicad_symbol_editor")\n'+'\n'.join(v[0] for v in symbols.values())+'\n)\n')
(V/'sym-lib-table').write_text('(sym_lib_table (version 7) (lib (name "WhoopVision") (type "KiCad") (uri "${KIPRJMOD}/WhoopVision.kicad_sym") (options "") (descr "Source-checked A4 engineering symbols")))\n')
print(f'{len(pin)} N6 signal allocations, {len(rails)} supply/system balls, {len(bom)} subsection components generated.')
