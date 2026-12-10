#!/usr/bin/python3
"""Connected battery reservoir subsection; no regulator/ESC design is implied."""
from pathlib import Path
import json, uuid, re, shutil
ROOT=Path(__file__).resolve().parent
BASE='whoop-aio-a4-power-entry'; LIB='Whoop_PowerEntry'
Q=lambda s:json.dumps(str(s),ensure_ascii=False)
U=lambda s:str(uuid.uuid5(uuid.NAMESPACE_URL,BASE+'/'+s))
RID=U('root')
def extract(lib,name):
    t=(Path('/usr/share/kicad/symbols')/(lib+'.kicad_sym')).read_text()
    start=t.index('(symbol '+Q(name)+'\n');d=0;st=False;esc=False
    for i in range(start,len(t)):
        c=t[i]
        if st:
            if esc:esc=False
            elif c=='\\':esc=True
            elif c=='"':st=False
        elif c=='"':st=True
        elif c=='(':d+=1
        elif c==')':
            d-=1
            if d==0:return t[start:i+1]
symbols={n:extract(l,n) for l,n in [('Device','C_Polarized'),('Device','C'),('Connector_Generic','Conn_01x02'),('power','PWR_FLAG')]}
def pins(n):return [(typ,float(x),float(y),int(a),num) for typ,x,y,a,rest,num in re.findall(r'\(pin ([\w_]+) \w+\s+\(at ([\d.\-]+) ([\d.\-]+) ([\d.\-]+)\)(.*?)\(number "([^\"]+)"',symbols[n],re.S)]
components={
 'J601':dict(sym='Conn_01x02',value='1S battery pads',x=55.88,y=55.88,fp=LIB+':Battery_2_Pads',nets={'1':'GND','2':'VBAT'}),
 'C601':dict(sym='C_Polarized',value='220uF / 6.3V — 6SVPC220MV',x=101.6,y=66.04,fp=LIB+':Panasonic_SVPC_C6',nets={'1':'VBAT','2':'GND'}),
 'C602':dict(sym='C',value='22uF / 10V X5R candidate',x=160.02,y=66.04,fp='Capacitor_SMD:C_0805_2012Metric',nets={'1':'VBAT','2':'GND'}),
 'C603':dict(sym='C',value='100nF / 10V X7R candidate',x=220.98,y=66.04,fp='Capacitor_SMD:C_0402_1005Metric',nets={'1':'VBAT','2':'GND'}),
 '#FLG601':dict(sym='PWR_FLAG',value='PWR_FLAG',x=76.2,y=43.18,fp='',nets={'1':'VBAT'}),
 '#FLG602':dict(sym='PWR_FLAG',value='PWR_FLAG',x=76.2,y=88.9,fp='',nets={'1':'GND'})
}
out=[f'(kicad_sch (version 20250114) (generator "eeschema") (uuid {RID}) (paper "A4")',
 '(title_block (title "WHOOP AIO — battery reservoir subsection") (date "2026-12-04") (rev "A4/P1") (comment 1 "CONNECTED INPUT CAPACITORS ONLY; MAIN POWER DESIGN IS NOT COMPLETE"))','(lib_symbols']
for n,s in symbols.items():out.append(s.replace('(symbol '+Q(n),'(symbol '+Q(LIB+':'+n),1))
out.append(')')
for ref,c in components.items():
    x,y=c['x'],c['y'];n=c['sym'];board=not ref.startswith('#');bom=board and ref!='J601'
    out.append(f'(symbol (lib_id {Q(LIB+":"+n)}) (at {x} {y} 0) (unit 1) (in_bom {"yes" if bom else "no"}) (on_board {"yes" if board else "no"}) (dnp no) (uuid {U(ref)})')
    for key,val,xx,yy,hide in [('Reference',ref,x+3.81,y-1.27,not board),('Value',c['value'],x+3.81,y+1.27,not board),('Footprint',c['fp'],x,y,True)]:
        out.append(f'(property {Q(key)} {Q(val)} (at {xx} {yy} 0) (effects (font (size 1.0 1.0)) (justify left) {"(hide yes)" if hide else ""}))')
    for typ,px,py,a,num in pins(n):out.append(f'(pin {Q(num)} (uuid {U(ref+"/pin/"+num)}))')
    out.append(f'(instances (project {Q(BASE)} (path "/{RID}" (reference {Q(ref)}) (unit 1)))))')
    for typ,px,py,a,num in pins(n):
        sx,sy=x+px,y-py;net=c['nets'][num]
        if ref.startswith('C'):
            ex,ey=sx,45.72 if net=='VBAT' else 86.36
        else:
            dx,dy={0:(-7.62,0),90:(0,5.08),180:(7.62,0),270:(0,-5.08)}[a];ex,ey=sx+dx,sy+dy
        out.append(f'(wire (pts (xy {sx} {sy}) (xy {ex} {ey})) (stroke (width 0) (type default)) (uuid {U(ref+"/wire/"+num)}))')
        out.append(f'(label {Q(net)} (at {ex} {ey} 0) (effects (font (size 1.0 1.0)) (justify left bottom)) (uuid {U(ref+"/label/"+num)}))')
# Visible parallel buses are electrically joined at each capacitor.
for net,y in [('VBAT',45.72),('GND',86.36)]:
    for a,b in [(101.6,160.02),(160.02,220.98)]:out.append(f'(wire (pts (xy {a} {y}) (xy {b} {y})) (stroke (width 0) (type default)) (uuid {U(net+str(a))}))')
    for x in [101.6,160.02,220.98]:out.append(f'(junction (at {x} {y}) (diameter 0) (color 0 0 0 0) (uuid {U(net+"j"+str(x))}))')
notes=[
 'BATTERY: 1S Li-ion target; 4.20V maximum normal charge voltage. Final cell, connector, current and cutoff are not selected.',
 'C601 is connected in PARALLEL across BAT+ / BAT−. Pin1 is positive; pin2 is ground. It is never placed in series with the battery.',
 'Updated capacitor candidate: 6SVPC220MV. Panasonic marks the older6SVPC220M as not recommended for new designs.',
 'Place reservoir and ceramics by battery entry / ESC distribution with short, wide supply and return copper.',
 'VBAT feeds four ESC bridges and the input of the future logic/video/AI power circuits; those circuits are absent from this sheet.',
 'No reverse-polarity protection, charger, fuse, current sensor, TVS, USB isolation or regulator is implied by this input subsection.',
 '220uF is a starting value. Measure plug-in and motor-switching transients, ripple current, thermal behavior and brownouts.',
 '6.3V rating is not permission for6.3V spikes. Establish operating margin; select a higher-rated option if measured transients require it.',
 'C601 mechanical candidate: C6 case,6.3mm diameter /5.9mm nominal height; provide tolerance and vibration restraint in final frame CAD.',
 'C602 / C603 exact MPNs and effective capacitance remain open. This sheet has no PCB routing or assembly release.',
 'Manufacturer: https://industrial.panasonic.com/ww/products/pt/os-con/models/6SVPC220MV',
 'Land geometry: Panasonic AAB8000COL10, C6 recommendation. Footprint/paste still need assembler review before fabrication.'
]
for i,t in enumerate(notes):out.append(f'(text {Q(t)} (at 17.78 {106.68+i*5.08} 0) (effects (font (size 1.05 1.05)) (justify left)) (uuid {U("note"+str(i))}))')
out.append('(embedded_fonts no))')
(ROOT/(BASE+'.kicad_sch')).write_text('\n'.join(out)+'\n')
(ROOT/(LIB+'.kicad_sym')).write_text('(kicad_symbol_lib (version 20250114) (generator "kicad_symbol_editor")\n'+'\n'.join(symbols.values())+'\n)')
(ROOT/'sym-lib-table').write_text(f'(sym_lib_table (version 7) (lib (name {Q(LIB)}) (type "KiCad") (uri "${{KIPRJMOD}}/{LIB}.kicad_sym") (options "") (descr "Input passive subsection")))')
(ROOT/(BASE+'.kicad_pro')).write_text(json.dumps({'meta':{'filename':BASE+'.kicad_pro','version':1}},indent=2)+'\n')
pretty=ROOT/(LIB+'.pretty');pretty.mkdir(exist_ok=True)
capfp=['(footprint "Panasonic_SVPC_C6" (version 20260206) (generator "pcbnew") (layer "F.Cu") (attr smd)',
 '(descr "Panasonic C6 numeric land geometry; reservoir candidate6SVPC220MV; not assembly released")',
 '(property "Reference" "C601" (at 0 -4.1) (layer "F.SilkS") (effects (font (size .8 .8) (thickness .12))))',
 '(property "Value" "6SVPC220MV" (at 0 4.1) (layer "F.Fab") (effects (font (size .8 .8) (thickness .12))))',
 '(fp_circle (center 0 0) (end 3.15 0) (stroke (width .1) (type solid)) (fill none) (layer "F.Fab"))',
 '(fp_rect (start -3.3 -3.3) (end 3.3 3.3) (stroke (width .1) (type solid)) (fill none) (layer "F.Fab"))',
 '(fp_rect (start -4.8 -3.65) (end 4.8 3.65) (stroke (width .05) (type solid)) (fill none) (layer "F.CrtYd"))',
 '(fp_text user "+" (at -4.4 -1.8) (layer "F.SilkS") (effects (font (size .8 .8) (thickness .12))))',
 '(pad "1" smd roundrect (at -2.8 0) (size 3.5 1.6) (layers "F.Cu" "F.Paste" "F.Mask") (roundrect_rratio .15))',
 '(pad "2" smd roundrect (at 2.8 0) (size 3.5 1.6) (layers "F.Cu" "F.Paste" "F.Mask") (roundrect_rratio .15))',')']
(pretty/'Panasonic_SVPC_C6.kicad_mod').write_text('\n'.join(capfp)+'\n')
b=['(footprint "Battery_2_Pads" (version 20260206) (generator "pcbnew") (layer "F.Cu") (attr smd exclude_from_bom exclude_from_pos_files)',
 '(property "Reference" "J601" (at 0 -2.0) (layer "F.Fab") (effects (font (size .8 .8) (thickness .12))))',
 '(property "Value" "BATTERY" (at 0 2.0) (layer "F.Fab") (effects (font (size .8 .8) (thickness .12))))',
 '(pad "1" smd roundrect (at -2 0) (size 2.5 2.6) (layers "F.Cu" "F.Mask") (roundrect_rratio .2))',
 '(pad "2" smd roundrect (at 2 0) (size 2.5 2.6) (layers "F.Cu" "F.Mask") (roundrect_rratio .2))',')']
(pretty/'Battery_2_Pads.kicad_mod').write_text('\n'.join(b)+'\n')
vendor=ROOT/'vendor';vendor.mkdir(exist_ok=True)
d=vendor/'Capacitor_SMD.pretty';d.mkdir(exist_ok=True)
for n in ['C_0805_2012Metric','C_0402_1005Metric']:shutil.copyfile(Path('/usr/share/kicad/footprints/Capacitor_SMD.pretty')/(n+'.kicad_mod'),d/(n+'.kicad_mod'))
(ROOT/'fp-lib-table').write_text(f'(fp_lib_table (version 7) (lib (name {Q(LIB)}) (type "KiCad") (uri "${{KIPRJMOD}}/{LIB}.pretty") (options "") (descr "Input footprints")) (lib (name "Capacitor_SMD") (type "KiCad") (uri "${{KIPRJMOD}}/vendor/Capacitor_SMD.pretty") (options "") (descr "KiCad upstream footprints")))')
(ROOT/'expected-pin-nets.json').write_text(json.dumps({r:c['nets'] for r,c in components.items() if not r.startswith('#')},indent=2)+'\n')
print('Created battery reservoir schematic and numerical land patterns; not a main power supply.')
