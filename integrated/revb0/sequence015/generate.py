"""Nuron #15. Compose an inhibited sequencer study in a new directory only."""
import argparse
import csv
import json
import os
from pathlib import Path
import shutil
import sys
from uuid import uuid5, NAMESPACE_URL

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT/'integrated'))
from revb0.interlock036 import generate_interlock as gates
from revb0.startup030 import generate_startup as start
from revb0.valid015 import generate_valid as monitors
from pin_connect_audit import audit as pins
from sexpr_audit import audit

SOURCE = ROOT/'hardware/rev-b0'
PROJECT = 'the1darkj-whoop-aio'
PARENT = 'b708058e-10a5-51c5-8dd8-bfb2f556baf6'
LIB = 'Nuron_Sequence_015'
SHEET = '30-ai-sequencer'
Q = json.dumps

def uid(name):
    return str(uuid5(NAMESPACE_URL, 'the1darkj/rev-b0/sequence015/'+name))

K = gates.K
FF = '74LVC1G74DC'
SUP = 'TPS3808G33DBVR'
TX = 'TXU0101DBVR'
PINS = {**gates.PINS, FF:start.PINS[FF], SUP:monitors.PINS[SUP],
        TX:[(1,'VCCA','power_in',-15.24,5.08,0),
            (2,'GND','power_in',-15.24,-5.08,0),
            (3,'A','input',-15.24,0,0),
            (4,'BY','tri_state',15.24,0,180),
            (5,'OE','input',-15.24,2.54,0),
            (6,'VCCB','power_in',15.24,5.08,180)]}
# Reuse existing package studies. TX and SUP both use 6-pin DBV.
FP = {K:gates.FP, FF:start.LIB+':Nexperia_SOT765-1_DRAFT',
      SUP:monitors.LIB+':'+monitors.FP, TX:start.LIB+':'+start.FP,
      'R':'Resistor_SMD:R_0402_1005Metric', 'C':'Capacitor_SMD:C_0402_1005Metric'}
G, F, P, M, T = 'GND','+3V3_FC','AI_PRIMARY_VIN','3V3_AI_MAIN','AI_CONTROL_VIN'
PARTS = {}
def add(ref, kind, value, mpn, nets):
    if ref in PARTS or len(nets)!=len(PINS[kind]):
        raise ValueError(ref)
    PARTS[ref] = kind,value,mpn,nets

def ic(n, kind, nets):
    add(f'U{3100+n}',kind,kind,kind+(',125' if kind in (K,FF) else ''),nets)
    rail = [net for spec,net in zip(PINS[kind],nets) if spec[2]=='power_in' and net!=G]
    for i,v in enumerate(rail):
        add(f'C{3100+n+50*i}','C','100nF 10V X7R','GRM155R71A104KA01D',[v,G])

def res(n,value,a,b):
    add(f'R{3100+n}','R',value+' 1%','RC0402FR-07'+value.upper()+'L',[a,b])

def cap(n,a):
    add(f'C{3100+n}','C','1nF 50V C0G','GRM1555C1H102JA01D',[a,G])

def mux(n,y,c,a,b=G,v=T):
    ic(n,K,[b,G,a,y,v,c])

def ff(n,q,clk,d,reset):
    ic(n,FF,[clk,d,None,G,q,reset,T,T])

# Upstream latch U2402 stays in circuit. R3101 is NOT FITTED.
ic(1,TX,[F,G,'AI_EN','AI_CHARGE_REQUEST','ALLOW_LOCAL','VBAT'])
res(1,'1k',F,'ALLOW_LOCAL')
res(2,'10k','ALLOW_LOCAL',G)

# Four raw indicators are not interchangeable. They have alternating polarity.
mux(2,'SEC_LOW_LOCAL','AI_AUX18_ABOVE_RAW',G,'AI_AUX33_BELOW_RAW')
mux(3,'CPU_LOW_LOCAL','AI_CORE_ABOVE_RAW',G,'AI_SMPS_BELOW_RAW')
mux(4,'MON_LOW_LOCAL','SEC_LOW_LOCAL','CPU_LOW_LOCAL')
mux(5,'KEEP_LOCAL','END_LOCAL','LIVE_LOCAL',T)
mux(6,'HOLD_RD_N_LOCAL','AI_CONTROL_VALID_RAW','KEEP_LOCAL')
mux(7,'HOLD_D_LOCAL','SAFE_LOCAL','LIVE_LOCAL','HOLD_LOCAL')
mux(8,'READY_LOCAL','AI_RESERVOIR_VALID_RAW','AI_BATTERY_OK_RAW')
ic(9,FF,['HOLD_DELAY_LOCAL','HOLD_D_LOCAL','HOLD_N_LOCAL',G,'HOLD_LOCAL','HOLD_RD_N_LOCAL',T,T])
# Supply each EN driver from its own regulator input. No tied enables.
mux(10,'AI_MAIN_EN','HOLD_LOCAL',P,v=P)
mux(11,'AI_AON_EN','HOLD_LOCAL',P,v=P)
# Require all permissions, a delayed new edge and initially discharged loads.
mux(12,'RAW_LOCAL','AI_RESERVOIR_EN','READY_LOCAL')
mux(13,'STAGE_QUAL_LOCAL','LIVE_LOCAL','HOLD_LOCAL')
# Preserve armed history until the held primary stage actually ends. Clearing it
# on GRANT loss feeds back through U3140/U3141 and prematurely releases U3132 RD.
# RUN still requires LIVE through U3129, independently of this retained history.
ff(14,'ARM_LOCAL','ARM_DELAY_LOCAL','DRAINED_LOCAL','HOLD_LOCAL')
mux(15,'PERMIT_LOCAL','AI_MAIN_VALID_RAW','AI_PWR_ON_OUT',v=M)
mux(16,'RUN_LOCAL','ARM_LOCAL','ARM_QUAL_LOCAL',v=M)
res(3,'100k','AI_PWR_ON_OUT',G)
res(4,'100k','RUN_LOCAL',G)
# Request and its delayed replica must agree before either path is driven.
res(5,'10k','RUN_LOCAL','LAG_LOCAL')
cap(52,'LAG_LOCAL')
mux(17,'AUX_LOCAL','RUN_LOCAL','LAG_LOCAL',v=M)
res(6,'100k','AUX_LOCAL',G)
mux(18,'NOT_RUN_LOCAL','RUN_LOCAL',G,T)
mux(19,'QUIET_LOCAL','LAG_LOCAL',G,'NOT_RUN_LOCAL')
mux(20,'AI_AUX_ENABLE_FROM_SEQUENCER','AUX_LOCAL',P,v=P)
mux(21,'AI_SMPS_EN','AUX_LOCAL',P,v=P)
mux(22,'AI_AUX33_EN','AUX_LOCAL',M,v=M)
# Main-rail monitor, open drain and series current limiter. No enable depends on NRST.
ic(23,SUP,['RST_SINK_LOCAL',G,P,None,M,P])
res(7,'1k','RST_SINK_LOCAL','AI_NRST')
cap(53,'AI_NRST')
res(8,'10k','AI_BOOT_READY',G)
mux(24,'RESET_OK_LOCAL','AI_NRST','AI_1V8_PG',v=M)
mux(25,'LINK_LOCAL','RESET_OK_LOCAL','AUX_LOCAL',v=M)
mux(26,'AI_UART_ISO_EN','LINK_LOCAL','FRESH_LOCAL',v=M)
mux(27,'AI_DISCHARGE_REQUEST','HOLD_LOCAL','QUIET_LOCAL')
mux(28,'END_LOCAL','QUIET_LOCAL','DRAINED_LOCAL')
mux(29,'ARM_QUAL_LOCAL','PERMIT_LOCAL','STAGE_QUAL_LOCAL')
res(9,'10k','ARM_QUAL_LOCAL','ARM_DELAY_LOCAL')
cap(54,'ARM_DELAY_LOCAL')
res(10,'100k','PERMIT_LOCAL',G)
# Raw PE3 clocks the latch. Gating CP with LINK would clock a stale high on recovery.
# Main-domain logic only. Loss of LINK blanks OE directly and clears the memory.
ic(30,FF,['AI_BOOT_READY',M,None,G,'UART_ARM_LOCAL','LINK_LOCAL',M,M])
mux(31,'FRESH_LOCAL','AI_BOOT_READY','UART_ARM_LOCAL',v=M)

# Requalify both cold requests and warm restarts. Never OR the raw request into CP.
# Ignore mid-discharge retries. Keep physical operation inhibited pending timing proof.
ff(32,'GRANT_LOCAL','AI_RESERVOIR_EN','GRANT_D_LOCAL','GRANT_RD_N_LOCAL')
mux(33,'LIVE_LOCAL','RAW_LOCAL','GRANT_LOCAL')
mux(34,'SAFE_LOCAL','AI_MAIN_VALID_RAW',G,'END_LOCAL')
mux(35,'COLD_LOCAL','AI_RESERVOIR_VALID_RAW','END_LOCAL',T)
mux(36,'IDLE_LOCAL','AI_MAIN_VALID_RAW',G,'HOLD_N_LOCAL')
mux(37,'CLEAR_OK_LOCAL','HOLD_LOCAL','RAW_LOCAL',T)
mux(38,'GRANT_RD_N_LOCAL','AI_CONTROL_VALID_RAW','RETAIN_LOCAL')
mux(39,'GRANT_D_LOCAL','IDLE_LOCAL','COLD_LOCAL')
res(11,'10k','LIVE_LOCAL','HOLD_DELAY_LOCAL')
cap(55,'HOLD_DELAY_LOCAL')

# Remember loss of PWR_ON or MAIN validity after the secondary has armed.
# U3116 still vetoes RUN directly. U3114 survives GRANT loss until HOLD drops.
mux(40,'CONTINUE_LOCAL','ARM_LOCAL','PERMIT_LOCAL',T)
mux(41,'RETAIN_LOCAL','CLEAR_OK_LOCAL','CONTINUE_LOCAL')
mux(42,'DRAINED_LOCAL','AI_1V8_PG',G,'MON_LOW_LOCAL')

def symbol(k,prefix):
    # Borrow only the drawing primitive. No mutation of imported source tables.
    if k==TX:
        return tx_symbol(prefix)
    source = start if k==FF else monitors if k==SUP else gates
    return source.sym(k,prefix)

def tx_symbol(prefix):
    parts = [f'(symbol {Q(prefix+TX)} (pin_names (offset 0.508)) (in_bom yes) (on_board yes)',
             '(property "Reference" "U" (at 0 12.7 0) (effects (font (size 1 1))))',
             f'(property "Value" "{TX}" (at 0 10.16 0) (effects (font (size 1 1))))',
             f'(symbol "{TX}_0_1" (rectangle (start -12.7 8.89) (end 12.7 -8.89) (stroke (width 0.254) (type default)) (fill (type background))))',
             f'(symbol "{TX}_1_1"']
    for n,name,t,x,y,a in PINS[TX]:
        parts.append(f'(pin {t} line (at {x} {y} {a}) (length 2.54) (name "{name}" (effects (font (size 0.8 0.8)))) (number "{n}" (effects (font (size 0.8 0.8)))))')
    return '\n'.join(parts)+'))'

def child(parts=PARTS):
    s=[f'(kicad_sch (version 20250114) (generator "eeschema") (uuid {uid("page")}) (paper "A0")',
       '(title_block (title "the1DarkJ Nuron | AI sequencing and interface control") (rev "B0 / DRAFT / R3101 DNP / DO NOT POWER"))',
       '(lib_symbols',*(symbol(k,LIB+':') for k in PINS),')']
    notes=['01   Translator OE held low by R3102. R3101 DNP. No energisation authorised.',
           '02   CORE and AUX18 discharge comparators assert high above threshold. SMPS and AUX33 report the opposite polarity.',
           '03   U3109 retains MAIN and AON while monitored rails decay. Hold-up energy, CTRL loss and real discharge latency remain unqualified.',
           '04   U3114 requires a rising MAIN VALID after the reservoir and battery are ready. PWR_ON qualifies the secondary rails independently of NRST.',
           '05   R3105 and C3152 are a trial blanking network. Validate regulator stop and active discharge timing on the actual loads.',
           '06   U3123 pulls NRST low via R3107. U3130 requires a fresh PE3 rising edge after LINK recovers. No heartbeat monitor.',
           '08   U3132 accepts a fresh charger enable edge. R3111/C3155 delay U3109 CP until grant and raw readiness agree.',
           '09   Startup inhibited by R3101 DNP. Pulse timing, grant recovery and absence of voltage on MAIN and AON remain unproven.',
           '10   U3114 retains ARM until HOLD ends. U3140/U3141 keep GRANT reset during sustained armed permit loss. U3142 vetoes contradictory AUX18 PG.',
           '07   This study adds the control logic missing from the historic child sheets. Treat earlier absent-driver notes as baseline history.']
    if 'U3143' in parts:
        notes.append('11   Inhibited edge trial. U3143 and U3144 separate HOLD and ARM RC delays from CP. Verify actual slew, pulse widths and CTRL load.')
    for i,note in enumerate(sorted(notes)):
        s.append(f'(text {Q(note)} (at 25 {502+7*i} 0) (effects (font (size 1.6 1.6)) (justify left)) (uuid {uid("note"+str(i))}))')
    for i,(ref,(k,value,mpn,nets)) in enumerate(parts.items()):
        # Each IC and its local bypass share a block. Passive details occupy the lower rows.
        if ref in ('R3111','C3155'):
            x,y=(868.68 if ref=='R3111' else 1000.76),355.6
        elif ref[0] in 'UC' and 3140<=int(ref[1:])<=3144:
            j=int(ref[1:])-3140
            x=round(868.68+(j%2)*132.08,3)
            y=round(421.64+(j//2)*76.2+(30.48 if ref.startswith('C') else 0),3)
        elif ref[0] in 'UC' and 3132<=int(ref[1:])<=3139:
            j=int(ref[1:])-3132
            x=round(868.68+(j%2)*132.08,3)
            y=round(40.64+(j//2)*76.2+(30.48 if ref.startswith('C') else 0),3)
        elif ref in ('U3131','C3131'):
            x=736.6
            y=421.64 if ref.startswith('U') else 452.12
        elif ref.startswith('U') or (ref.startswith('C') and int(ref[1:])<3150):
            j=int(ref[1:])-3101
            x=round(76.2+(j%6)*132.08,3)
            y=round(40.64+(j//6)*76.2+(30.48 if ref.startswith('C') else 0),3)
        else:
            j=[r for r in parts if r.startswith('R') or (r.startswith('C') and int(r[1:])>=3150)].index(ref)
            x=round(76.2+(j%5)*132.08,3)
            y=round(406.4+(j//5)*30.48,3)
        dnp='yes' if ref=='R3101' else 'no'
        s.append(f'(symbol (lib_id "{LIB}:{k}") (at {x} {y} 0) (unit 1) (in_bom yes) (on_board yes) (dnp {dnp}) (uuid {uid(ref)})')
        top=15.24 if ref.startswith('U') else 7.62
        for key,val,dy,hide in [('Reference',ref,-top,''),('Value',value,2.54-top,''),('Footprint',FP[k],0,'(hide yes)'),('MPN',mpn,0,'(hide yes)')]:
            s.append(f'(property "{key}" {Q(val)} (at {x} {round(y+dy,3)} 0) (effects (font (size 1.2 1.2)) {hide}))')
        for n,*_ in PINS[k]:
            s.append(f'(pin "{n}" (uuid {uid(ref+"."+str(n))}))')
        s.append(f'(instances (project "{PROJECT}" (path "/{PARENT}/{uid("sheet")}" (reference "{ref}") (unit 1)))))')
        for (n,name,t,dx,dy,a),net in zip(PINS[k],nets):
            ui=ref+'.'+str(n)
            sx,sy=round(x+dx,3),round(y-dy,3)
            if net is None:
                s.append(f'(no_connect (at {sx} {sy}) (uuid {uid(ui+"nc")}))')
                continue
            ex=round(sx+(-5.08 if a==0 else 5.08),3)
            s.append(f'(wire (pts (xy {sx} {sy}) (xy {ex} {sy})) (stroke (width 0) (type default)) (uuid {uid(ui+"w")}))')
            scope='label' if net.endswith('_LOCAL') else 'global_label'
            shape='' if scope=='label' else '(shape passive)'
            s.append(f'({scope} "{net}" {shape} (at {ex} {sy} {a}) (effects (font (size 0.85 0.85)) (justify {"right" if a==0 else "left"} bottom)) (uuid {uid(ui+"l")}))')
    return '\n'.join(s)+'\n(embedded_fonts no))\n'

def compose(out, parts=PARTS):
    out.mkdir(parents=True,exist_ok=False)
    shutil.copytree(SOURCE/'sheets',out/'sheets')
    shutil.copytree(SOURCE/'libraries',out/'libraries')
    shutil.copy2(SOURCE/(PROJECT+'.kicad_pro'),out)
    root=(SOURCE/(PROJECT+'.kicad_sch')).read_text()
    if root.count('(sheet (at ')!=30 or PARENT not in root:
        raise ValueError('Unexpected hierarchy')
    sheet=f'''(sheet (at 20 490) (size 83 32) (stroke (width 0.1524) (type default)) (fill (color 0 0 0 0)) (uuid {uid("sheet")})
 (property "Sheetname" "30-AI-SEQUENCER" (at 21.27 488.73 0) (effects (font (size 1.27 1.27)) (justify left bottom)))
 (property "Sheetfile" "sheets/{SHEET}.kicad_sch" (at 21.27 523.27 0) (effects (font (size 1.27 1.27)) (justify left top)))
 (instances (project "{PROJECT}" (path "/{PARENT}" (page "32")))))
'''
    (out/(PROJECT+'.kicad_sch')).write_text(root.replace('(sheet_instances ',sheet+'(sheet_instances ').replace('30 recovered circuit sheets; power sequencer and routing unfinished','31 sheets. Sequencer trial inhibited by R3101 DNP. DO NOT POWER.'))
    bga=out/'sheets/13-ai-n657-bga.kicad_sch'
    original=bga.read_text()
    nc='(no_connect (at 190.5 194.31) (uuid 58f804a9-850a-52d0-a97f-9aa937730a38))'
    if original.count(nc)!=1:
        raise ValueError('Recheck PE3 position')
    bga.write_text(original.replace(nc, f'''(wire (pts (xy 190.5 194.31) (xy 185.42 194.31)) (stroke (width 0) (type default)) (uuid {uid("PE3wire")}))
(global_label "AI_BOOT_READY" (shape passive) (at 185.42 194.31 0) (effects (font (size 0.65 0.65)) (justify right bottom)) (uuid {uid("PE3")}))'''))
    dst=out/'sheets'/(SHEET+'.kicad_sch')
    dst.write_text(child(parts))
    for f in (dst,bga):
        p,g=pins(f),audit(f)
        if p['unconnected_pin_count'] or p['unknown_symbols'] or p['mirrored_skipped'] or g['copper_short_conflicts'] or g['no_connect_conflicts']:
            raise ValueError((f,p,g))
    (out/'libraries'/(LIB+'.kicad_sym')).write_text('(kicad_symbol_lib (version 20231120) (generator "kicad_symbol_editor")\n'+'\n'.join(symbol(k,'') for k in PINS)+'\n)\n')
    for name in ['fp-lib-table','sym-lib-table']:
        data=(SOURCE/name).read_text().replace('${KIPRJMOD}/../../','${KIPRJMOD}/'+Path(os.path.relpath(ROOT,out)).as_posix()+'/')
        if name=='sym-lib-table':
            data=data.rstrip()[:-1]+' (lib (name "'+LIB+'") (type "KiCad") (uri "${KIPRJMOD}/libraries/'+LIB+'.kicad_sym") (options "") (descr "Inhibited control trial"))\n)\n'
        (out/name).write_text(data)
    with (out/'sequencer-bom-delta.csv').open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['ref','value','candidate_mpn','footprint','fitted','approved'])
        for ref,(k,v,mpn,nets) in parts.items():
            w.writerow([ref,v,mpn,FP[k],int(ref!='R3101'),'NO'])
    print('Nuron #15 inhibited study',len(parts),'additional sites, R3101 DNP')

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('out',type=Path)
    compose(ap.parse_args().out.resolve())
