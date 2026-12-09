#!/usr/bin/env python3
"""Generate the upstream startup permission and restart latch circuit. NOT a qualified sequencer."""
from pathlib import Path
import csv,json,uuid
P=Path(__file__).resolve().parent
BASE='23-ai-startup-permission'; LIB='The1DarkJ_B0_Startup'; FP='TI_DBV0006A_DRAFT'
Q=json.dumps
U=lambda s:str(uuid.uuid5(uuid.NAMESPACE_URL,'the1darkj/b0/030/'+s))
# TI SBVS050N fig 5-1 and table 5-1, DBV (not DRV).
PINS={'TPS3808G01DBVR':[(1,'RESET_N','open_collector',15.24,2.54,180),(2,'GND','power_in',-15.24,-5.08,0),(3,'MR_N','input',-15.24,0,0),(4,'CT','input',15.24,-2.54,180),(5,'SENSE','input',-15.24,2.54,0),(6,'VDD','power_in',-15.24,5.08,0)],**{k:[(1,'1','passive',-5.08,0,0),(2,'2','passive',5.08,0,180)] for k in ['C','R']}}
# Nexperia 74LVC1G74 DC package and 74LVC1G08 GW package, table 3.
PINS.update({
 '74LVC1G74DC':[(1,'CP','input',-15.24,2.54,0),(2,'D','input',-15.24,5.08,0),(3,'Q_N','output',15.24,-2.54,180),(4,'GND','power_in',-15.24,-5.08,0),(5,'Q','output',15.24,0,180),(6,'RD_N','input',-15.24,0,0),(7,'SD_N','input',-15.24,-2.54,0),(8,'VCC','power_in',15.24,5.08,180)],
 '74LVC1G08GW':[(1,'B','input',-15.24,2.54,0),(2,'A','input',-15.24,0,0),(3,'GND','power_in',-15.24,-5.08,0),(4,'Y','output',15.24,0,180),(5,'VCC','power_in',15.24,5.08,180)],
})
PARTS=[
 ('U2401','TPS3808G01DBVR','TPS3808G01DBVR',129.54,66.04,['START_BAT_VALID_LOCAL','GND','VBAT',None,'START_SENSE_LOCAL','VBAT'],'TPS3808G01DBVR',LIB+':'+FP),
 ('R2401','R','73.2k 0.1%',44.45,43.18,['VBAT','START_SENSE_LOCAL'],'RT0402BRD0773K2L','Resistor_SMD:R_0402_1005Metric'),
 ('R2402','R','10k 0.1%',44.45,63.5,['START_SENSE_LOCAL','GND'],'RT0402BRD0710KL','Resistor_SMD:R_0402_1005Metric'),
 ('R2403','R','10k 1%',218.44,48.26,['VBAT','START_BAT_VALID_LOCAL'],'RC0402FR-0710KL','Resistor_SMD:R_0402_1005Metric'),
 ('C2401','C','1nF 50V C0G',44.45,83.82,['START_SENSE_LOCAL','GND'],'GRM1555C1H102JA01D','Capacitor_SMD:C_0402_1005Metric'),
 ('C2402','C','100nF 10V X7R',218.44,83.82,['VBAT','GND'],'GRM155R71A104KA01D','Capacitor_SMD:C_0402_1005Metric'),
 ('R2404','R','10k 1% request pull-down',218.44,109.22,['AI_CHARGE_REQUEST','GND'],'RC0402FR-0710KL','Resistor_SMD:R_0402_1005Metric'),
 ('U2402','74LVC1G74DC','74LVC1G74DC',302.26,66.04,['AI_CHARGE_REQUEST','VBAT',None,'GND','START_ARMED_LOCAL','START_BAT_VALID_LOCAL','VBAT','VBAT'],'74LVC1G74DC,125',LIB+':Nexperia_SOT765-1_DRAFT'),
 ('U2403','74LVC1G08GW','74LVC1G08GW',302.26,114.3,['AI_CHARGE_REQUEST','START_ARMED_LOCAL','GND','AI_RESERVOIR_EN','VBAT'],'74LVC1G08GW,125',LIB+':Nexperia_SOT353-1_DRAFT'),
 ('C2403','C','100nF 10V X7R',218.44,144.78,['VBAT','GND'],'GRM155R71A104KA01D','Capacitor_SMD:C_0402_1005Metric'),
 ('C2404','C','100nF 10V X7R',302.26,154.94,['VBAT','GND'],'GRM155R71A104KA01D','Capacitor_SMD:C_0402_1005Metric'),
]

def sym(kind,prefix=''):
    ic=kind not in ('R','C'); w,h=(12.7,8.89) if ic else (2.54,2.54)
    s=[f'(symbol {Q(prefix+kind)} (pin_names (offset 0.508)) (in_bom yes) (on_board yes)',f'(property "Reference" {Q("U" if ic else kind)} (at 0 {h+3.81} 0) (effects (font (size 1 1))))',f'(property "Value" {Q(kind)} (at 0 {h+1.27} 0) (effects (font (size 1 1))))',f'(symbol "{kind}_0_1" (rectangle (start {-w} {h}) (end {w} {-h}) (stroke (width 0.254) (type default)) (fill (type background))))',f'(symbol "{kind}_1_1"']
    for n,name,t,x,y,a in PINS[kind]:s.append(f'(pin {t} line (at {x} {y} {a}) (length 2.54) (name {Q(name)} (effects (font (size 0.8 0.8)))) (number "{n}" (effects (font (size 0.8 0.8)))))')
    return '\n'.join(s)+'))'
def generate():
    rid=U('root');s=[f'(kicad_sch (version 20250114) (generator "eeschema") (uuid {rid}) (paper "A3")','(title_block (title "Rev B0 upstream startup permission and restart inhibit") (rev "031 DRAFT / NOT FOR FABRICATION"))','(lib_symbols',*(sym(k,LIB+':') for k in PINS),')'];rows=[];bom=[]
    for ref,k,v,x,y,nets,mpn,fp in PARTS:
        assert len(nets)==len(PINS[k]);s.append(f'(symbol (lib_id "{LIB}:{k}") (at {x} {y} 0) (unit 1) (in_bom yes) (on_board yes) (dnp no) (uuid {U(ref)})')
        for prop,val,dy,hide in [('Reference',ref,-13 if k not in ('R','C') else -7.62,''),('Value',v,-10 if k not in ('R','C') else -5.08,''),('Footprint',fp,0,'(hide yes)'),('MPN',mpn,0,'(hide yes)')]:s.append(f'(property {Q(prop)} {Q(val)} (at {x} {y+dy} 0) (effects (font (size 1 1)) {hide}))')
        for n,*_ in PINS[k]:s.append(f'(pin "{n}" (uuid {U(ref+str(n))}))')
        s.append(f'(instances (project "{BASE}" (path "/{rid}" (reference "{ref}") (unit 1)))))')
        for (n,name,t,dx,dy,a),net in zip(PINS[k],nets):
            sx,sy=round(x+dx,4),round(y-dy,4);ex=round(sx+(-5.08 if a==0 else 5.08),4)
            if net is None:
                s.append(f'(no_connect (at {sx} {sy}) (uuid {U(ref+str(n)+"nc")}))')
                rows.append([ref,n,name,'NC']);continue
            s.append(f'(wire (pts (xy {sx} {sy}) (xy {ex} {sy})) (stroke (width 0) (type default)) (uuid {U(ref+str(n)+"w")}))')
            scope='label' if net.endswith('_LOCAL') else 'global_label'
            shape='' if scope=='label' else '(shape passive)'
            s.append(f'({scope} {Q(net)} {shape} (at {ex} {sy} {a}) (effects (font (size 0.8 0.8)) (justify {"right" if a==0 else "left"} bottom)) (uuid {U(ref+str(n)+"l")}))')
            rows.append([ref,n,name,net])
        bom.append([ref,v,mpn,fp,1,4,'DRAFT - independent review pending'])
    for i,note in enumerate(['VBAT powers U2401/U2402/U2403 independently of the reservoir.','U2401 MR tied high; RESET clears U2402 on battery undervoltage.','A fresh request rising edge is required after qualified battery recovery.','U2403 gates latched permission with request; existing R2202 keeps EN low if undriven.','Request remains undriven; no unqualified GPIO connection or rail sequencing approval.','Timing, ramp, short sag, metastability, restart and shutdown-energy risks remain.']):s.append(f'(text {Q(note)} (at 20 {185+i*6} 0) (effects (font (size 1 1)) (justify left)) (uuid {U("note"+str(i))}))')
    s.append('(embedded_fonts no))');(P/(BASE+'.kicad_sch')).write_text('\n'.join(s)+'\n')
    (P/(LIB+'.kicad_sym')).write_text('(kicad_symbol_lib (version 20250114) (generator "kicad_symbol_editor")\n'+'\n'.join(sym(k) for k in PINS)+'\n)\n')
    (P/(BASE+'.kicad_pro')).write_text(json.dumps({'meta':{'filename':BASE+'.kicad_pro','version':1}},indent=2)+'\n')
    (P/'sym-lib-table').write_text('(sym_lib_table (version 7) (lib (name "'+LIB+'") (type "KiCad") (uri "${KIPRJMOD}/'+LIB+'.kicad_sym") (options "") (descr "DRAFT")))\n')
    for name,headers,data in [('pinmap',['ref','pin','name','net'],rows),('bom',['ref','value','candidate_mpn','draft_footprint','qty_board','qty_four','status'],bom)]:
        with (P/(BASE+'-'+name+'.csv')).open('w',newline='') as f:w=csv.writer(f,lineterminator='\n');w.writerow(headers);w.writerows(data)
    (P/'fp-lib-table').write_text('(fp_lib_table (version 7) (lib (name "'+LIB+'") (type "KiCad") (uri "${KIPRJMOD}/'+LIB+'.pretty") (options "") (descr "DRAFT")))\n')
    # TI DBV0006A drawing 4214840/G: copper example 6 x 1.1x0.6, 2.6 column spacing, .95 pitch, .05 corner radius.
    # Mask expansion 0.05 (candidate NSMD), paste matches example. Courtyard margin .25 design choice.
    lib=P/(LIB+'.pretty');lib.mkdir(exist_ok=True)
    f=[f'(footprint "{FP}" (version 20250114) (generator "pcbnew") (layer "F.Cu") (attr smd)', '(descr "TI DBV0006A drawing 4214840/G review-only land pattern")', '(property "Reference" "U" (at 0 -2) (layer "F.SilkS") (effects (font (size 0.65 0.65) (thickness 0.1))))','(property "Value" "TPS3808G01DBVR" (at 0 2) (layer "F.Fab") (effects (font (size 0.6 0.6) (thickness 0.1))))','(fp_rect (start -0.8 -1.45) (end 0.8 1.45) (stroke (width 0.1) (type default)) (fill none) (layer "F.Fab"))','(fp_rect (start -2.1 -1.8) (end 2.1 1.8) (stroke (width 0.05) (type default)) (fill none) (layer "F.CrtYd"))','(fp_circle (center -1.8 -1.58) (end -1.7 -1.58) (stroke (width 0.1) (type default)) (fill none) (layer "F.SilkS"))']
    for n,x,y in [(1,-1.3,-.95),(2,-1.3,0),(3,-1.3,.95),(4,1.3,.95),(5,1.3,0),(6,1.3,-.95)]:
        f.append(f'(pad "{n}" smd roundrect (at {x} {y}) (size 1.1 0.6) (layers "F.Cu" "F.Paste" "F.Mask") (roundrect_rratio 0.0833333333) (solder_mask_margin 0.05) (uuid {U("pad"+str(n))}))')
    (lib/(FP+'.kicad_mod')).write_text('\n'.join(f)+'\n)\n')
    # Nexperia package information, fig. 2: SOT765-1 (2022-06-03), SOT353-1 (2022-11-15).
    # Copper lands, nominal body and conservative occupied envelope. Mask/paste margins
    # follow drawing dimensions; native verification and stencil process remain open.
    def logic_fp(name,part,body,extent,pads):
        bx,by=body; ex,ey=extent
        f=[f'(footprint "{name}" (version 20250114) (generator "pcbnew") (layer "F.Cu") (attr smd)',
           '(descr "Nexperia reflow drawing figure 2; DRAFT not approved")',
           '(property "Reference" "U" (at 0 -2.2) (layer "F.SilkS") (effects (font (size 0.65 0.65) (thickness 0.1))))',
           f'(property "Value" "{part}" (at 0 2.2) (layer "F.Fab") (effects (font (size 0.6 0.6) (thickness 0.1))))',
           f'(fp_rect (start {-bx/2} {-by/2}) (end {bx/2} {by/2}) (stroke (width 0.1) (type default)) (fill none) (layer "F.Fab"))',
           f'(fp_rect (start {-ex/2} {-ey/2}) (end {ex/2} {ey/2}) (stroke (width 0.05) (type default)) (fill none) (layer "F.CrtYd"))',
           f'(fp_circle (center {-ex/2+0.1} {-ey/2-0.15}) (end {-ex/2+0.2} {-ey/2-0.15}) (stroke (width 0.1) (type default)) (fill none) (layer "F.SilkS"))']
        for n,x,y,w,h in pads:
            f.append(f'(pad "{n}" smd rect (at {x} {y}) (size {w} {h}) (layers "F.Cu" "F.Paste" "F.Mask") (solder_mask_margin 0.05) (solder_paste_margin -0.05) (uuid {U(name+str(n))}))')
        (lib/(name+'.kicad_mod')).write_text('\n'.join(f)+'\n)\n')
    logic_fp('Nexperia_SOT765-1_DRAFT','74LVC1G74DC',(2.3,2.0),(3.75,3.075),[(i+1,-1.375,y,.75,.4 if i in (0,3) else .3) for i,y in enumerate((-.8,-.25,.25,.8))]+[(8-i,1.375,y,.75,.4 if i in (0,3) else .3) for i,y in enumerate((-.8,-.25,.25,.8))])
    logic_fp('Nexperia_SOT353-1_DRAFT','74LVC1G08GW',(1.25,2.0),(2.9,2.35),[(1,-.975,-.65,.75,.4),(2,-.975,0,.75,.4),(3,-.975,.65,.75,.4),(4,.975,.65,.75,.4),(5,.975,-.65,.75,.4)])
if __name__=='__main__':generate()
