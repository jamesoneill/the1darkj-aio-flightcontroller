#!/usr/bin/env python3
"""Reuse the audited candidate TLV6700 symbol and footprint, separate auxiliary monitor sheet."""
from pathlib import Path
import csv,json,uuid,sys
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'discharge014'))
from generate_discharge import PINS,sym,LIB,FP
BASE='24-ai-aux-discharge-monitor'
Q=json.dumps
U=lambda s:str(uuid.uuid5(uuid.NAMESPACE_URL,'the1darkj/b0/032/'+s))
# Both sense inputs are inside the TLV6700 recommended input range. No controller receiver attached.
PARTS=[
 ('U2501','TLV6700DDCR','TLV6700DDCR',129.54,66.04,['AI_AUX18_ABOVE_RAW','GND','AUX18_SENSE_LOCAL','AUX33_SENSE_LOCAL','AI_PRIMARY_VIN','AI_AUX33_BELOW_RAW'],'TLV6700DDCR',LIB+':'+FP),
 ('R2501','R','1k 1%',44.45,48.26,['1V8_AI_AUX','AUX18_SENSE_LOCAL'],'RC0402FR-071KL','Resistor_SMD:R_0402_1005Metric'),
 ('R2502','R','1k 1%',44.45,83.82,['3V3_AI_AUX','AUX33_SENSE_LOCAL'],'RC0402FR-071KL','Resistor_SMD:R_0402_1005Metric'),
 ('R2503','R','10k 1%',218.44,48.26,['AI_PRIMARY_VIN','AI_AUX18_ABOVE_RAW'],'RC0402FR-0710KL','Resistor_SMD:R_0402_1005Metric'),
 ('R2504','R','10k 1%',218.44,83.82,['AI_PRIMARY_VIN','AI_AUX33_BELOW_RAW'],'RC0402FR-0710KL','Resistor_SMD:R_0402_1005Metric'),
 ('C2501','C','100nF 10V X7R',129.54,105.41,['AI_PRIMARY_VIN','GND'],'GRM155R71A104KA01D','Capacitor_SMD:C_0402_1005Metric'),
]
def generate():
    rid=U('root');s=[f'(kicad_sch (version 20250114) (generator "eeschema") (uuid {rid}) (paper "A4")','(title_block (title "Rev B0 raw auxiliary rail discharge monitor") (rev "032 DRAFT / NOT FOR FABRICATION"))','(lib_symbols',*(sym(k,LIB+':') for k in PINS),')'];rows=[];bom=[]
    for ref,k,v,x,y,nets,mpn,fp in PARTS:
        assert len(nets)==len(PINS[k]);s.append(f'(symbol (lib_id "{LIB}:{k}") (at {x} {y} 0) (unit 1) (in_bom yes) (on_board yes) (dnp no) (uuid {U(ref)})')
        for prop,val,dy,hide in [('Reference',ref,-13 if k.startswith('TLV') else -7.62,''),('Value',v,-10 if k.startswith('TLV') else -5.08,''),('Footprint',fp,0,'(hide yes)'),('MPN',mpn,0,'(hide yes)')]:s.append(f'(property {Q(prop)} {Q(val)} (at {x} {y+dy} 0) (effects (font (size 1 1)) {hide}))')
        for n,*_ in PINS[k]:s.append(f'(pin "{n}" (uuid {U(ref+str(n))}))')
        s.append(f'(instances (project "{BASE}" (path "/{rid}" (reference "{ref}") (unit 1)))))')
        for (n,name,t,dx,dy,a),net in zip(PINS[k],nets):
            sx,sy=round(x+dx,4),round(y-dy,4);ex=round(sx+(-5.08 if a==0 else 5.08),4)
            s.append(f'(wire (pts (xy {sx} {sy}) (xy {ex} {sy})) (stroke (width 0) (type default)) (uuid {U(ref+str(n)+"w")}))')
            scope='label' if net.endswith('_SENSE_LOCAL') else 'global_label';shape='(shape passive)' if scope=='global_label' else ''
            s.append(f'({scope} {Q(net)} {shape} (at {ex} {sy} {a}) (effects (font (size 0.8 0.8)) (justify {"right" if a==0 else "left"} bottom)) (uuid {U(ref+str(n)+"l")}))')
            rows.append([ref,n,name,net])
        bom.append([ref,v,mpn,fp,1,4,'DRAFT - independent review pending'])
    for i,note in enumerate(['RAW only: AUX18 low output and AUX33 high output indicate discharged, if monitor valid.', 'UVLO produces the same output pattern; independent valid and settled supply mandatory.', 'Monitor observes parent rails only; filtered PMU / analogue nodes need separate qualification.', 'No enable connection. Raw outputs can rise to 4.2V. NOT FOR FABRICATION.']):s.append(f'(text {Q(note)} (at 20 {140+i*6} 0) (effects (font (size 1 1)) (justify left)) (uuid {U("note"+str(i))}))')
    s.append('(embedded_fonts no))');(P/(BASE+'.kicad_sch')).write_text('\n'.join(s)+'\n')
    for name,headers,data in [('pinmap',['ref','pin','name','net'],rows),('bom',['ref','value','candidate_mpn','draft_footprint','qty_board','qty_four','status'],bom)]:
        with (P/(BASE+'-'+name+'.csv')).open('w',newline='') as f:w=csv.writer(f,lineterminator='\n');w.writerow(headers);w.writerows(data)
if __name__=='__main__':generate()
