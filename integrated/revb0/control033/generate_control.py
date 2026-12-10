#!/usr/bin/env python3
"""Independent low-current feedback reservoir candidate; no enable authority."""
from pathlib import Path
import csv,json,uuid,sys
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'holdup018'))
from generate_holdup import LIB,sym,pin_geometry
Q=json.dumps
U=lambda s:str(uuid.uuid5(uuid.NAMESPACE_URL,'the1darkj/b0/033/'+s))
BASE='25-ai-control-reservoir'
FP='the1darkj-B0-Holdup018:TI_DCK0006A_DRAFT'
RF='Resistor_SMD:R_0402_1005Metric'; CF='Capacitor_SMD:C_0402_1005Metric'; C6='Capacitor_SMD:C_0603_1608Metric'
PARTS=[('R2601','R','220R 1%',38.1,45.72,['VBAT','CTRL_LIMIT_MID'],'RC0402FR-07220RL',RF),
 ('R2602','R','220R 1%',38.1,68.58,['CTRL_LIMIT_MID','CTRL_DIODE_IN'],'RC0402FR-07220RL',RF),
 ('U2601','LM66100DCK','LM66100DCKR',129.54,66.04,['CTRL_DIODE_IN','GND','AI_CONTROL_VIN','AI_CONTROL_VIN','GND','GND'],'LM66100DCKR',FP),
 ('C2601','C','1uF 10V X5R',38.1,101.6,['CTRL_DIODE_IN','GND'],'GRM155R61A105KE15',CF),
 ('C2602','C','22uF 10V X5R',218.44,48.26,['AI_CONTROL_VIN','GND'],'GRM188R61A226ME15',C6),
 ('C2603','C','22uF 10V X5R',218.44,83.82,['AI_CONTROL_VIN','GND'],'GRM188R61A226ME15',C6)]
def generate():
 rid=U('root');s=[f'(kicad_sch (version 20250114) (generator "eeschema") (uuid {rid}) (paper "A4")','(title_block (title "Rev B0 independent feedback reservoir") (rev "033 DRAFT / NOT FOR FABRICATION"))','(lib_symbols',*(sym(k,LIB+':') for k in ['LM66100DCK','R','C']),')'];rows=[];bom=[]
 for ref,k,v,x,y,nets,mpn,fp in PARTS:
  pins=list(pin_geometry(k));assert len(pins)==len(nets);s.append(f'(symbol (lib_id "{LIB}:{k}") (at {x} {y} 0) (unit 1) (in_bom yes) (on_board yes) (dnp no) (uuid {U(ref)})')
  for prop,val,dy,hide in [('Reference',ref,-13 if len(pins)==6 else -7.62,''),('Value',v,-10 if len(pins)==6 else -5.08,''),('Footprint',fp,0,'(hide yes)'),('MPN',mpn,0,'(hide yes)')]:s.append(f'(property {Q(prop)} {Q(val)} (at {x} {y+dy} 0) (effects (font (size 1 1)) {hide}))')
  for n,*_ in pins:s.append(f'(pin "{n}" (uuid {U(ref+str(n))}))')
  s.append(f'(instances (project "{BASE}" (path "/{rid}" (reference "{ref}") (unit 1)))))')
  for (n,name,t,dx,dy,a),net in zip(pins,nets):
   sx,sy=round(x+dx,4),round(y-dy,4);ex=round(sx+(-5.08 if a==0 else 5.08),4)
   s.append(f'(wire (pts (xy {sx} {sy}) (xy {ex} {sy})) (stroke (width 0) (type default)) (uuid {U(ref+str(n)+"w")}))')
   scope='label' if net.startswith('CTRL_') else 'global_label';shape='(shape passive)' if scope=='global_label' else ''
   s.append(f'({scope} {Q(net)} {shape} (at {ex} {sy} {a}) (effects (font (size 0.8 0.8)) (justify {"right" if a==0 else "left"} bottom)) (uuid {U(ref+str(n)+"l")}))');rows.append([ref,n,name,net])
  bom.append([ref,v,mpn,fp,1,4,'DRAFT - independent review pending'])
 for i,n in enumerate(['Battery-fed, independent of AI_PRIMARY_VIN; powers auxiliary feedback only.','44uF nominal; effective capacitance, startup and reverse leakage unqualified.','No controller or enable output. Do not use raw feedback without supply validity.','NOT FOR FABRICATION.']):s.append(f'(text {Q(n)} (at 20 {140+i*6} 0) (effects (font (size 1 1)) (justify left)) (uuid {U("note"+str(i))}))')
 s.append('(embedded_fonts no))');(P/(BASE+'.kicad_sch')).write_text('\n'.join(s)+'\n')
 for name,header,data in [('pinmap',['ref','pin','name','net'],rows),('bom',['ref','value','candidate_mpn','draft_footprint','qty_board','qty_four','status'],bom)]:
  with (P/(BASE+'-'+name+'.csv')).open('w',newline='') as f:w=csv.writer(f,lineterminator='\n');w.writerow(header);w.writerows(data)
if __name__=='__main__':generate()
