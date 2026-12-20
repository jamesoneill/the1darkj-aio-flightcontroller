#!/usr/bin/env python3
"""Draft switched auxiliary discharge; independent gates remain undriven."""
from pathlib import Path
import csv,json,uuid,sys
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'valid015'))
from generate_valid import PINS as OLD, sym as oldsym
BASE='27-ai-switched-discharge'; LIB='The1DarkJ_B0_Discharge035'
Q=json.dumps
U=lambda s:str(uuid.uuid5(uuid.NAMESPACE_URL,'the1darkj/b0/035/'+s))
K='DMN3200U-7'; FQ=LIB+':SOT23_DMN3200U_DRAFT'; FR=LIB+':R1206_YAGEO_DRAFT'; FP='Resistor_SMD:R_0402_1005Metric'
# DS31188 Rev 7-2 p1/p5 top-view: gate left of source, drain opposite.
PINS={K:[(1,'G','input',-15.24,0,0),(2,'S','passive',15.24,-2.54,180),(3,'D','passive',15.24,2.54,180)],'R':OLD['R']}
def sym(k,prefix=''):
    if k=='R':return oldsym(k,prefix)
    s=[f'(symbol {Q(prefix+k)} (pin_names (offset 0.508)) (in_bom yes) (on_board yes)', '(property "Reference" "Q" (at 0 12.7 0) (effects (font (size 1 1))))',f'(property "Value" {Q(k)} (at 0 10.16 0) (effects (font (size 1 1))))',f'(symbol "{k}_0_1" (rectangle (start -12.7 8.89) (end 12.7 -8.89) (stroke (width 0.254) (type default)) (fill (type background))))',f'(symbol "{k}_1_1"']
    for n,name,t,x,y,a in PINS[k]:s.append(f'(pin {t} line (at {x} {y} {a}) (length 2.54) (name {Q(name)} (effects (font (size 0.8 0.8)))) (number "{n}" (effects (font (size 0.8 0.8)))))')
    return '\n'.join(s)+'))'
PARTS=[]
for idx,(rail,val,mpn) in enumerate([('1V8_AI_AUX','33','RC1206FR-0733RL'),('3V3_AI_AUX','68','RC1206FR-0768RL')]):
    # Keep each symbol and its wire stubs on the same 50 mil grid.
    y = (54.61, 119.38)[idx]
    n=idx+1;gate='AI_AUX'+('18' if idx==0 else '33')+'_DISCHARGE_EN'; drain='AI_AUX'+('18' if idx==0 else '33')+'_DISCHARGE_DRAIN'
    PARTS.extend([(f'Q280{n}',K,K,139.7,y,[gate,'GND',drain],K,FQ), (f'R280{n}','R',val+'R 1% 0.25W',53.34,y,[rail,drain],mpn,FR),(f'R280{n+2}','R','10k 1%',226.06,y,[gate,'GND'],'RC0402FR-0710KL',FP)])
def generate():
    rid=U('root');s=[f'(kicad_sch (version 20250114) (generator "eeschema") (uuid {rid}) (paper "A4")','(title_block (title "Rev B0 switched auxiliary discharge candidates") (rev "035 DRAFT / NOT FOR FABRICATION"))','(lib_symbols',*(sym(k,LIB+':') for k in PINS),')'];rows=[];bom=[]
    for ref,k,v,x,y,nets,mpn,fp in PARTS:
        assert len(nets)==len(PINS[k]);s.append(f'(symbol (lib_id "{LIB}:{k}") (at {x} {y} 0) (unit 1) (in_bom yes) (on_board yes) (dnp no) (uuid {U(ref)})')
        for prop,val,dy,hide in [('Reference',ref,-13 if k==K else -7.62,''),('Value',v,-10 if k==K else -5.08,''),('Footprint',fp,0,'(hide yes)'),('MPN',mpn,0,'(hide yes)')]:s.append(f'(property {Q(prop)} {Q(val)} (at {x} {round(y+dy, 2)} 0) (effects (font (size 1 1)) {hide}))')
        for n,*_ in PINS[k]:s.append(f'(pin "{n}" (uuid {U(ref+str(n))}))')
        s.append(f'(instances (project "{BASE}" (path "/{rid}" (reference "{ref}") (unit 1)))))')
        for (n,name,t,dx,dy,a),net in zip(PINS[k],nets):
            sx,sy=round(x+dx,4),round(y-dy,4);ex=round(sx+(-5.08 if a==0 else 5.08),4)
            if net is None:
                s.append(f'(no_connect (at {sx} {sy}) (uuid {U(ref+str(n)+"nc")}))')
                rows.append([ref,n,name,'NC']);continue
            s.append(f'(wire (pts (xy {sx} {sy}) (xy {ex} {sy})) (stroke (width 0) (type default)) (uuid {U(ref+str(n)+"w")}))')
            s.append(f'(global_label {Q(net)} (shape passive) (at {ex} {sy} {a}) (effects (font (size 0.8 0.8)) (justify {"right" if a==0 else "left"} bottom)) (uuid {U(ref+str(n)+"l")}))')
            rows.append([ref,n,name,net])
        bom.append([ref,v,mpn,fp,1,4,'DRAFT - independent review pending'])
    for i,note in enumerate(['Default-off low-side switched discharge; gate commands intentionally have no drivers.', 'Never assert before disabling respective source; no interlock implemented here.', 'Not a complete shutdown sequence; no guarantee of main retention or filtered-node discharge.', 'Review pulsed power, sustained fault, backfeed and thermal derating. NOT FOR FABRICATION.']):s.append(f'(text {Q(note)} (at 20 {155+i*6} 0) (effects (font (size 1 1)) (justify left)) (uuid {U("note"+str(i))}))')
    s.append('(embedded_fonts no))');(P/(BASE+'.kicad_sch')).write_text('\n'.join(s)+'\n')
    for name,headers,data in [('pinmap',['ref','pin','name','net'],rows),('bom',['ref','value','candidate_mpn','draft_footprint','qty_board','qty_four','status'],bom)]:
        with (P/(BASE+'-'+name+'.csv')).open('w',newline='') as f:w=csv.writer(f,lineterminator='\n');w.writerow(headers);w.writerows(data)
    # Datasheet copper drawings; nominal mask/paste and courtyard are draft choices.
    lib=P/(LIB+'.pretty');lib.mkdir(exist_ok=True)
    for name,desc,body,ct,pads in [('SOT23_DMN3200U_DRAFT','Diodes DS31188 Rev7-2 p5: C2.0 X0.8 Y0.9 X1=1.35 outer edge from center', (1.45,.65),(1.75,1.70),[(1,-.95,1,.8,.9),(2,.95,1,.8,.9),(3,0,-1,.8,.9)]),('R1206_YAGEO_DRAFT','Yageo Mounting V10 fig4/table1: A4.2 B2.2 C1 D1.5',(1.55,.8),(2.35,1.1),[(1,-1.6,0,1,1.5),(2,1.6,0,1,1.5)])]:
        x,y=body;cx,cy=ct
        f=[f'(footprint {Q(name)} (version 20250114) (generator "pcbnew") (layer "F.Cu") (attr smd)',f'(descr {Q(desc)})','(property "Reference" "REF**" (at 0 -2.1) (layer "F.SilkS") (effects (font (size .65 .65) (thickness .1))))',f'(property "Value" {Q(name)} (at 0 2.1) (layer "F.Fab") (effects (font (size .6 .6) (thickness .1))))',f'(fp_rect (start {-x} {-y}) (end {x} {y}) (stroke (width .1) (type default)) (fill none) (layer "F.Fab"))',f'(fp_rect (start {-cx} {-cy}) (end {cx} {cy}) (stroke (width .05) (type default)) (fill none) (layer "F.CrtYd"))']
        if name.startswith('SOT'):f.append('(fp_circle (center -1.5 1.5) (end -1.4 1.5) (stroke (width .1) (type default)) (fill none) (layer "F.SilkS"))')
        for n,x,y,w,h in pads:f.append(f'(pad "{n}" smd rect (at {x} {y}) (size {w} {h}) (layers "F.Cu" "F.Paste" "F.Mask") (uuid {U(name+str(n))}))')
        (lib/(name+'.kicad_mod')).write_text('\n'.join(f)+'\n)\n')
if __name__=='__main__':generate()
