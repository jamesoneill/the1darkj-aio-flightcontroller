#!/usr/bin/env python3
"""Fixed threshold control-supply supervisor; raw status only, no enable authority."""
from pathlib import Path
import csv,json,uuid,sys
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'valid015'))
from generate_valid import PINS as OLD, sym as oldsym, LIB as OLDLIB, FP
BASE='26-ai-control-validity'; LIB='The1DarkJ_B0_ControlValid034'
Q=json.dumps
U=lambda s:str(uuid.uuid5(uuid.NAMESPACE_URL,'the1darkj/b0/034/'+s))
K='TPS3808G25DBVR'
PINS={K:OLD['TPS3808G33DBVR'],'R':OLD['R'],'C':OLD['C']}
def sym(k,prefix=''):
    return oldsym('TPS3808G33DBVR' if k==K else k,prefix).replace('TPS3808G33DBVR',K)
# TI SBVS050N table 4-1: 2.33V; DBV pin assignment unchanged.
PARTS=[('U2701',K,K,129.54,66.04,['AI_CONTROL_VALID_RAW','GND','AI_CONTROL_VIN',None,'AI_CONTROL_VIN','AI_CONTROL_VIN'],K,OLDLIB+':'+FP),
 ('R2701','R','100k 1%',218.44,48.26,['AI_CONTROL_VIN','AI_CONTROL_VALID_RAW'],'RC0402FR-07100KL','Resistor_SMD:R_0402_1005Metric'),
 ('C2701','C','100nF 10V X7R',44.45,83.82,['AI_CONTROL_VIN','GND'],'GRM155R71A104KA01D','Capacitor_SMD:C_0402_1005Metric')]
def generate():
    rid=U('root');s=[f'(kicad_sch (version 20250114) (generator "eeschema") (uuid {rid}) (paper "A4")','(title_block (title "Rev B0 control supply validity monitor") (rev "034 DRAFT / NOT FOR FABRICATION"))','(lib_symbols',*(sym(k,LIB+':') for k in PINS),')'];rows=[];bom=[]
    for ref,k,v,x,y,nets,mpn,fp in PARTS:
        assert len(nets)==len(PINS[k]);s.append(f'(symbol (lib_id "{LIB}:{k}") (at {x} {y} 0) (unit 1) (in_bom yes) (on_board yes) (dnp no) (uuid {U(ref)})')
        for prop,val,dy,hide in [('Reference',ref,-13 if k.startswith('TPS') else -7.62,''),('Value',v,-10 if k.startswith('TPS') else -5.08,''),('Footprint',fp,0,'(hide yes)'),('MPN',mpn,0,'(hide yes)')]:s.append(f'(property {Q(prop)} {Q(val)} (at {x} {y+dy} 0) (effects (font (size 1 1)) {hide}))')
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
    for i,note in enumerate(['U2701 monitors AI_CONTROL_VIN; fixed 2.33V threshold, CT open.','RAW validity only; RESET undefined below POR; no receiver or enable driver.','Aux comparator requires 1.8V and 450us maximum startup; qualify receiver separately.','No guarantee of shutdown retention; NOT FOR FABRICATION.']):s.append(f'(text {Q(note)} (at 20 {130+i*6} 0) (effects (font (size 1 1)) (justify left)) (uuid {U("note"+str(i))}))')
    s.append('(embedded_fonts no))');(P/(BASE+'.kicad_sch')).write_text('\n'.join(s)+'\n')
    for name,headers,data in [('pinmap',['ref','pin','name','net'],rows),('bom',['ref','value','candidate_mpn','draft_footprint','qty_board','qty_four','status'],bom)]:
        with (P/(BASE+'-'+name+'.csv')).open('w',newline='') as f:w=csv.writer(f,lineterminator='\n');w.writerow(headers);w.writerows(data)
if __name__=='__main__':generate()
