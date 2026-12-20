#!/usr/bin/env python3
"""Generate actual KiCad VFBGA142 processor breakout with audited ball assignments.

This is a source-verified *subschematic*, NOT a functioning STM32N6 power
sequencer or an approved manufacturable board. Do not use synthetic ERC as
substitute for native KiCad ERC/DRC.
"""
from __future__ import annotations
import json, uuid, csv
from pathlib import Path
from n657_bga_data import BALLS, NETS, FIXED, FUNC, DATASHEET

OUT = Path(__file__).resolve().parent / "revb0"
OUT.mkdir(exist_ok=True)
NAME='STM32N657Z0H3Q'
LIB='the1darkj-RevB0-AI'
U=lambda text:str(uuid.uuid5(uuid.NAMESPACE_URL,'the1darkj/revb0/n657/'+text))
Q=lambda s:json.dumps(str(s),ensure_ascii=False)

# Built-in A2 documentation for multiple small decouplers (off-chip VRM still
# requires a separate engineered enable/discharge/sequencing sheet).
PASSIVES = []
def part(ref,value,net1,net2,fp):
    PASSIVES.append((ref,value,net1,net2,fp))
part('L1301','1uH / DRAFT: ST internal SMPS', 'AI_SMPS_SW','AI_CORE','DRAFT:SMPS_L_1uH')
part('FB1301','EMI bead (PMU)', '1V8_AI_AUX','AI_1V8_PMU_FILTERED','DRAFT:RF_BEAD')
part('FB1302','EMI bead (analogue 1V8)', '1V8_AI_AUX','AI_1V8_ANALOG','DRAFT:RF_BEAD')
for idx in range(4):
    part(f'C{1301+idx}','15uF / AI_CORE / X5R', 'AI_CORE','GND','Capacitor_SMD:C_0805_2012Metric')
part('C1305','4.7uF / V08CAP / 10V','AI_V08CAP','GND','Capacitor_SMD:C_0603_1608Metric')
for idx in range(6):
    part(f'C{1306+idx}','100nF / AI_MAIN', '3V3_AI_MAIN','GND','Capacitor_SMD:C_0402_1005Metric')
for idx in range(3):
    part(f'C{1312+idx}','100nF / AI_1V8', '1V8_AI_AUX','GND','Capacitor_SMD:C_0402_1005Metric')
for idx in range(2):
    part(f'C{1315+idx}','100nF / AI_1V8_AON', '1V8_AI_AON','GND','Capacitor_SMD:C_0402_1005Metric')
part('C1317','100nF / N6 XSPI3 3V3', '3V3_AI_AUX','GND','Capacitor_SMD:C_0402_1005Metric')
part('C1318','10uF / AI_MAIN','3V3_AI_MAIN','GND','Capacitor_SMD:C_0603_1608Metric')
part('C1319','10uF / 1V8_AI_AUX','1V8_AI_AUX','GND','Capacitor_SMD:C_0603_1608Metric')
part('C1320','100nF / AI_VDDIO3','3V3_AI_AUX','GND','Capacitor_SMD:C_0402_1005Metric')
part('C1321','100nF / filtered analogue','AI_1V8_ANALOG','GND','Capacitor_SMD:C_0402_1005Metric')
# AN5967 Rev 4 Table 4: local SMPS input caps plus filtered PMU decoupling.
# Footprint/value candidates only; DC-bias, ESR, layout and regulator capacity unqualified.
for idx in range(2):
    part(f'C{1322+idx}','10uF / VDDSMPS / X5R','AI_1V8_SMPS_INPUT','GND','Capacitor_SMD:C_0603_1608Metric')
    part(f'C{1324+idx}','1uF / VDDSMPS / X5R','AI_1V8_SMPS_INPUT','GND','Capacitor_SMD:C_0402_1005Metric')
    part(f'C{1326+idx}','100nF / VDDSMPS / X5R','AI_1V8_SMPS_INPUT','GND','Capacitor_SMD:C_0402_1005Metric')
part('C1328','100nF / VDDA18PMU','AI_1V8_PMU_FILTERED','GND','Capacitor_SMD:C_0402_1005Metric')
# AN5967 Table 6: one local 1uF per VDDCORE ball, distinct from 4x15uF bulk.
for idx in range(5):
    part(f'C{1329+idx}','1uF / VDDCORE / X5R 6.3V', 'AI_CORE','GND','Capacitor_SMD:C_0402_1005Metric')
# AN5967 Rev 7 section 10: BOOT0=0 selects flash boot when BOOT1=0.
# Bias only: PA6/BOOT1 camera-clock reuse and ROM/OTP boot mapping remain open.
part('R1301','10k 1% / BOOT0 default low','AI_BOOT0','GND','Resistor_SMD:R_0402_1005Metric')
MPNS={f'C{i}':'CL05A105MQ5NNNC' for i in range(1329,1334)}
MPNS['R1301']='RC0402FR-0710KL'
assert len({p[0] for p in PASSIVES}) == len(PASSIVES)

# Exact manufacturer ball numbering - local two-column KiCad symbol.
keys=list(BALLS)
N=(len(keys)+1)//2
# All electrical contact points on the KiCad 50 mil grid.
X=26.67
TOP=88.9
symbol=[f'(symbol {Q(LIB+":"+NAME)} (pin_names (offset 0.508)) (in_bom yes) (on_board yes)',
        f'(property "Reference" "U" (at 0 98 0) (effects (font (size 1.27 1.27))))',
        f'(property "Value" {Q(NAME)} (at 0 95 0) (effects (font (size 1.27 1.27))))',
        f'(symbol {Q(NAME+"_0_1")} (rectangle (start -26.67 92) (end 26.67 -92) (stroke (width 0.254) (type default)) (fill (type background))))',
        f'(symbol {Q(NAME+"_1_1")}']
PIN_LOC={}
for i,ball in enumerate(keys):
    side = i>=N
    row = i-N if side else i
    px = X+2.54 if side else -(X+2.54)
    py=TOP-row*2.54
    typ='power_in' if BALLS[ball] in FIXED and BALLS[ball] not in ('PWR_ON','NRST','PDR_ON','BOOT0','V08CAP','VLXSMPS') else 'bidirectional'
    if BALLS[ball]=='NC':typ='no_connect'
    if BALLS[ball].startswith('VSS') or BALLS[ball] in ('VSSA','VSSAON','VSSAPMU','VREF-'):typ='passive'
    if BALLS[ball] in ('V08CAP','VLXSMPS'):typ='power_out'
    # H1/H2/H3 are pads of the same internal switch node (DS14791 Rev 11,
    # Table 18). One representative output preserves driver checking; the
    # duplicate pads are passive, and all three remain on AI_SMPS_SW.
    if BALLS[ball]=='VLXSMPS' and ball!='H1':typ='passive'
    if BALLS[ball]=='VDDCORE':typ='power_in'
    if BALLS[ball]=='PWR_ON':typ='output'
    if BALLS[ball] in ('PDR_ON','BOOT0','VFBSMPS'):typ='input'
    symbol.append(f'(pin {typ} line (at {px:.2f} {py:.2f} {180 if side else 0}) (length 2.54) (name {Q(BALLS[ball])} (effects (font (size 0.7 0.7)))) (number {Q(ball)} (effects (font (size 0.7 0.7)))))')
    PIN_LOC[ball]=(px,py,side)
symbol.extend(['))'])

# A generic 2-pin simple passive symbol with geometric/copper contact ends.
for typ in ('CAP','INDUCTOR','BEAD','RESISTOR'):
    symbol.extend([
        f'(symbol {Q(LIB+":"+typ)} (pin_names (offset 0.508)) (in_bom yes) (on_board yes)',
        f'(property "Reference" {Q("R" if typ=="RESISTOR" else "C")} (at 0 8 0) (effects (font (size 1.27 1.27))))',
        f'(property "Value" {Q(typ)} (at 0 5 0) (effects (font (size 1.27 1.27))))',
        f'(symbol {Q(typ+"_0_1")} (rectangle (start -2.54 2.54) (end 2.54 -2.54) (stroke (width 0.254) (type default)) (fill (type background))))',
        f'(symbol {Q(typ+"_1_1")}',
        '(pin passive line (at -5.08 0 0) (length 2.54) (name "A" (effects (font (size 0.8 0.8)))) (number "1" (effects (font (size 0.8 0.8)))))',
        '(pin passive line (at 5.08 0 180) (length 2.54) (name "B" (effects (font (size 0.8 0.8)))) (number "2" (effects (font (size 0.8 0.8)))))',
        '))'])

SHEET='13-ai-n657-bga'
ROOT_ID=U('sheet')
lines=[f'(kicad_sch (version 20250114) (generator "eeschema") (uuid {ROOT_ID}) (paper "A2")',
    '(title_block (title "the1darkj WHOOP AIO - STM32N657Z0H3Q ball breakout") (rev "B0 - ENG ONLY") (date "2026-12-05")',
    ' (comment 1 "142-ball pinout VERIFIED AGAINST SOURCE; BGA ESCAPE, SMPS, PDR, AON AND CPU BOOT NOT VALIDATED")',
    ' (comment 2 "MISSING FULL AI POWER SEQUENCER; NOT FOR FABRICATION"))',
    '(lib_symbols'] + symbol + [')']

# Need unique instance-specific pin UUIDs. The pin number is ball ID, NOT row index.
CENTER=(219.71,194.31)
lines += [f'(symbol (lib_id {Q(LIB+":"+NAME)}) (at {CENTER[0]} {CENTER[1]} 0) (unit 1) (in_bom yes) (on_board yes) (dnp no) (uuid {U("U1301")})',
    '(property "Reference" "U1301" (at 220 89 0) (effects (font (size 1.2 1.2))))',
    f'(property "Value" "{NAME}" (at 220 92 0) (effects (font (size 1.2 1.2))))',
    '(property "Footprint" "the1darkj-RevB0-AI:STM32N657Z0H3Q_VFBGA142_DRAFT" (at 220 194 0) (effects (font (size 1 1)) (hide yes)))',
    f'(property "Datasheet" {Q(DATASHEET)} (at 220 194 0) (effects (font (size 1 1)) (hide yes)))']
for b in BALLS:lines.append(f'(pin {Q(b)} (uuid {U("pin/"+b)}))')
lines.append(f'(instances (project "the1darkj-whoop-aio-b0" (path "/{ROOT_ID}" (reference "U1301") (unit 1)))))')
for b,(px,py,right) in PIN_LOC.items():
    sx=round(CENTER[0]+px,2);sy=round(CENTER[1]-py,2)
    net=NETS[b]
    if net is None:
        lines.append(f'(no_connect (at {sx} {sy}) (uuid {U("nc/"+b)}))')
    else:
        dx=5.08 if right else -5.08
        ex=round(sx+dx,2)
        lines.append(f'(wire (pts (xy {sx} {sy}) (xy {ex} {sy})) (stroke (width 0) (type default)) (uuid {U("wire/"+b)}))')
        lines.append(f'(global_label {Q(net)} (shape passive) (at {ex} {sy} 0) (effects (font (size 0.65 0.65)) (justify {"left" if right else "right"} bottom)) (uuid {U("label/"+b)}))')

for i,(ref,value,n1,n2,fp) in enumerate(PASSIVES):
    x=round((323+(i//17)*59)*1.27,2);y=round((35+(i%17)*14)*1.27,2)
    typ='INDUCTOR' if ref.startswith('L') else 'BEAD' if ref.startswith('FB') else 'RESISTOR' if ref.startswith('R') else 'CAP'
    lines += [f'(symbol (lib_id {Q(LIB+":"+typ)}) (at {x} {y} 0) (unit 1) (in_bom yes) (on_board yes) (dnp no) (uuid {U(ref)})',
    f'(property "Reference" {Q(ref)} (at {x} {y-5} 0) (effects (font (size 1 1))))',
    f'(property "Value" {Q(value)} (at {x} {round(y-2.6,2)} 0) (effects (font (size 0.75 0.75))))',
    f'(property "Footprint" {Q(fp)} (at {x} {y} 0) (effects (font (size 1 1)) (hide yes)))',
    f'(property "MPN" {Q(MPNS.get(ref,""))} (at {x} {y} 0) (effects (font (size 1 1)) (hide yes)))',
    f'(pin "1" (uuid {U(ref+"/pin1")}))',f'(pin "2" (uuid {U(ref+"/pin2")}))',
    f'(instances (project "the1darkj-whoop-aio-b0" (path "/{ROOT_ID}" (reference {Q(ref)}) (unit 1)))))']
    for pn,net,sgn in ((1,n1,-1),(2,n2,1)):
        sx=round(x+sgn*5.08,2);ex=round(x+sgn*10.16,2)
        lines.append(f'(wire (pts (xy {sx} {y}) (xy {ex} {y})) (stroke (width 0) (type default)) (uuid {U(ref+"/wire"+str(pn))}))')
        lines.append(f'(global_label {Q(net)} (shape passive) (at {ex} {y} 0) (effects (font (size 0.65 0.65)) (justify {"right" if sgn<0 else "left"} bottom)) (uuid {U(ref+"/net"+str(pn))}))')

for i,note in enumerate([
    'EXTERNAL AI POWER SEQUENCER IS STILL REQUIRED. COORDINATE AON AND VDD RAMPS PER AN5967.',
    'MCU BALL/ALT MUX: CAMERA PARALLEL D0..D7; XSPIM P2 QUAD NOR at 3V3_AI_AUX.',
    'PWM/DShot + ELRS remain solely on FC. AI must never commandeer motor outputs directly.',
    'BOOT0: R1301 defaults low. PA6/BOOT1 also carries CAM_PCLK: reset-time level and boot mapping UNQUALIFIED.',
    'ST AN5967/DS14791 must be validated in native KiCad ERC; no assembly authorisation.',
    'Decoder: PB10/11 I2C2 AF4. PB12 reset, PE0 PDN, PF3 tap and PF5 clock gate. Open drain only. No internal pulls.',
    'Keep tap and clock disabled through reset. Verify MAIN / AUX rail tracking and PA6 boot strap before enabling.',
]):lines.append(f'(text {Q(note)} (at 20 {340+i*7} 0) (effects (font (size 1 1)) (justify left)) (uuid {U("note"+str(i))}))')
lines.append('(embedded_fonts no))')
(OUT/(SHEET+'.kicad_sch')).write_text('\n'.join(lines)+'\n')
report={'source':'LibrePCB stm-db 6f8736f / STM32N657Z0HxQ.json; licensed MIT',
 'pinout_count':len(BALLS),'assigned_pin_count':sum(v is not None for v in NETS.values()),
 'explicit_nc_pin_count':sum(v is None for v in NETS.values()),
 'selected_interfaces':[{'ball':b,'gpio':BALLS[b],'function':func,'net':net} for b,(func,net) in FUNC.items()],
 'passives':len(PASSIVES),'missing_native_check':True,
 'open_gates':['power sequencing','unused CSI grounding layout verification','PDR_ON behaviour','BOOT configuration','power rail stability','inductor and bead ratings','footprint land pattern','native KiCad ERC/DRC','firmware build','physical validation']}
(OUT/'13-ai-n657-bga-pin-audit.json').write_text(json.dumps(report,indent=2)+'\n')
with (OUT/'13-ai-n657-pinmap.csv').open('w',newline='') as f:
    wr=csv.writer(f)
    wr.writerow(['ball','physical_pin_name','selected_alt_function','schematic_net','note'])
    for b,name in BALLS.items():
        wr.writerow([b,name,FUNC.get(b,('',''))[0],NETS[b] or '', 'EXPLICIT_NC' if NETS[b] is None else 'PIN_TO_NET_DRAFT'])
with (OUT/'13-ai-bom-addendum.csv').open('w',newline='') as f:
    wr=csv.writer(f)
    wr.writerow(['ref','value','footprint','manufacturer_mpn','fitted_per_board','four_board_quantity','release_status'])
    wr.writerow(['U1301','STM32N657Z0H3Q','the1darkj-RevB0-AI:STM32N657Z0H3Q_VFBGA142_DRAFT','STM32N657Z0H3Q',1,4,'DRAFT LAND PATTERN'])
    for ref,val,_,_,fp in PASSIVES:
        wr.writerow([ref,val,fp,MPNS.get(ref,'UNRESOLVED'),1,4,'NOT SOURCED / REVIEW REQUIRED'])

print('Generated',SHEET+'.kicad_sch','ball count',len(BALLS),'NC',report['explicit_nc_pin_count'],'passives',len(PASSIVES))
