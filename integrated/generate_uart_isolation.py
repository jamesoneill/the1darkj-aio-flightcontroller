#!/usr/bin/env python3
"""Generate draft TXU0202 UART isolation sheet; not native ERC or PCB."""
import json,uuid,csv
from pathlib import Path
P=Path(__file__).resolve().parent
U=lambda s:str(uuid.uuid5(uuid.NAMESPACE_URL,'the1darkj/b0/009/'+s))
Q=json.dumps
root=U('sheet')
# TI SCES942A table 6-1, DCU package. OE intentionally has no active driver yet.
parts=[('U1401','TXU0202DCUR','Package_SO:VSSOP-8_2.3x2mm_P0.5mm',[(1,'B2','input','N657_UART_TX'),(2,'GND','power_in','GND'),(3,'VCCA','power_in','+3V3_FC'),(4,'A2Y','output','FC_AI_RX'),(5,'A1','input','FC_AI_TX'),(6,'OE','input','AI_UART_ISO_EN'),(7,'VCCB','power_in','3V3_AI_MAIN'),(8,'B1Y','output','N657_UART_RX')]),]
for ref,val,a,b in [('R1401','47k','AI_UART_ISO_EN','GND'),('R1402','47k','FC_AI_RX','+3V3_FC'),('R1403','47k','N657_UART_RX','3V3_AI_MAIN'),('C1401','100nF','+3V3_FC','GND'),('C1402','100nF','3V3_AI_MAIN','GND')]:
    fp=('Resistor_SMD:R_' if ref[0]=='R' else 'Capacitor_SMD:C_')+'0402_1005Metric'
    parts.append((ref,val,fp,[(1,'1','passive',a),(2,'2','passive',b)]))
lines=[f'(kicad_sch (version 20250114) (generator "eeschema") (uuid {root}) (paper "A4")','(title_block (title "Rev B0 AI UART isolation - DRAFT") (rev "009 / NOT FOR FABRICATION"))','(lib_symbols']
coords={}
for ref,val,fp,pins in parts:
    name='B0_UART:'+ref;n=len(pins);half=n//2;h=max(2.54,half*1.27+1.27)
    lines += [f'(symbol {Q(name)} (pin_names (offset 0.508)) (in_bom yes) (on_board yes) (property "Reference" {Q(ref[0])} (at 0 {h+4} 0) (effects (font (size 1 1)))) (property "Value" {Q(val)} (at 0 {h+2} 0) (effects (font (size 1 1))))',f'(symbol {Q(ref+"_0_1")} (rectangle (start -10.16 {h}) (end 10.16 {-h}) (stroke (width 0.254) (type default)) (fill (type background))))',f'(symbol {Q(ref+"_1_1")}']
    for i,(pn,pname,typ,net) in enumerate(pins):
        right=i>=half;row=i%half;x=12.7 if right else -12.7;y=(half-1)*1.27-row*2.54;coords[ref,pn]=(x,y,right)
        lines.append(f'(pin {typ} line (at {x} {y} {180 if right else 0}) (length 2.54) (name {Q(pname)} (effects (font (size 0.8 0.8)))) (number "{pn}" (effects (font (size 0.8 0.8)))))')
    lines.append('))')
lines.append(')')
for i,(ref,val,fp,pins) in enumerate(parts):
    # Use the nearest 50 mil grid origin for each symbol and its connected stubs.
    x = 74.93 if i < 3 else 204.47
    y = (35.56, 82.55, 130.81)[i % 3]
    lines += [f'(symbol (lib_id {Q("B0_UART:"+ref)}) (at {x} {y} 0) (unit 1) (in_bom yes) (on_board yes) (dnp no) (uuid {U(ref)})',f'(property "Reference" {Q(ref)} (at {x} {round(y-12, 2)} 0) (effects (font (size 1 1))))',f'(property "Value" {Q(val)} (at {x} {round(y-9, 2)} 0) (effects (font (size 1 1))))',f'(property "Footprint" {Q(fp)} (at {x} {y} 0) (effects (font (size 1 1)) (hide yes)))']
    for pn,_,_,_ in pins:lines.append(f'(pin "{pn}" (uuid {U(ref+str(pn))}))')
    lines.append(f'(instances (project "the1darkj-whoop-aio-b0" (path "/{root}" (reference {Q(ref)}) (unit 1)))))')
    for pn,_,_,net in pins:
        dx,dy,right=coords[ref,pn];sx=round(x+dx,2);sy=round(y-dy,2);ex=round(sx+(5.08 if right else -5.08),2)
        lines += [f'(wire (pts (xy {sx} {sy}) (xy {ex} {sy})) (stroke (width 0) (type default)) (uuid {U(ref+str(pn)+"w")}))',f'(global_label {Q(net)} (shape passive) (at {ex} {sy} {180 if right else 0}) (effects (font (size 0.8 0.8)) (justify {"left" if right else "right"} bottom)) (uuid {U(ref+str(pn)+"l")}))']
lines += [f'(text "OE driver absent: default disabled. Verify N657 I/O bank, footprint, brownout and idle thresholds." (at 30 155 0) (effects (font (size 1 1)) (justify left)) (uuid {U("note")}))','(embedded_fonts no))']
(P/'revb0/14-ai-uart-isolation.kicad_sch').write_text('\n'.join(lines)+'\n')
with (P/'revb0/14-ai-uart-bom.csv').open('w') as f:
    w=csv.writer(f);w.writerow(['ref','value','footprint_candidate','mpn_status']);w.writerows((r,v,fp,'TI active MPN; footprint review pending' if r.startswith('U') else 'passive MPN unresolved') for r,v,fp,_ in parts)
